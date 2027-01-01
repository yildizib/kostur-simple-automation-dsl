"""The waiting file of a prepared task (spec 12.4)."""
import base64
import hashlib
import json
from dataclasses import asdict, dataclass, replace
from datetime import date
from decimal import Decimal

from .drivers import Fields
from .effects import Message, SendEffect, StoredSave
from .errors import Fault
from .history import Identity, same
from .outputs import ASK, KEEP, REPLACE
from .values import Format, canonical

FOLDER = ".kostur/pending"
NOT_FREE = "B14"  # the warning that says why a record was not sent without a question


def path_of(name):
    return f"{FOLDER}/{name}.json"


@dataclass(frozen=True)
class Unasked:
    """What went out without a question right after a preparation (spec 12.6)."""
    sent: tuple = ()  # (step word, address) of every record
    stopped: str = ""  # why the sending stopped, or nothing


@dataclass(frozen=True)
class Waiting:
    day: date
    planned: date  # spec 13.3
    title: str
    digest: str
    libs: tuple  # the lib/ files the task loaded
    fmt: Format
    notices: tuple  # texts
    failure: tuple  # texts; empty if the preparation worked
    effects: tuple  # StoredSave and SendEffect
    unasked: Unasked = Unasked()


def digest(env, task, libs):
    """SHA-256 over the task file and the library files it loaded (spec 12.4)."""
    parts = [task]
    for path in libs:
        parts += [path.encode(), env.read_bytes(path) if env.exists(path) else b"missing"]
    total = hashlib.sha256()
    for part in parts:
        total.update(hashlib.sha256(part).digest())
    return total.hexdigest()


def set_aside(env, name):
    """Keeps an unreadable waiting file under another name, which is returned."""
    path, number = path_of(name), 1
    while not env.add_copy(path, copy := f"{path}.damaged" + (f"-{number}" if number > 1 else "")):
        number += 1
    return copy


def names(env):
    return [name[:-len(".json")] for name in (env.files_in(FOLDER) or []) if name.endswith(".json")]


def write(env, name, preparations):
    """The last one is the newest; of the others only those with effects are kept."""
    kept = [_encode(w) for w in preparations[:-1] if w.effects] + [_encode(preparations[-1])]
    data = json.dumps({"preparations": kept}, ensure_ascii=False, indent=1).encode("utf-8")
    try:
        env.write_bytes(path_of(name), data)
    except OSError as error:
        raise Fault("K503", f"{path_of(name)} could not be written: {error}") from error


def read(env, name, drivers):
    """The preparations of the waiting file, the newest last; () if the task was never prepared. K511 if it cannot be read."""
    path = path_of(name)
    if not env.exists(path):
        return ()
    try:
        found = tuple(_decode(data, drivers) for data in json.loads(env.read_bytes(path).decode("utf-8"))["preparations"])
        if not found:
            raise ValueError("no preparation")
        return found
    except (OSError, ValueError, KeyError, TypeError, AttributeError, ArithmeticError):
        raise Fault("K511", f"The waiting file cannot be read: {path}. "
                            "Prepare the task again (kostur prepare); the damaged file is kept under another name.") from None


def without_replaced(old, new, written, identity):
    """What still waits of an older preparation beside a new one (spec 12.4), which wrote the files `written`.

    `identity` tells which names mean the same file."""
    files = {identity(file) for file in written} | {identity(e.file) for e in new.effects if isinstance(e, StoredSave)}
    keys = {e.identity: {same(m.key) for m in e.messages if m.key is not None} for e in new.effects if isinstance(e, SendEffect)}
    kept = []
    for effect in old.effects:
        if isinstance(effect, SendEffect):
            taken = keys.get(effect.identity, ())
            effect = replace(effect, messages=tuple(m for m in effect.messages if m.key is None or same(m.key) not in taken))
            if effect.messages:
                kept.append(effect)
        elif identity(effect.file) not in files:
            kept.append(effect)
    return replace(old, effects=tuple(kept))


def older(preparations):
    """The preparations before the last one that still have something waiting, the newest first."""
    return [waiting for waiting in reversed(preparations[:-1]) if waiting.effects]


def summary(waiting):
    """Lines for `pending`; no table data."""
    if waiting.failure:
        return ["The preparation failed:"] + [f"  {text}" for text in waiting.failure]
    return _went_out(waiting.unasked) + (waits(waiting) or ["Nothing is waiting for approval."])


