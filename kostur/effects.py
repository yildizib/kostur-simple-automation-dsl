"""What a task does to the outside world; built by the engine, applied by runner.py (spec 12, 13)."""
from dataclasses import dataclass, field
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
    identity: str
    place: tuple
    every_days: int | None = None

    def title(self):
        return f"{self.word}: {len(self.messages)} records will be sent"


def listing(records):
    """Every record with all its fields, one field per line."""
    lines = []
    for fields in records:
        lines += [f"    {name}: {value}" for name, value in fields.items()] + [""]
    return lines
