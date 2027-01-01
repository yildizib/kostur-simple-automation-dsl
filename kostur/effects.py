"""What a task does to the outside world; built by the engine, applied by runner.py (spec 12, 13)."""
from dataclasses import dataclass, field
from itertools import zip_longest
from typing import Any

from .values import kind_of, render


@dataclass(frozen=True)
class Message:
    """One record: what is sent, or one row of a file as it is shown."""
    fields: Any
    key: str | None
    origin: str
    numbers: tuple = ()  # (column, number) of the columns the record was made from, for the approval screen


def numbers_of(row, columns):
    return tuple((c, row.values[c]) for c in columns if row.values[c] is not None and kind_of(row.values[c]).value == "number")


@dataclass(frozen=True)
class SaveEffect:
    file: str
    table: Any
    place: tuple  # (line, where)
    old: str  # what becomes of an old file: "ask", "keep" or "replace" (outputs.py)
    what: str = field(default="rows", kw_only=True)  # or "drafts"
    filters: tuple = field(default=(), kw_only=True)  # sentences: which rows the steps before left in
    warnings: tuple = field(default=(), kw_only=True)  # (code, message) of the notices about these rows

    def count(self):
        return len(self.table.rows)

    def records(self, fmt):
        return tuple(Message({c: "" if v is None else render(v, fmt) for c, v in row.values.items()}, None, "",
                             numbers_of(row, self.table.columns)) for row in self.table.rows)

    def title(self):
        return f"{self.count()} {self.what} will be written to {self.file}"


@dataclass(frozen=True)
class StoredSave(SaveEffect):
    """A `Save` prepared earlier: the bytes are already made, there is no table (spec 12.4)."""
    shown: tuple  # the rows as the approval screen shows them
    data: bytes

    def count(self):
        return len(self.shown)

    def records(self, fmt):
        return self.shown


@dataclass(frozen=True)
class SendEffect:
    word: str
    driver: Any
    messages: tuple
    identity: Any  # history.Identity
    place: tuple
    every_days: int | None = None
    unclear: Any = None  # the day of an attempt after which nobody knows whether these records arrived (spec 13.3)
    filters: tuple = ()
    warnings: tuple = ()
    free: bool = False  # goes out without a question (spec 12.6)

    def count(self):
        return len(self.messages)

    def records(self, fmt):
        return self.messages

    def title(self):
        if self.unclear:
            return f"{self.word}: {len(self.messages)} records may have arrived already"
        return f"{self.word}: {len(self.messages)} records will be sent"


def listing(records, remarks=()):
    """Every record with all its fields, one field per line, and its remark if there is one."""
    lines = []
    for fields, remark in zip_longest(records, remarks):
        lines += [f"    {name}: {value}" for name, value in fields.items()] + ([f"    ({remark})"] if remark else []) + [""]
    return lines
