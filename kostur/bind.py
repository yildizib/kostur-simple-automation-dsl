"""Binds step words to library definitions and expands `Do` bodies (spec 11.12, 16.4, 16.5)."""
import dataclasses
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from . import ast
from .check import LibraryContext, check_schemas
from .errors import Fault, Report
from .expr import parse_plain, parse_template
from .program import Calculate, Draft, Group, Send
from .schema import TYPE_NAMES, UNKNOWN, Schema
from .steps import only_when_sending
from .values import RelativeDay, kind_of, parse_literal
from .verbs.sort import text_key

_CONSTANTS = ("text", "number", "date", "yes/no")


@dataclass(frozen=True)
class Bound:
    """The value a parameter stands for inside a body."""
    type: str
    value: Any  # Name for columns, Literal for constants, raw text for a pattern

    @classmethod
    def sample(cls, param):
        """A stand-in value: columns stand for themselves, constants for any value of the type."""
        samples = {"text": "metin", "number": Decimal(1), "date": RelativeDay(0), "yes/no": True}
        if param.type in ("column", "new column"):
            return cls(param.type, ast.Name.of(param.name, bracketed=True))
        if param.type == "pattern":
            return cls("pattern", None)
        return cls(param.type, ast.Literal(samples[param.type], param.name, given=True))


class Bindings(dict):
    """{parameter: Bound} inside the body of the step `owner`; empty and without an owner in the task itself."""

    def __init__(self, values=(), owner=""):
        super().__init__(values)
        self.owner = owner

    def outside(self, name):
        """A name that is no parameter: in a body it belongs to the step alone."""
        return ast.OwnName.within(self.owner, name) if self.owner else name


