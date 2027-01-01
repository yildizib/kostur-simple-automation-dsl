"""Permission rules and the schema walk (spec 10)."""
from . import ast
from .calls import CalculateStep, DraftStep, SendStep
from .errors import Fault
from .evaluate import comparisons
from .history import History, identity_of
from .lines import parameter_name
from .parser import parse_task
from .program import Calculate, Draft, Group, Send, file_written, walk
from .schema import Schema
from .values import Period, RelativeDay
from .verbs import VERB_OF

STEP_OF = {**VERB_OF, Calculate: CalculateStep(), Send: SendStep(), Draft: DraftStep()}


# Permission rules (spec 10.2)

def check_rules(program, folder, report):
    task, steps = program.task, list(walk(program.steps))
    _Rules(task, steps, folder, report).check(program.steps)


class _Rules:
    def __init__(self, task, steps, folder, report):
        self.task, self.steps, self.report = task, steps, report
        self.folder, self.identity = folder, folder.identity
        self.allowed = {self.identity(u.name) for u in task.uses if u.kind == "file"}
        self.folders = {self._place(u.every) for u in task.uses if u.every}  # what `every` lets the task read
        self.roles = {}  # identity -> the first `Use` entry that gives the file a role
        for use in task.uses:
            if use.role and not use.every:
                self.roles.setdefault(self.identity(use.name), use)
        self.words = {u.name for u in task.uses if u.kind == "step"}
        self.approved = {a.name for a in task.approvals}
        self.unasked = set(task.unasked.names) if task.unasked else set()

    def _place(self, every):
        return every.extension, self.identity(every.folder)

    def _place_of(self, file):
        """The `every` that would read a file, as `_place` writes it. None for a file that `every` leaves out."""
        folder, _, name = file.rpartition("/")
        return (name.rsplit(".", 1)[1].lower(), self.identity(folder)) if folder and not name.startswith(("~$", ".")) else None

    def add(self, step, frames, code, message):
        """Reports at the step; inside a body the call line comes first."""
        if frames:
            self.report.frames[:] = list(frames)
        self.report.add(step.line, code, message)
        self.report.frames.clear()

    def check(self, top):
        self._starts_with_open(top)
        sends = [(s, f) for s, f in self.steps if isinstance(s, Send)]
        self._sends(sends)
        self._lost_history(sends)
        self._drafts()
        self._files()
        self._missed_days()
        self._unused(sends)

    def _starts_with_open(self, steps):
        first = steps[0] if steps else None
        if isinstance(first, (Group, Calculate, Send, Draft)):
            self.report.add(first.line, "K204", f"'{first.word}' works on a table that is open already. Write first: Open <file>")
        elif first is not None and not isinstance(first, (ast.Open, ast.Invalid)):
            self.report.add(first.line, "K204", "The first step must open a table: Open <file>")

    def _sends(self, sends):
        seen = set()
        for step, frames in sends:
            if step.word not in self.words:
                self.add(step, frames, "K310", f"'{step.word}' is not allowed; add {step.word} to the Use line.")
            if step.word in self.approved & self.unasked:
                self.add(step, frames, "K319", f"'{step.word}' is on the line 'Ask me' and on the line 'Send without asking'. "
                         "Delete it from one of them.")
            elif step.word not in self.approved | self.unasked:
                self.add(step, frames, "K311", f"Sending needs approval; add: Ask me before {step.word}")
            elif step.word in self.unasked and not step.once_per:
                self.add(step, frames, "U02", "A second run on the same day sends everything again, and nobody is asked. "
                         f"Write instead: {step.word} once per {_first_column(step)} every 1 days")
            identity = identity_of(self.task.title, step)
            if identity in seen:
                self.add(step, frames, "K309", f"The same {step.word} step is there twice; their histories would mix.")
            seen.add(identity)

    def _lost_history(self, sends):
        """U05: a step that sends to everyone again, because its identity changed (spec 13.3)."""
        history, own = History(self.folder), {identity_of(self.task.title, step) for step, _ in sends}
        try:
            if not sends or not history.load():
                return
        except Fault:
            return  # K506 is reported when the task runs
        titles = _titles(self.folder)
        for step, frames in sends:
            new = identity_of(self.task.title, step)
            if found := history.lost(new, own, titles):
                old, day = found
                changed = [f"the task was called '{old.task}'"] if old.task != new.task else []
                changed += [f"the step said {_rule(old)}"] if old.once_per != new.once_per else []
                changed += [f"its first field was {old.to}"] if old.to != new.to else []
                self.add(step, frames, "U05", f"'{step.word}' starts from zero: whoever got it before can get it again. "
                         f"At the last sending, on {day.isoformat()}, {' and '.join(changed)}. "
                         "To keep the old history, write it that way again.")

    def _drafts(self):
        for step, frames in self.steps:
            if self.task.when and isinstance(step, Draft) and not step.file:
                self.add(step, frames, "K318", f"Nobody looks at the screen when a scheduled task runs. "
                         f"Write in the task: {step.word} as <file>, and add the file to the Use line.")

    def _missed_days(self):
        for step, frames in self.steps:
            if self.task.when and isinstance(step, ast.Keep):
                for message in filter(None, (_missed(part, self.task.when.days) for part in comparisons(step.condition))):
                    self.add(step, frames, "U04", message)

    def _files(self):
        reads = [(file, s, f) for s, f in self.steps for file in ast.files_read(s)]
        saves = [(file_written(s), s, f) for s, f in self.steps if file_written(s)]
        opened = {self._place(s.source.every): s.source.name for s, _ in self.steps if isinstance(s, ast.Open) and s.source.every}
        for step, frames in self.steps:
            if isinstance(step, ast.Open) and step.source.every and self._place(step.source.every) not in self.folders:
                self.add(step, frames, "K310", f"{step.source.name} is not allowed; add {step.source.name} to the Use line.")
        for file, step, frames in reads + saves:
            by_folder = not file_written(step) and (step.source.every or self._place_of(file) in self.folders)
            if not by_folder and self.identity(file) not in self.allowed:
                self.add(step, frames, "K310", f"{file} is not allowed; add {file} to the Use line.")
        for step, frames in self.steps:
            seen = set()
            for file in ast.files_read(step):
                if self.identity(file) in seen:
                    self.add(step, frames, "K317", f"{file} is written twice in this step, so its rows would count twice. Write it once.")
                seen.add(self.identity(file))
        self._roles(reads, saves)
        sources = {self.identity(file) for file, _, _ in reads}
        targets = set()
        for file, step, frames in saves:
            identity = self.identity(file)
            if identity in sources:
                self.add(step, frames, "K312", f"{file} is a file this task reads and cannot be written over. Give it another name.")
            elif self._place_of(file) in opened:
                self.add(step, frames, "K312", f"{file} would be read by 'Open {opened[self._place_of(file)]}' in the next run. "
                         "Save it in another folder.")
            if identity in targets:
                self.add(step, frames, "K313", f"{file} is saved twice.")
            targets.add(identity)

    def _roles(self, reads, saves):
        for use in self.task.uses:
            first = self.roles.get(self.identity(use.name)) if use.role and not use.every else None
            if first and (first.role, first.replacing) != (use.role, use.replacing):
                self.report.add(use.line, "K316", f"{use.name} has two different roles on the Use line. Write it once, with one role.")
        for role, steps, what in (("output", reads, "opened"), ("input", saves, "written")):
            for file, step, frames in steps:
                use = self.roles.get(self.identity(file))
                if use and use.role == role:
                    self.add(step, frames, "K316", f"{file} is {what} here, but the Use line {use.line} says 'as {role}'. "
                             "Change the role there, or take another file here.")

    def _unused(self, sends):
        words = {s.word for s, _ in self.steps if isinstance(s, (Send, Calculate, Group))}
        if any(isinstance(s, ast.Invalid) for s, _ in self.steps):
            return
        files = {self.identity(file) for s, _ in self.steps
                 for file in ([file_written(s)] if file_written(s) else ast.files_read(s))}
        folders = {self._place_of(file) for s, _ in self.steps for file in ast.files_read(s)}
        for use in self.task.uses:
            if use.kind == "step":
                used = use.name in words
            else:
                used = self._place(use.every) in folders if use.every else self.identity(use.name) in files
            if not used:
                self.report.add(use.line, "U01", f"{use.name} on the Use line is never used.")
        effects = {s.word for s, _ in sends} | ({"Save"} if any(file_written(s) for s, _ in self.steps) else set())
        for approval in self.task.approvals:
            if approval.name not in effects:
                self.report.add(approval.line, "U01", f"{approval.name} on the Ask me line is never used.")
        for name in sorted(self.unasked - effects):
            self.report.add(self.task.unasked.line, "U01", f"{name} on the line 'Send without asking' is never used.")


