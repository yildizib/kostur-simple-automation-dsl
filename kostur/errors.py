"""Diagnostics (spec 15)."""
from dataclasses import dataclass


@dataclass(frozen=True, order=True)
class Diagnostic:
    line: int
    code: str
    message: str
    where: str = ""  # "x.lib, line 8" when the fault is inside a library

    @property
    def is_error(self):
        return self.code.startswith("K")

    def __str__(self):
        place = f"Line {self.line}" + (f" ({self.where})" if self.where else "")
        return f"{place}: {self.message} [{self.code}]"


class Fault(Exception):
    """A problem without a place yet; whoever knows the line turns it into a Diagnostic."""

    def __init__(self, code, message, column=None):
        super().__init__(f"{message} [{code}]")
        self.column = column  # the column that is missing, for K301
        self.code = code
        self.message = message


class SyntaxFault(Fault):
    """A fault inside one line; the parser adds the line number."""


class Report:
    """Collects diagnostics. While a `Step` body is processed, the call line comes first (spec 15)."""

    def __init__(self):
        self.found, self.frames = [], []

    def add(self, line, code, message):
        where = ""
        if self.frames:
            where, line = f"{self.frames[-1][0]}, line {line}", self.frames[0][1]
        diagnostic = Diagnostic(line, code, message, where)
        if diagnostic not in self.found:
            self.found.append(diagnostic)

    def fault(self, line, fault):
        self.add(line, fault.code, fault.message)

    def enter(self, file, line):
        """A frame for the body of a step defined in `file` and called on `line`."""
        return _Frame(self, (file, line))

    @property
    def errors(self):
        return [d for d in self.sorted() if d.is_error]

    def sorted(self):
        return sorted(self.found)


class _Frame:
    def __init__(self, report, frame):
        self.report, self.frame = report, frame

    def __enter__(self):
        self.report.frames.append(self.frame)

    def __exit__(self, *_):
        self.report.frames.pop()