def waits(waiting):
    """One line for every effect that waits, and why it was not sent without a question."""
    lines = []
    for effect in waiting.effects:
        lines += [f"- {effect.title()}"] + [f"  {text}." for code, text in effect.warnings if code == NOT_FREE]
    return lines


def _went_out(unasked):
    """To whom it went, for every step; the addresses are ones that a person approved."""
    whom = {}
    for word, address in unasked.sent:
        whom.setdefault(word, []).append(address)
    lines = [f"- {word}: {len(names)} records sent without a question, to {', '.join(names)}" for word, names in whom.items()]
    return lines + ([f"The sending stopped: {unasked.stopped}"] if unasked.stopped else [])


def _encode(waiting):
    return {"day": waiting.day.isoformat(), "planned": waiting.planned.isoformat(),
            "title": waiting.title, "digest": waiting.digest, "libs": list(waiting.libs),
            "format": asdict(waiting.fmt), "notices": list(waiting.notices), "failure": list(waiting.failure),
            "effects": [_encode_effect(effect) for effect in waiting.effects],
            "unasked": {"sent": [list(one) for one in waiting.unasked.sent], "stopped": waiting.unasked.stopped}}


def _encode_effect(effect):
    common = {"place": list(effect.place), "filters": list(effect.filters), "warnings": [list(warning) for warning in effect.warnings]}
    if isinstance(effect, StoredSave):
        return {"kind": "save", "file": effect.file, "old": effect.old, "what": effect.what, **common,
                "rows": [_encode_message(row) for row in effect.shown], "data": base64.b64encode(effect.data).decode("ascii")}
    return {"kind": "send", "word": effect.word, "driver": effect.driver.name, "identity": list(effect.identity),
            "every_days": effect.every_days, **common, "messages": [_encode_message(m) for m in effect.messages]}


def _encode_message(message):
    return {"fields": {name: _encode_value(value) for name, value in message.fields.items()}, "key": message.key, "origin": message.origin,
            "numbers": [[column, str(number)] for column, number in message.numbers]}


def _decode_message(data, fmt):
    return Message(Fields({field: _decode_value(*value) for field, value in data["fields"].items()}, lambda value: canonical(value, fmt)),
                   None if data["key"] is None else _text(data["key"]), _text(data["origin"]),
                   tuple((_text(column), Decimal(number)) for column, number in data["numbers"]))


def _encode_value(value):
    if isinstance(value, bool):
        return ["yes/no", value]
    if isinstance(value, Decimal):
        return ["number", str(value)]
    if isinstance(value, date):
        return ["date", value.isoformat()]
    return ["text", value]


def _decode_value(kind, value):
    if kind == "yes/no" and isinstance(value, bool):
        return value
    if isinstance(value, str):
        if kind == "text":
            return value
        if kind == "number":
            return Decimal(value)
        if kind == "date":
            return date.fromisoformat(value)
    raise ValueError(kind)


def _decode(data, drivers):
    fmt = Format(**data["format"])
    return Waiting(date.fromisoformat(data["day"]), date.fromisoformat(data["planned"]),
                   _text(data["title"]), _text(data["digest"]), tuple(map(_text, data["libs"])), fmt,
                   tuple(map(_text, data["notices"])), tuple(map(_text, data["failure"])),
                   tuple(_decode_effect(effect, fmt, drivers) for effect in data["effects"]),
                   Unasked(tuple((_text(word), _text(address)) for word, address in data["unasked"]["sent"]),
                           _text(data["unasked"]["stopped"])))


def _text(value):
    if not isinstance(value, str):
        raise ValueError(value)
    return value


def _decode_effect(data, fmt, drivers):
    line, where = data["place"]
    place = (int(line), _text(where))
    story = {"filters": tuple(map(_text, data["filters"])),
             "warnings": tuple((_text(code), _text(text)) for code, text in data["warnings"])}
    if data["kind"] == "save":
        if data["old"] not in (ASK, KEEP, REPLACE):
            raise ValueError(data["old"])
        return StoredSave(_text(data["file"]), None, place, data["old"], tuple(_decode_message(row, fmt) for row in data["rows"]),
                          base64.b64decode(data["data"], validate=True), what=_text(data["what"]), **story)
    name = _text(data["driver"])
    if name not in drivers:
        raise Fault("K605", f"The driver '{name}' is not installed.")
    messages = tuple(_decode_message(m, fmt) for m in data["messages"])
    every = None if data["every_days"] is None else int(data["every_days"])
    return SendEffect(_text(data["word"]), drivers[name], messages, Identity(*map(_text, data["identity"])), place, every, **story)