def _first_column(step):
    """The column that says who gets it, or a placeholder if that is not a column."""
    first = next(iter(step.values.values()), None)
    return str(first.column) if isinstance(first, ast.Field) else "<column>"


def _titles(folder):
    """The names of all tasks in the folder."""
    return {parse_task(folder.read_bytes(name))[0].title for name in folder.files_in("") or [] if name.endswith(".task")}


def _rule(identity):
    return f"once per {identity.once_per}" if identity.once_per else "every time"


def _missed(part, days):
    """Why a comparison in a `Keep` looks at other days than those between two runs, or None (U04)."""
    value = part.values[0].value if part.values and isinstance(part.values[0], ast.Literal) else None
    if days == "month" and isinstance(value, Period) and (value.which, value.unit) == ("last", "days") and 28 <= value.count <= 31:
        return (f"Months are not equally long, so 'in last {value.count} days' every month leaves out a day or takes one twice. "
                f"For the whole month before, write: {part.column.written} in last month")
    if days == "weekday" and part.operator == "is" and value == RelativeDay(0):
        return ("The task does not run on Saturday and Sunday, so the rows of those days are never kept. "
                f"Write 'every day' in the When line, or to look back on Monday: {part.column.written} in last 3 days")
    return None


# Schema walk (spec 10.3)

