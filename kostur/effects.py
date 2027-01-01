"""What a task does to the outside world; built by the engine, applied by runner.py (spec 12, 13)."""
from dataclasses import dataclass, field
from itertools import zip_longest
from typing import Any


@dataclass(frozen=True)
class SaveEffect:
    file: str
    table: Any
    place: tuple  # (line, where)
    old: str  # what becomes of an old file: "ask", "keep" or "replace" (outputs.py)
    what: str = field(default="rows", kw_only=True)  # or "drafts"

    def count(self):
        return len(self.table.rows)

    def title(self):
        return f"{self.count()} {self.what} will be written to {self.file}"


@dataclass(frozen=True)
class StoredSave(SaveEffect):
    """A `Save` prepared earlier: the bytes are already made, there is no table (spec 12.4)."""
    row_count: int
    data: bytes

    def count(self):
        return self.row_count


@dataclass(frozen=True)
class Message:
    fields: Any
    key: str | None
    origin: str


@dataclass(frozen=True)
class SendEffect:
    word: str
    driver: Any
    messages: tuple
    identity: Any  # history.Identity
    place: tuple
    every_days: int | None = None
    unclear: Any = None  # the day of an attempt after which nobody knows whether these records arrived (spec 13.3)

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
