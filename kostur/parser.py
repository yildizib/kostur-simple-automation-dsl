"""Task files to syntax trees (spec 2, 4). Opens no files."""
import re

from . import ast
from .errors import SyntaxFault
from .library_parser import parse_library
from .lines import (
    LIBRARY_ONLY, LOWER_NAME, SECTIONS, SENDING, STEP_WORD, LineReport, content, head_of, names, no_problem, read_lines, refuse_draft,
)
from .steps import StepReader
from .text import Src, is_file_name, parse_every, parse_file, parse_name
from .values import fold

__all__ = ["parse_task", "parse_library"]

WHEN_FORMS = ("every day at 09:00", "every weekday at 09:00", "every Monday at 09:00", "every month on day 1 at 09:00")
WHEN = re.compile(r"every (?:month on day (?P<day>0?[1-9]|1\d|2[0-8])|(?P<days>\w+)) at "
                  r"(?P<hour>[01]?\d|2[0-3]):(?P<minute>[0-5]\d)", re.ASCII)
DAY_NAMES = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")


def parse_task(data, file=""):
    """(Task, diagnostics). The tree is always returned, however incomplete."""
    report = LineReport(file)
    parser = _TaskParser(report)
    try:
        lines = read_lines(data)
    except SyntaxFault as fault:
        report.fault(1, fault)
        return parser.task(file), report.sorted()
    parser.read(lines)
    return parser.task(file), report.sorted()


class _TaskParser:
    def __init__(self, report):
        self.report, self.steps = report, StepReader(report)
        self.title, self.when, self.unasked = "", None, None
        self.imports, self.uses, self.approvals = [], [], []
        self.section, self.last, self.used = None, -1, set()
        self.comma = None  # the number of a `Use` line that ends with a comma

    def task(self, file):
        return ast.Task(self.title, tuple(self.imports), self.when, tuple(self.uses), self.steps.finish(),
                        tuple(self.approvals), file, self.unasked)

    def read(self, lines):
        if not lines:
            self.report.add(1, "K102", "The task is empty; write the name of the task on the first line.")
            return
        first = lines[0]
        if head_of(first, SECTIONS):
            self.report.add(first.number, "K102", "The name of the task is missing; "
                            "the first line is the name and does not start with a section word.")
        else:
            self.title = re.sub(r"[ \t]+", " ", first.text)
            lines = lines[1:]
        do_line = None
        for line in lines:
            head = None if line.indented else head_of(line, SECTIONS)
            goes_on = line.indented and not head_of(line, SECTIONS)
            if not goes_on:
                self._end_use()
            try:
                if self.comma and goes_on:
                    self._use(line.text, line.number)
                elif head:
                    self.section = head[0]
                    if head[0] == "Do" and do_line is None:
                        do_line = line.number
                    self._section(*head, line.number)
                elif line.indented and self.section == "Do":
                    self.steps.feed(line)
                else:
                    raise self._stray(line)
            except SyntaxFault as fault:
                self.report.fault(line.number, fault)
        self._end_use()
        self.steps.finish()
        if not self.steps.seen:
            self.report.add(do_line or first.number, "K105", "The task has no step; write at least one step under 'Do'.", always=True)

    def _stray(self, line):
        if head_of(line, ("Problem",)):
            return no_problem()
        if head := head_of(line, LIBRARY_ONLY):
            return SyntaxFault("K202", f"'{head[0]}' is used only in a .lib file.")
        if line.indented and head_of(line, SECTIONS):
            return SyntaxFault("K104", f"A section word starts the line, without indentation: {line.text}")
        if not line.indented and self.section == "Do":
            self.steps.seen = True
            return SyntaxFault("K104", f"Steps are indented; put two spaces at the start of the line: {line.text}")
        if line.indented and self.section == "Use":
            return SyntaxFault("K104", f"To go on with the Use line here, put a comma at the end of the line before: {line.text}")
        return SyntaxFault("K104", f"This line is not understood: {line.text}")

    def _section(self, word, rest, number):
        order = SECTIONS.index(word)
        repeated = word in self.used
        misplaced = order < self.last
        self.used.add(word)
        self.last = max(self.last, order)
        if repeated:
            raise SyntaxFault("K103", f"'{word}' is written twice; join them on one line.")
        if misplaced:
            raise SyntaxFault("K103", f"'{word}' is in the wrong place. The order is: {', '.join(SECTIONS)}.")
        if word == "Do":
            if rest:
                raise SyntaxFault("K104", "Nothing else goes on the 'Do' line; the steps go on the lines below.")
            return
        content(word, rest)
        if word == "Import":
            self.imports += names(rest, LOWER_NAME, number, "library name")
        elif word == "When":
            self.when = _when(rest, number)
        elif word == "Use":
            self._use(rest, number)
        elif word == "Ask me":
            m = re.match(r"before[ \t]+", rest)
            if not m:
                raise SyntaxFault("K104", "It is written like this: Ask me before <effect>, ...")
            self.approvals += names(rest[m.end():], rf"{SENDING}|{STEP_WORD}", number, "effect name", "Ask me")
        elif word == "Send without asking":
            self.unasked = _unasked(rest, number)

    def _use(self, text, number):
        """One line of `Use`; after a comma at its end the next indented line goes on."""
        self.comma = number if text.endswith(",") else None
        parts = Src.of(text).split(",")
        fault = None
        for part in parts[:-1] if self.comma else parts:
            try:
                self.uses.append(self._resource(part, number))
            except SyntaxFault as found:  # the other names of the line still count
                fault = fault or found
        if fault:
            raise fault

    def _end_use(self):
        if self.comma:
            self.report.add(self.comma, "K104", "The Use line ends with a comma, but nothing follows. "
                            "Remove the comma, or go on in the next line, with spaces at its start.")
        self.comma = None

    @staticmethod
    def _resource(src, number):
        found, role = src.find("as"), None
        if found:
            whole, (src, role) = src.text, src.cut(found)
            if role.text not in ("input", "output", "output replacing old") or not src:
                raise SyntaxFault("K203", f"'{whole}' is not understood. It is written like this: <file> as input, <file> as output "
                                  "or <file> as output replacing old. "
                                  "If 'as' belongs to the name of the file, write the name in square brackets.")
        refuse_draft(src.text, "Use")
        if re.fullmatch(rf"{SENDING}|{STEP_WORD}", src.text):
            if role:
                raise SyntaxFault("K203", f"Only a file is input or output; write only {src.text}.")
            return ast.Resource("step", src.text, number)
        if every := parse_every(src):
            if role and role.text != "input":
                raise SyntaxFault("K203", f"'{every}' is only read. Write it without a role or 'as input', "
                                  "and name each file that is written.")
            return ast.Resource("every", str(every), number, role.text if role else None, every=every)
        if not is_file_name(parse_name(src)):
            raise SyntaxFault("K107", f"'{src.text}' is neither a file name nor a step word; write the file with its extension.")
        return ast.Resource("file", parse_file(src), number, role.text.split(" ")[0] if role else None,
                            role is not None and "replacing" in role.text)