class CheckContext:
    """What a step may use while it is checked."""

    def __init__(self, report, sources):
        self.report, self.sources = report, sources
        self.names, self.line = {}, 0

    def add(self, code, message):
        self.report.add(self.line, code, message)

    def attempt(self, action, otherwise):
        try:
            return action()
        except Fault as fault:
            self.report.fault(self.line, fault)
            return otherwise

    def source_schema(self, files):
        if self.sources is None:
            return Schema.unknown()
        return self.sources.schema(files, self.add)


class LibraryContext(CheckContext):
    """Checks the body of a step for every task that may call it: only the columns it is given exist (spec 16.5)."""

    def __init__(self, report, columns):
        super().__init__(report, None)
        self.seen = set(columns)  # given or made so far

    def attempt(self, action, otherwise):
        try:
            result = action()
        except Fault as fault:
            if fault.column is None or fault.column in self.seen:
                self.report.fault(self.line, fault)
            else:
                self.add("K611", self._not_given(fault.column))
            return otherwise
        if isinstance(result, Schema):
            self.seen |= set(result.types)
        return result

    def _not_given(self, column):
        name = parameter_name(column)
        fix = (f"Write '{name}'." if name in map(str, self.seen) else
               f"Add a parameter, for example '{name}  column', and write '{name}' here; the task then writes '{name}  {column}'.")
        return f"The library does not know the column '{column}'; it has only its parameters and the columns it makes. {fix}"


def check_schemas(steps, ctx, schema=None):
    schema = schema or Schema.unknown()
    for step in steps:
        ctx.line = step.line
        if isinstance(step, ast.Invalid):
            schema = Schema.unknown()
        elif isinstance(step, Group):
            schema = _check_group(step, schema, ctx)
        else:
            before = schema
            schema = ctx.attempt(lambda: STEP_OF[type(step)].check(step, before, ctx), Schema.unknown())
    return schema


def _check_group(step, schema, ctx):
    def parameters():
        for column in step.columns:
            schema.type(column)
        for column in step.new_columns:
            schema.must_be_new(column)
        return True
    if not ctx.attempt(parameters, False):
        return Schema.unknown()
    outer, ctx.names = ctx.names, {}
    with ctx.report.enter(step.file, step.line):
        result = check_schemas(step.steps, ctx, schema)
    ctx.names = outer
    return result.without(step.own(result.types))
