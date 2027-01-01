"""The contract between a `Native` line and installed Python code (spec 16.6)."""
from dataclasses import dataclass, field
from typing import Any, Callable

from .errors import Fault


class DriverFault(Fault):
    """Raised by a driver to report a specific diagnostic, such as K404. From `send` it says that the record did not arrive."""


class Unclear(DriverFault):
    """Raised by `send`: nobody knows whether the record arrived (spec 13.3)."""


@dataclass(frozen=True)
class Driver:
    """Give the functions of the jobs it does.

    read(source) -> [(row number, [raw cell])]     source: name, read_bytes()
    write(target, columns, rows)                   target: name, write_bytes(data), text(value), decimal
    validate(fields) -> error text or None
    prepare(context) -> session with `note` and close(); called before any effect, must not connect
    send(fields, context)                          context: folder, title, today, session
                                                   DriverFault("B04", ...) skips just this record;
                                                   Unclear("K503", ...) if it may have arrived
    check(constants) -> error text or None
    calculate(fields) -> value                     fields: dict, plus fields.text(name)
    """
    name: str
    params: dict = field(default_factory=dict)  # name -> type, without the result column
    read: Callable | None = None
    write: Callable | None = None
    validate: Callable | None = None
    prepare: Callable | None = None
    send: Callable | None = None
    check: Callable | None = None
    calculate: Callable | None = None


class Fields(dict):
    """The values of one row, handed to a driver."""

    def __init__(self, values, as_text):
        super().__init__(values)
        self._as_text = as_text

    def text(self, name):
        """Canonical text of a value under the Format in effect."""
        return self._as_text(self[name])


@dataclass(frozen=True)
class Source:
    name: str
    folder: Any

    def read_bytes(self):
        return self.folder.read_bytes(self.name)


@dataclass(frozen=True)
class Target:
    name: str
    folder: Any
    text: Callable
    decimal: str = ","  # of the Format in effect

    def write_bytes(self, data):
        self.folder.write_bytes(self.name, data)


@dataclass(frozen=True)
class SendContext:
    folder: Any
    title: str
    today: Any
    session: Any = None