def _unasked(rest, number):
    """The line `Send without asking` (spec 4): channels or step words, then the limit."""
    m = re.fullmatch(r"(.+?)[ \t]*,[ \t]*at[ \t]+most[ \t]+([0-9]+)", rest)
    if not m or int(m[2]) == 0:
        raise SyntaxFault("K104", "It is written like this, with the largest number of messages for one run: "
                                  "Send without asking <channel>, at most <number>")
    found = []
    for part in Src.of(m[1]).split(","):
        if part.text == "Save":
            raise SyntaxFault("K107", "'Save' sends nothing. To write a file without a question, write on the Use line: <file> as output")
        if re.fullmatch(SENDING, part.text):
            raise SyntaxFault("K107", f"Write only the channel: Send without asking {part.text.removeprefix('Send ')}, at most {m[2]}")
        if not re.fullmatch(rf"{LOWER_NAME}|{STEP_WORD}", part.text):
            raise SyntaxFault("K107", f"'{part.text}' is not a valid channel.")
        found.append(f"Send {part.text}" if re.fullmatch(LOWER_NAME, part.text) else part.text)
    return ast.Unasked(tuple(found), int(m[2]), number)


def _when(rest, number):
    """The `When` line (spec 4). Anything else is K113."""
    text = " ".join(rest.split())
    m = WHEN.fullmatch(text)
    if m and m["day"]:
        return ast.When("month", int(m["day"]), int(m["hour"]), int(m["minute"]), line=number)
    if m and (m["days"] in ("day", "weekday") or fold(m["days"]) in DAY_NAMES):
        return ast.When(fold(m["days"]), None, int(m["hour"]), int(m["minute"]), line=number)
    raise SyntaxFault("K113", f"The When line is not understood: '{text}'. Valid forms: {', '.join(WHEN_FORMS)}.")
