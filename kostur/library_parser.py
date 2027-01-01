"""Library files to syntax trees (spec 16.1, 16.4, 16.9). Opens no files."""
import re
from dataclasses import dataclass, field

from . import ast
from .errors import SyntaxFault
from .expr import parse_plain
from .lines import LOWER_NAME, STEP_WORD, LineReport, content, head_of, names, parameter_name, read_lines
from .steps import StepReader
from .text import RESERVED, Src, usage_fault
from .values import Format, fold, parse_literal

PARAM_TYPES = ("text", "number", "date", "yes/no", "column", "new column", "pattern")
RESULT_TYPES = ("text", "number", "date", "yes/no")


def parse_library(data, file):
    """(Library, diagnostics). `file` gives the name the Library line must repeat."""
    report = LineReport(file, library=True)
    parser = _LibraryParser(report, re.split(r"[/\\]", file)[-1].removesuffix(".lib"))
    try:
        parser.read(read_lines(data))
    except SyntaxFault as fault:
        report.fault(1, fault)
    return ast.Library(parser.name, tuple(parser.imports), tuple(parser.steps), tuple(parser.files), parser.format,
                       file), report.sorted()


@dataclass
class _Definition:
    kind: str  # "Step" | "File" | "Channel" | "Format"
    line: int
    name: str = ""
    params: list = field(default_factory=list)
    fields: dict = field(default_factory=dict)
    body: object = None  # StepReader | Native | dict of file jobs
    body_line: int = 0
    broken: bool = False
    foreign: bool = False  # a name with a letter outside ASCII, already reported


