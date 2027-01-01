"""What was sent before (spec 13.3)."""
import json
from dataclasses import dataclass, field
from datetime import date
from typing import NamedTuple

from .errors import Fault
from .evaluate import describe
from .values import fold, key_text

PATH = ".kostur/sent.json"
OLD_PATH = ".kostur/gonderilen.json"  # of 0.1.0: found, never read
VERSION = 2


class Identity(NamedTuple):
    """Which send step of which task. Another identity has a history of its own."""
    task: str
    step: str
    to: str  # the first field as the task writes it
    once_per: str  # empty with `every time`


@dataclass
class Sent:
    """What one step sent: the days of the last sending."""
    keys: dict = field(default_factory=dict)  # of `once per`
    addresses: dict = field(default_factory=dict)


def identity_of(title, step):
    first = next(iter(step.values.values()), "")
    return Identity(title, step.word, describe(first), str(step.once_per or ""))


def same(value):
    """The text by which two keys or addresses are compared."""
    return fold(key_text(value))


def address_of(fields):
    """The first field of a channel says who it goes to."""
    return next(iter(fields.values()), None)


def sent_notice(keys):
    return f"Sent before, skipped: {len(keys)} records ({', '.join(keys[:5])})"


class History:
    """Read when first needed; a missing file is an empty history, a corrupt or an old one is an error."""

    def __init__(self, folder):
        self.folder, self._sent = folder, None

    def load(self):
        """{Identity: Sent}. Raises K506, so a step calls it before anything is sent."""
        if self._sent is None:
            if self.folder.exists(OLD_PATH):
                raise Fault("K506", f"{OLD_PATH} is the history of sending of version 0.1.0, and this version cannot use it. "
                                    "Stopped so that nobody gets it twice. Look in that file who was sent to, leave them out of the task "
                                    "if they should not get it again, then delete the file.")
            self._sent = self._read() if self.folder.exists(PATH) else {}
        return self._sent

    def _read(self):
        try:
            data = json.loads(self.folder.read_bytes(PATH).decode("utf-8"))
            if data["version"] != VERSION:
                raise ValueError(data["version"])
            return {Identity(*(_text(step[name]) for name in Identity._fields)): Sent(_days(step["keys"]), _days(step["addresses"]))
                    for step in data["steps"]}
        except (OSError, ValueError, AttributeError, TypeError, KeyError):
            raise Fault("K506", f"The history of sending cannot be read: {PATH}. "
                                "Stopped so that nobody gets it twice; fix the file.") from None

    def already_sent(self, identity, key, today, every_days):
        """The rule of 13.2 step 5."""
        last = self.load().get(identity, Sent()).keys.get(same(key))
        return bool(last) and (every_days is None or (today - last).days < every_days)

    def last_sent_to(self, task, step, address):
        """The latest day on which a step of that name in the task really sent to the address, or None."""
        days = [sent.addresses.get(same(address)) for identity, sent in self.load().items() if identity[:2] == (task, step)]
        return max(filter(None, days), default=None)

    def record(self, identity, message, day):
        sent = self.load().setdefault(identity, Sent())
        if message.key is not None:
            sent.keys[same(message.key)] = day
        sent.addresses[same(address_of(message.fields))] = day
        steps = [{**i._asdict(), "keys": _written(s.keys), "addresses": _written(s.addresses)} for i, s in self.load().items()]
        self.folder.write_bytes(PATH, json.dumps({"version": VERSION, "steps": steps}, ensure_ascii=False, indent=1).encode("utf-8"))


def _text(value):
    if not isinstance(value, str):
        raise TypeError(value)
    return value


def _days(data):
    return {key: date.fromisoformat(day) for key, day in data.items()}


def _written(days):
    return {key: day.isoformat() for key, day in days.items()}
