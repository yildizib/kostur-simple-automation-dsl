"""What was sent before, and what nobody knows about (spec 13.3)."""
import json
from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import NamedTuple

from .errors import Fault
from .evaluate import describe
from .parser import DAY_NAMES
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


class Attempt(NamedTuple):
    """When a record was handed over."""
    day: date  # the real one
    planned: date


@dataclass
class Sent:
    """What one step sent: the days of the last sending."""
    keys: dict = field(default_factory=dict)  # of `once per` -> the planned day
    addresses: dict = field(default_factory=dict)  # -> the real day
    unclear: dict = field(default_factory=dict)  # key, or address with `every time` -> Attempt

    def last_day(self):
        return max([*self.keys.values(), *self.addresses.values(), *(a.day for a in self.unclear.values())], default=None)


def planned_day(when, today):
    """The latest day, up to today, on which the `When` line asks for a run; without one, today."""
    def asked(day):
        if when is None or when.days == "day":
            return True
        if when.days == "month":
            return day.day == when.day
        return day.weekday() < 5 if when.days == "weekday" else DAY_NAMES[day.weekday()] == when.days
    return next(day for day in (today - timedelta(days=back) for back in range(32)) if asked(day))


def identity_of(title, step):
    first = next(iter(step.values.values()), "")
    return Identity(title, step.word, describe(first), str(step.once_per or ""))


def same(value):
    """The text by which two keys or addresses are compared."""
    return fold(key_text(value))


def address_of(fields):
    """The first field of a channel says who it goes to."""
    return next(iter(fields.values()), None)


def _mark(message):
    """What an unclear record is known by."""
    return same(address_of(message.fields) if message.key is None else message.key)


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
            return {Identity(*(_text(step[name]) for name in Identity._fields)):
                    Sent(_days(step["keys"]), _days(step["addresses"]), _attempts(step["unclear"])) for step in data["steps"]}
        except (OSError, ValueError, AttributeError, TypeError, KeyError):
            raise Fault("K506", f"The history of sending cannot be read: {PATH}. "
                                "Stopped so that nobody gets it twice; fix the file.") from None

    def already_sent(self, identity, key, planned, every_days):
        """The rule of 13.2 step 5."""
        last = self.load().get(identity, Sent()).keys.get(same(key))
        return bool(last) and (every_days is None or (planned - last).days < every_days)

    def unclear(self, identity, message):
        """The Attempt after which nobody knows whether the record arrived, or None."""
        return self.load().get(identity, Sent()).unclear.get(_mark(message))

    def last_sent_to(self, task, step, address):
        """The latest day on which a step of that name in the task really sent to the address, or None."""
        days = [sent.addresses.get(same(address)) for identity, sent in self.load().items() if identity[:2] == (task, step)]
        return max(filter(None, days), default=None)

    def begin(self, identity, message, attempt):
        """Before a record is handed over: from now on it is unclear. Returns the older unclear Attempt, or None."""
        unclear = self.load().setdefault(identity, Sent()).unclear
        before = unclear.get(_mark(message))
        unclear[_mark(message)] = attempt
        self._write()
        return before

    def refused(self, identity, message, before):
        """The record of the last `begin` certainly did not arrive. About an older attempt this says nothing."""
        unclear = self.load()[identity].unclear
        del unclear[_mark(message)]
        if before:
            unclear[_mark(message)] = before
        self._write()

    def arrived(self, identity, message):
        """The record of the last `begin` was sent."""
        sent = self.load()[identity]
        attempt = sent.unclear.pop(_mark(message), None)
        if attempt is None:  # another record with the same address has settled it
            return
        if message.key is not None:
            _later(sent.keys, same(message.key), attempt.planned)
        _later(sent.addresses, same(address_of(message.fields)), attempt.day)
        self._write()

    def lost(self, identity, own, titles):
        """(old identity, last day) if the step starts from zero although it has an older history, else None (U05).

        `own` are the identities of the task, `titles` the names of the tasks in the folder."""
        sent = self.load()
        if identity in sent and sent[identity].last_day():
            return None
        found = [(old, s.last_day()) for old, s in sent.items()
                 if old.step == identity.step and old not in own and (s.unclear or (identity.once_per and s.keys))
                 and (old.task == identity.task
                      or old.task not in titles and (old.to == identity.to or old.once_per == identity.once_per))]
        return max(found, key=lambda pair: pair[1], default=None)

    def _write(self):
        steps = [{**i._asdict(), "keys": _written(s.keys), "addresses": _written(s.addresses),
                  "unclear": {mark: [day.isoformat() for day in attempt] for mark, attempt in s.unclear.items()}}
                 for i, s in self.load().items() if s.last_day()]
        self.folder.write_bytes(PATH, json.dumps({"version": VERSION, "steps": steps}, ensure_ascii=False, indent=1).encode("utf-8"))


def _later(days, name, day):
    days[name] = max(day, days.get(name, day))


def _text(value):
    if not isinstance(value, str):
        raise TypeError(value)
    return value


def _days(data):
    return {key: date.fromisoformat(day) for key, day in data.items()}


def _attempts(data):
    return {mark: Attempt(date.fromisoformat(day), date.fromisoformat(planned)) for mark, (day, planned) in data.items()}


def _written(days):
    return {key: day.isoformat() for key, day in days.items()}