class Binder:
    def __init__(self, libraries, report, closed=None):
        self.libraries, self.report = libraries, report
        self.closed = {} if closed is None else closed  # step word -> whether its body keeps to what it is given
        self.used = set()  # library names used by the task itself
        self.calls = []  # definitions being expanded
        self.folders = {}  # folder -> the names of its files

    def steps(self, steps, scope, bindings=None):
        return tuple(self._step(step, scope, Bindings() if bindings is None else bindings) for step in steps)

    def _step(self, step, scope, bindings):
        try:
            if isinstance(step, ast.Word):
                return self._word(step, scope, bindings)
            if bindings.owner:
                _refuse_files(step)
            step = self._find_files(_substitute(step, bindings))
            self._file_type(step, scope)
            return step
        except Fault as fault:
            self.report.fault(step.line, fault)
            return ast.Invalid(line=step.line)

    def _use(self, scope, library):
        if not scope.file:
            self.used.add(library)

    def _file_type(self, step, scope):
        if isinstance(step, ast.Save):
            self._known_type(step.file, "write", step, scope)
        for file in ast.files_read(step):
            self._known_type(file, "read", step, scope)

    def _find_files(self, step):
        """Looks into the folder of `Open every`, once for the whole run."""
        every = step.source.every if isinstance(step, ast.Open) else None
        if not every:
            return step
        if every.folder not in self.folders:
            self.folders[every.folder] = self.libraries.folder.files_in(every.folder)
        names = self.folders[every.folder]
        if names is None:
            raise Fault("K403", f"The folder {every.folder} was not found; it must be in the same folder as the task file.")
        names = [n for n in names if n.lower().endswith("." + every.extension) and not n.startswith(("~$", "."))]
        if not names:
            raise Fault("K403", f"There is no .{every.extension} file in the folder {every.folder}.")
        names.sort(key=lambda name: (text_key(name), name))
        files = tuple(f"{every.folder}/{name}" for name in names)
        return dataclasses.replace(step, source=dataclasses.replace(step.source, files=files))

    def _known_type(self, file, job, step, scope):
        extension = file.rsplit(".", 1)[1].lower()
        library = self.libraries.find_file_type(extension, scope, step.line)
        if library is None:
            if self.libraries.unresolved:
                return
            known = self.libraries.known_file_types(scope)
            hint = f"The known ones: {known}" if known else "Import a library that defines this type."
            raise Fault("K401", f"The file type .{extension} is not known. {hint}")
        self._use(scope, library)
        definition = self.libraries.file_types[extension][0]
        if not (definition.writer if job == "write" else definition.reader):
            verb = "written" if job == "write" else "read"
            raise Fault("K401", f"A .{extension} file cannot be {verb}; its library does not support it.")

    # Library words

    def _word(self, step, scope, bindings):
        drafting = step.name.startswith("Draft ")
        channel = step.name.replace("Draft ", "Send ", 1)  # both are bound to the one definition of the channel
        found = self.libraries.find_step(channel, scope, step.line)
        if found is None:
            if self.libraries.unresolved:
                return ast.Invalid(line=step.line)
            raise Fault("K201", f"'{step.name}' is not a known step.{self._instead(step.name, scope)}")
        definition, own = found
        self._use(scope, scope.owners.get(channel))
        if step.fault:
            raise Fault(step.fault.code, step.fault.message)
        if step.file and bindings.owner:
            raise Fault("K612", f"A library writes no file. Write here only '{step.name}', "
                                "or draft in the task, after the step of the library.")
        native = definition.body if isinstance(definition.body, ast.Native) else None
        sending = bool(native and native.job == "send")
        if not sending and (step.once_per is not None or step.every_time):
            how = "every time" if step.every_time else "once per"
            raise Fault("K203", f"'{how}' is used only in sending steps; '{step.name}' sends nothing.")
        if sending and not drafting and step.once_per is None and not step.every_time:
            raise Fault("K203", f"'{step.name}' must say how often somebody may get it. Write one of these: "
                                f"{step.name} once per <column>  or  {step.name} once per <column> every <n> days  or  "
                                f"{step.name} every time")
        if step.if_empty and not sending:
            fault = only_when_sending()
            raise Fault(fault.code, fault.message)
        if step.broken:
            return ast.Invalid(line=step.line)
        values = self._arguments(step, definition, bindings, native)
        if values is None:
            return ast.Invalid(line=step.line)
        if native is None:
            return self._expand(step, definition, own, values)
        driver = self.libraries.drivers.get(native.driver)
        if driver is None:
            return ast.Invalid(line=step.line)
        types = {p.name: p.type for p in definition.params}
        if drafting:
            draft = Draft(step.name, driver, types, values, step.file, step.if_empty, line=step.line)
            if step.file:
                self._known_type(step.file, "write", step, scope)
            return draft
        if native.job == "send":
            once_per = _name(step.once_per, bindings) if step.once_per else None
            return Send(step.name, driver, types, values, once_per, step.every_days, step.if_empty, line=step.line)
        target = next(p.name for p in definition.params if p.type == "new column")
        name = values.pop(target)
        types.pop(target)
        self._check_constants(step, driver, types, values)
        return Calculate(step.name, driver, types, values, name, native.result, line=step.line)

    def _instead(self, word, scope):
        """What to write for a word that is not known."""
        channels = self.libraries.channels(scope)
        if word.lower() in channels:
            return f" To see what would be sent, write: Draft {word.lower()}; to really send: Send {word.lower()}"
        verb, _, channel = word.partition(" ")
        if channel:
            known = ", ".join(f"{verb} {name}" for name in channels)
            return f" The known ones: {known}" if known else " Import a library that defines this channel."
        library = self.libraries.suggestion(word)
        return f" Write 'Import {library}'." if library else ""

    def _expand(self, step, definition, own, values):
        if definition.name in self.calls:
            raise Fault("K603", f"The step '{definition.name}' calls itself.")
        bindings = Bindings({p.name: Bound(p.type, values[p.name]) for p in definition.params}, step.name)
        self.calls.append(definition.name)
        with self.report.enter(own.file, step.line):
            good = self._is_closed(definition, own)
            body = self.steps(definition.body, own, bindings) if good else ()
        self.calls.pop()
        if not good:
            return ast.Invalid(line=step.line)
        return Group(step.name, own.file, body,
                     tuple(b.value for b in bindings.values() if b.type == "column"),
                     tuple(b.value for b in bindings.values() if b.type == "new column"), line=step.line)

    def check_body(self, definition, own):
        """Checks the body of a step without a caller: its parameters are the only columns."""
        body = self.steps(definition.body, own, Bindings({p.name: Bound.sample(p) for p in definition.params}, definition.name))
        given = {p.name: UNKNOWN for p in definition.params if p.type == "column"}
        names = [p.name for p in definition.params if p.type in ("column", "new column")]
        check_schemas(body, LibraryContext(self.report, names), Schema(given))

    def _is_closed(self, definition, own):
        """Reports columns that the body was not given (K611) and files (K612), once per step; other faults are found with the call."""
        if definition.name not in self.closed:
            self.closed[definition.name] = True
            trial = Binder(self.libraries, Report(), self.closed)
            trial.report.frames, trial.calls = list(self.report.frames), list(self.calls)
            trial.check_body(definition, own)
            found = [d for d in trial.report.found if d.code in ("K611", "K612")]
            self.report.found += found
            self.closed[definition.name] = not found
        return self.closed[definition.name]

    def _check_constants(self, step, driver, types, values):
        constants = {n: v for n, v in values.items() if types[n] == "pattern"}
        if driver.check and constants and None not in constants.values():
            problem = driver.check(constants)
            if problem:
                raise Fault("K209", f"The pattern is not valid: {problem}")

    def _arguments(self, step, definition, bindings, native):
        """Parameter values by name, or None after reporting."""
        types, values, good = {p.name: p.type for p in definition.params}, {}, True
        for arg in step.args:
            try:
                if arg.name not in types:
                    raise Fault("K207", f"The step '{step.name}' has no field '{arg.name}'. Its fields: {', '.join(types)}.")
                if arg.name in values:
                    raise Fault("K207", f"The field '{arg.name}' is written twice.")
                values[arg.name] = None
                values[arg.name] = _argument(arg, types[arg.name], bindings, native is not None)
            except Fault as fault:
                self.report.fault(arg.line, fault)
                good = False
        missing = [name for name in types if name not in values]
        if missing:
            raise Fault("K208", f"The step '{step.name}' is missing fields: {', '.join(missing)}.")
        return {name: values[name] for name in types} if good else None