class _LibraryParser:
    WORDS = ("Library", "Import", "Step", "File", "Channel", "Format", "Do", "Native")

    def __init__(self, report, expected_name):
        self.report, self.name = report, expected_name
        self.imports, self.steps, self.files, self.format = [], [], [], None
        self.current, self.defined, self.imported = None, False, False

    def read(self, lines):
        if not lines:
            raise SyntaxFault("K602", "The library is empty; the first line must be 'Library <name>'.")
        first, head = lines[0], head_of(lines[0], ("Library",))
        self._ascii(first)
        if head and not lines[0].indented:
            lines = lines[1:]
            if head[1] != self.name:
                self.report.add(first.number, "K602", f"The library name must equal the file name: Library {self.name}")
        else:
            self.report.add(first.number, "K602", f"The first line must be 'Library {self.name}'.")
        for line in lines:
            self._ascii(line)
            try:
                self._line(line)
            except SyntaxFault as fault:
                self.report.fault(line.number, fault)
                if self.current:
                    self.current.broken = True
        self._finish()
        if not self.defined:
            self.report.add(first.number, "K602", "The library defines nothing; add Step, File, Channel or Format.")

    def _ascii(self, line):
        """Names are ASCII, so that a library does not hold the columns of one person's data (spec 16.1)."""
        outside = re.sub(r'"(?:[^"]|"")*(?:"|$)', " ", line.text)
        word = next((w for w in re.split(r"[\s,:.()\[\]{}]+", outside) if any(c.isalpha() and not c.isascii() for c in w)), None)
        if not word:
            return
        advice = ""
        if self.current and isinstance(self.current.body, StepReader):
            self.current.foreign = line.indented
            value = parse_literal(word)
            advice = (f" Write: {'yes' if value else 'no'}" if isinstance(value, bool) else
                      f" For a column of the data add a parameter, for example '{parameter_name(word)}  column', and write its name here."
                      " A text is written in quotes.")
        self.report.add(line.number, "K107", f"A name in a library has only the letters a-z and A-Z: '{word}'.{advice}")

    def _line(self, line):
        if line.indented:
            return self._inside(line)
        head = head_of(line, self.WORDS)
        if not head:
            raise SyntaxFault("K104", f"This line cannot be used in a library: {line.text}")
        word, rest = head
        if word in ("Do", "Native"):
            return self._body(word, rest, line.number)
        self._finish()
        if word == "Library":
            raise SyntaxFault("K103", "'Library' is written on the first line only.")
        if word == "Import":
            if self.defined or self.imported:
                raise SyntaxFault("K103", "'Import' is written once, before the definitions.")
            self.imported = True
            self.imports += names(content(word, rest), LOWER_NAME, line.number, "library name")
            return
        self.defined = True
        self.current = _Definition(word, line.number, rest)
        if word == "Step" and not re.fullmatch(STEP_WORD, rest):
            raise SyntaxFault("K107", f"A step word starts with a capital letter and has only ASCII letters: '{rest}'")
        if word == "Channel" and not re.fullmatch(LOWER_NAME, rest):
            raise SyntaxFault("K107", f"A channel is written in lowercase ASCII letters: '{rest}'")
        if word == "File":
            if not re.fullmatch(r"\.[A-Za-z0-9]{1,5}", rest):
                raise SyntaxFault("K107", f"An extension is written with a point, for example .txt: '{rest}'")
            self.current.name = rest[1:].lower()
        if word == "Format":
            if rest:
                raise SyntaxFault("K104", "Nothing else goes on the 'Format' line.")
            if self.format:
                raise SyntaxFault("K604", "A library has only one 'Format'.")

    def _inside(self, line):
        current = self.current
        if not current:
            raise SyntaxFault("K104", f"This line is not inside a definition: {line.text}")
        if isinstance(current.body, StepReader):
            current.body.feed(line)
        elif current.kind == "Format":
            self._format_field(line)
        elif current.kind in ("Step", "Channel") and current.body is None:
            self._param(line)
        else:
            raise SyntaxFault("K104", f"This line cannot be here: {line.text}")

    def _param(self, line):
        m = re.fullmatch(rf"({LOWER_NAME})[ \t]+(.+)", line.text)
        kind = re.sub(r"[ \t]+", " ", m[2]) if m else None
        if kind not in PARAM_TYPES:
            raise SyntaxFault("K203", f"A parameter is written like this: <name> <type>. The types: {', '.join(PARAM_TYPES)}.")
        if m[1] in [p.name for p in self.current.params]:
            raise SyntaxFault("K608", f"The parameter '{m[1]}' is written twice.")
        self.current.params.append(ast.Param(m[1], kind, line.number))

    def _format_field(self, line):
        m = re.fullmatch(rf"({LOWER_NAME})[ \t]+(\".*\")", line.text)
        names = ("decimal", "thousands", "date", "yes", "no")
        inside = Src.of(m[2]).quoted if m else None
        if inside is None or m[1] not in names or m[1] in self.current.fields:
            raise SyntaxFault("K609", f"The fields of Format are written once each, in quotes: {', '.join(names)}.")
        try:
            self.current.fields[m[1]] = parse_plain(inside)
        except SyntaxFault as fault:
            raise SyntaxFault("K609", fault.message) from None

    def _body(self, word, rest, number):
        current = self.current
        if not current or current.body is not None or current.kind == "Format" or (word == "Do" and current.kind != "Step"):
            raise SyntaxFault("K104", f"'{word}' cannot be here.")
        if word == "Do":
            current.body, current.body_line = StepReader(self.report), number
            if rest:
                raise SyntaxFault("K104", "Nothing else goes on the 'Do' line.")
            return
        rest = re.sub(r"[ \t]+", " ", rest)
        current.body = ()
        if current.kind == "Channel" and not rest.startswith("send with "):
            raise usage_fault("Native send with <driver>")
        current.body = self._file_jobs(rest) if current.kind == "File" else self._native(rest, number)

    @staticmethod
    def _native(text, number):
        if m := re.fullmatch(rf"send with ({LOWER_NAME})", text):
            return ast.Native("send", m[1], None, number)
        m = re.fullmatch(rf"calculate with ({LOWER_NAME}) ?, ?gives (.+)", text)
        if not m or m[2] not in RESULT_TYPES:
            raise usage_fault("Native send with <driver>  or  Native calculate with <driver>, gives <result-type>")
        return ast.Native("calculate", m[1], m[2], number)

    @staticmethod
    def _file_jobs(text):
        jobs = {}
        for part in text.split(","):
            m = re.fullmatch(rf"(read|write) with ({LOWER_NAME})", part.strip())
            if not m or m[1] in jobs:
                raise usage_fault("Native read with <driver>, write with <driver>")
            jobs[m[1]] = m[2]
        return jobs

    # Closing a definition

    def _finish(self):
        current, self.current = self.current, None
        if not current:
            return
        if current.kind == "Format":
            self._finish_format(current)
        elif current.kind in ("Step", "Channel"):
            self._finish_step(current)
        elif current.body is None and not current.broken:
            self.report.add(current.line, "K602", "There must be a 'Native' line under 'File'.")
        elif isinstance(current.body, dict):
            self.files.append(ast.FileDef(current.name, current.body.get("read"), current.body.get("write"), current.line))

    def _finish_step(self, current):
        body = current.body
        if isinstance(body, StepReader):
            seen, body = body.seen, body.finish()
            if not seen:
                self.report.add(current.body_line, "K105", "There must be at least one step under 'Do'.")
        if body is None or body == ():
            if body is None and not current.broken:
                self.report.add(current.line, "K105", f"The step '{current.name}' has no 'Do' or 'Native' part."
                                if current.kind == "Step" else f"There must be a 'Native' line under 'Channel {current.name}'.")
            return
        if current.foreign:
            body = (ast.Invalid(line=current.body_line), *body)  # its columns are not known, so none is reported as missing
        self._check_params(current, body)
        channel = current.name if current.kind == "Channel" else None
        word = f"Send {channel}" if channel else current.name
        self.steps.append(ast.StepDef(word, tuple(current.params), body, current.line, channel))

    def _check_params(self, current, body):
        native = body if isinstance(body, ast.Native) else None
        for param in current.params:
            if native is None and (param.name in RESERVED or param.name in ("yes", "no", "evet", "today")):
                self.report.add(param.line, "K608", f"'{param.name}' is a word of the language; "
                                 "it cannot be a parameter name in a step with a 'Do' body.")
            if native and native.job == "send" and param.type in ("column", "new column"):
                self.report.add(param.line, "K608", f"A 'send' step has no parameter of type '{param.type}'; use 'text'.")
        if native and native.job == "calculate" and not current.broken:
            if [p.type for p in current.params].count("new column") != 1:
                self.report.add(current.line, "K608", "A 'calculate' step must have exactly one 'new column' parameter.")

    def _finish_format(self, current):
        if current.broken:
            return
        missing = [n for n in ("decimal", "thousands", "date", "yes", "no") if n not in current.fields]
        if missing:
            self.report.add(current.line, "K609", f"A field of Format is missing: {', '.join(missing)}.")
            return
        found = Format(**current.fields)
        if problem := _format_problem(found):
            self.report.add(current.line, "K609", problem)
        else:
            self.format = found


def _format_problem(fmt):
    if fmt.decimal not in (".", ","):
        return "decimal must be '.' or ','."
    if fmt.thousands not in (".", ",", "'", " ", "") or fmt.thousands == fmt.decimal:
        return "thousands '.', ',', \"'\", a space or an empty text, and it must differ from decimal."
    m = re.fullmatch(r"(DD|MM|YYYY)([./-])(DD|MM|YYYY)\2(DD|MM|YYYY)", fmt.date)
    if not m or len({m[1], m[3], m[4]}) != 3:
        return "date holds DD, MM and YYYY once each, with the same separator: DD.MM.YYYY"
    yes, no = fold(fmt.yes.strip()), fold(fmt.no.strip())
    if not yes or not no or yes == no or yes == "no" or no == "yes":
        return "yes and no cannot be empty or equal, and their meanings cannot be reversed."
    return None
