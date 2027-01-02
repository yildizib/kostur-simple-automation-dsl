"""Syntax tree (spec 5). Built from text alone."""
from dataclasses import dataclass
from typing import Any

from .values import Format


class Name(str):
    """A name that remembers whether it was written in brackets (spec 16.5)."""
    bracketed = False

    @classmethod
    def of(cls, text, bracketed=False):
        name = cls(text)
        name.bracketed = bracketed
        return name

    @property
    def written(self):
        """As it stands in the task, for a message that suggests a line."""
        return f"[{self}]" if self.bracketed else str(self)


class OwnName(Name):
    """A column or word of a library step itself. It equals no name outside the step, even one that is written the same (spec 16.5)."""
    owner = ""  # the step word

    @classmethod
    def within(cls, owner, text):
        name = cls.of(text, getattr(text, "bracketed", False))
        name.owner = owner
        return name

    def __eq__(self, other):
        return isinstance(other, OwnName) and self.owner == other.owner and str(self) == str(other)

    def __ne__(self, other):
        return not self == other

    def __hash__(self):
        return hash((self.owner, str(self)))


# Expressions and conditions

@dataclass(frozen=True)
class Field:
    column: Name

    @property
    def written(self):
        return self.column.written


@dataclass(frozen=True)
class Literal:
    value: Any
    raw: str
    quoted: bool = False
    given: bool = False  # a library parameter or a number of `Choose`; it cannot be meant as a column

    @property
    def written(self):
        if not self.quoted:
            return self.raw
        return '"' + self.raw.replace("\\", r"\\").replace('"', '""').replace("\n", r"\n") + '"'


@dataclass(frozen=True)
class BinOp:
    op: str
    left: Any
    right: Any


@dataclass(frozen=True)
class DatePart:
    """`month of <column>` or `year of <column>`."""
    unit: str  # "month" | "year"
    column: Name


@dataclass(frozen=True)
class Days:
    """`<n> days`, added to a date or taken from it."""
    count: int
    raw: str


@dataclass(frozen=True)
class Template:
    parts: tuple


@dataclass(frozen=True)
class Quoted:
    """A quoted field value; the parameter type decides what it means."""
    raw: str


@dataclass(frozen=True)
class Comparison:
    """`values` is empty for `is empty`, one literal or field, or the literals of `is any of` and `is none of`."""
    column: Name
    operator: str
    values: tuple = ()


@dataclass(frozen=True)
class Joined:
    """Conditions joined by one word; a part in parentheses may be `Joined` itself."""
    word: str  # "and" | "or"
    parts: tuple


Condition = Comparison | Joined


@dataclass(frozen=True)
class Every:
    """All files of a type in a folder."""
    extension: str
    folder: str

    def __str__(self):
        return f"every .{self.extension} in {self.folder}"


@dataclass(frozen=True)
class TableRef:
    kind: str  # "file" | "name"
    name: Name  # several files: their names with commas
    files: tuple = ()  # of kind "file": the files, in the order written
    every: Every | None = None  # the files are found in its folder when the task is bound


@dataclass(frozen=True)
class Arg:
    name: str
    value: Any
    raw: str
    line: int


# Steps

@dataclass(frozen=True, kw_only=True)
class Step:
    line: int


@dataclass(frozen=True)
class Open(Step):
    source: TableRef
    into: Name | None = None  # the new column of `file name as`


@dataclass(frozen=True)
class Call(Step):
    name: Name


@dataclass(frozen=True)
class Match(Step):
    source: TableRef
    key: Name


@dataclass(frozen=True)
class Keep(Step):
    condition: Condition


@dataclass(frozen=True)
class Remove(Step):
    condition: Condition


@dataclass(frozen=True)
class Pick(Step):
    """`Keep [n] highest <column> [per ...]` and `Keep first per ...`; `column` is None for `first`."""
    count: int
    which: str  # "highest" | "lowest" | "latest" | "earliest" | "first"
    column: Name | None
    groups: tuple


@dataclass(frozen=True)
class Fill(Step):
    column: Name
    value: Literal


@dataclass(frozen=True)
class Add(Step):
    name: Name
    value: Any
    places: int | None = None  # `rounded to`


@dataclass(frozen=True)
class Choose(Step):
    name: Name
    cases: tuple
    default: Template | Literal


@dataclass(frozen=True)
class Sort(Step):
    column: Name
    descending: bool


@dataclass(frozen=True)
class Total(Step):
    column: Name
    groups: tuple
    name: Name


@dataclass(frozen=True)
class Average(Step):
    column: Name
    groups: tuple
    name: Name


@dataclass(frozen=True)
class Count(Step):
    groups: tuple
    name: Name


@dataclass(frozen=True)
class Summary(Step):
    """One line of `Summarize`."""
    what: str  # total | average | highest | lowest | latest | earliest | count
    column: Name | None
    name: Name


@dataclass(frozen=True)
class Summarize(Step):
    groups: tuple
    lines: tuple  # of Summary


@dataclass(frozen=True)
class Join(Step):
    column: Name
    groups: tuple


@dataclass(frozen=True)
class Show(Step):
    pass


@dataclass(frozen=True)
class Save(Step):
    file: Name


@dataclass(frozen=True)
class Only(Step):
    columns: tuple


@dataclass(frozen=True)
class Word(Step):
    """A library step. `fault` is a pattern error, reported only if the word is defined (spec 4.1);
    `broken` means a field line was dropped."""
    name: str
    args: tuple = ()
    once_per: Name | None = None
    every_days: int | None = None
    fault: Any = None
    broken: bool = False
    file: str | None = None  # of `Draft <channel> as <file>`
    every_time: bool = False
    if_empty: str | None = None  # "skip" | "stop"


@dataclass(frozen=True)
class Invalid(Step):
    pass


# Files

@dataclass(frozen=True)
class Resource:
    kind: str  # "file" | "every" | "step"
    name: str
    line: int
    role: str | None = None  # "input" | "output"; only for a file
    replacing: bool = False  # an output that keeps no old copy
    every: Every | None = None


@dataclass(frozen=True)
class Reference:
    """An imported library or an approved effect, with its line."""
    name: str
    line: int


@dataclass(frozen=True)
class When:
    """The `When` line (spec 4, 5). `days` is "day", "weekday", a lowercase day name or "month"; `day` only for "month"."""
    days: str
    day: int | None
    hour: int
    minute: int
    line: int


@dataclass(frozen=True)
class Unasked:
    """The line `Send without asking`: the send steps it names and the most records for one run (spec 12.6)."""
    names: tuple
    limit: int
    line: int


@dataclass(frozen=True)
class Task:
    title: str
    imports: tuple
    when: When | None
    uses: tuple
    steps: tuple
    approvals: tuple
    file: str = ""
    unasked: Unasked | None = None


@dataclass(frozen=True)
class Native:
    job: str  # "send" | "calculate"
    driver: str
    result: str | None
    line: int


@dataclass(frozen=True)
class Param:
    name: str
    type: str
    line: int


@dataclass(frozen=True)
class StepDef:
    name: str
    params: tuple
    body: Any  # tuple of steps | Native
    line: int
    channel: str | None = None  # the name after `Send` and `Draft`; `name` is then `Send <channel>`


@dataclass(frozen=True)
class FileDef:
    extension: str
    reader: str | None
    writer: str | None
    line: int


@dataclass(frozen=True)
class Library:
    name: str
    imports: tuple
    steps: tuple
    files: tuple
    format: Format | None = None
    file: str = ""


def files_read(step):
    """The data files that a step reads."""
    return step.source.files if isinstance(step, (Open, Match)) else ()