def _argument(arg, wanted, bindings, native):
    value = arg.value
    if wanted in ("column", "new column"):
        if not isinstance(value, ast.Field):
            raise Fault("K303", f"The field '{arg.name}' takes a column name, not '{arg.raw}'.")
        return _name(value.column, bindings)
    passed = bindings.get(value.column) if isinstance(value, ast.Field) else None
    if wanted == "pattern":
        if passed and passed.type == "pattern":
            return passed.value
        if not isinstance(value, ast.Quoted):
            raise Fault("K303", f"The field '{arg.name}' takes a pattern in quotes.")
        return value.raw.replace('""', '"')
    if native:
        value = parse_template(value.raw) if isinstance(value, ast.Quoted) else value
        return _expression(value, bindings)
    if passed:
        literal = passed.value if passed.type in _CONSTANTS else None
    elif isinstance(value, ast.Quoted):
        text = parse_plain(value.raw)
        literal = ast.Literal(text, text, quoted=True, given=True)
    else:
        literal = ast.Literal(parse_literal(arg.raw), arg.raw, given=True)
    if literal is None or kind_of(literal.value).value != wanted:
        raise Fault("K303", f"The field '{arg.name}' takes a fixed {TYPE_NAMES[wanted]} value, not '{arg.raw}'.")
    return literal


def _refuse_files(step):
    """A reader sees every file in the task itself (spec 16.5)."""
    if isinstance(step, ast.Save):
        raise Fault("K612", f"A library saves no file. Write 'Save as {step.file}' in the task, after the step of the library.")
    source = getattr(step, "source", None)
    if isinstance(source, ast.TableRef) and source.kind == "file":
        if isinstance(step, ast.Open):
            raise Fault("K612", f"A library opens no file. Write 'Open {source.name}' in the task, before the step of the library.")
        raise Fault("K612", f"A library opens no file. Write 'Match with {source.name}' in the task, before the step of the library, "
                            "and give the columns to the step as parameters.")


# Substitution of parameters (spec 16.5)

def _name(name, bindings):
    found = bindings.get(name)
    if found is None:
        return bindings.outside(name)
    if found.type not in ("column", "new column"):
        raise Fault("K303", f"The parameter '{name}' is not a column ({found.type}); a column name is needed here.")
    return found.value


def _expression(expr, bindings):
    if isinstance(expr, ast.Field):
        found = bindings.get(expr.column)
        if found is None:
            return ast.Field(bindings.outside(expr.column))
        if found.type == "pattern":
            raise Fault("K303", f"'{expr.column}' is a pattern and cannot be used in a calculation.")
        return found.value if found.type in _CONSTANTS else ast.Field(found.value)
    if isinstance(expr, ast.BinOp):
        return ast.BinOp(expr.op, _expression(expr.left, bindings), _expression(expr.right, bindings))
    if isinstance(expr, ast.DatePart):
        column = _name(expr.column, bindings)
        return ast.DatePart(expr.unit, column if isinstance(column, ast.OwnName) else ast.Name.of(column, bracketed=True))
    if isinstance(expr, (ast.Literal, ast.Days)):
        return dataclasses.replace(expr, raw=bindings.outside(expr.raw))
    if isinstance(expr, ast.Template):
        return ast.Template(tuple(p if isinstance(p, str) else _expression(p, bindings) for p in expr.parts))
    return expr


def _right_side(literal, bindings):
    if isinstance(literal, ast.Field):
        return _expression(literal, bindings)
    if literal.quoted or literal.raw not in bindings:
        return dataclasses.replace(literal, raw=bindings.outside(literal.raw))
    found = bindings[literal.raw]
    if found.type not in _CONSTANTS:
        fix = f" To compare with the column, write [{literal.raw}]." if found.type != "pattern" else ""
        raise Fault("K303", f"Only a fixed value can stand here; the parameter '{literal.raw}' is {found.type}.{fix}")
    return found.value


def _condition(part, bindings):
    if isinstance(part, ast.Joined):
        return ast.Joined(part.word, tuple(_condition(p, bindings) for p in part.parts))
    return ast.Comparison(_name(part.column, bindings), part.operator, tuple(_right_side(v, bindings) for v in part.values))


def _substitute(node, bindings):
    if not bindings.owner:
        return node
    if isinstance(node, ast.Condition):
        return _condition(node, bindings)
    if isinstance(node, ast.Literal):
        return _right_side(node, bindings)
    if isinstance(node, (ast.Field, ast.BinOp, ast.DatePart, ast.Template)):
        return _expression(node, bindings)
    if isinstance(node, ast.Name):
        return _name(node, bindings)
    if isinstance(node, tuple):
        return tuple(_substitute(item, bindings) for item in node)
    if isinstance(node, (ast.Call, ast.Save, ast.TableRef)):
        return node
    if isinstance(node, ast.Step):
        return dataclasses.replace(node, **{f.name: _substitute(getattr(node, f.name), bindings)
                                            for f in dataclasses.fields(node) if f.name != "line"})
    return node
