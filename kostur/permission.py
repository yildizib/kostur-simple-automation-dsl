"""Sending without a question: what a person has approved for a task so far (spec 12.6)."""
import json
from dataclasses import replace

from .effects import SendEffect
from .errors import Fault
from .history import Identity, address_of, same
from .pending import NOT_FREE, digest
from .values import canonical

FOLDER = ".kostur/approved"
NAMED = 5  # addresses in one warning


class Permission:
    """Holds for one version of the task and its libraries; after a change nothing is approved any more."""

    def __init__(self, env, name, version, rule, fmt):
        self.env, self.path, self.version, self.rule, self.fmt = env, f"{FOLDER}/{name}.json", version, rule, fmt
        self.approved = self._read()  # Identity -> addresses a person said yes to

    def _read(self):
        """Without a file, with one of another version or one that cannot be read, nothing is approved: then a person is asked."""
        try:
            data = json.loads(self.env.read_bytes(self.path).decode("utf-8"))
            if data["version"] != self.version:
                return {}
            return {Identity(**step["step"]): set(step["addresses"]) for step in data["steps"]}
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            return {}

    def split(self, effects):
        """The records that may go out without a question become effects of their own (`free`), before the others of their step."""
        count = sum(effect.count() for effect in effects if self._holds_for(effect))
        result = []
        for effect in effects:
            if not self._holds_for(effect) or effect.unclear:
                result.append(effect)
                continue
            known = self.approved.get(effect.identity, set()) if count <= self.rule.limit else set()
            free = tuple(m for m in effect.messages if same(address_of(m.fields)) in known)
            rest = tuple(m for m in effect.messages if same(address_of(m.fields)) not in known)
            if free:
                result.append(replace(effect, messages=free, free=True))
            if rest:
                why = (NOT_FREE, self._why(effect, rest, count))
                result.append(replace(effect, messages=rest, warnings=(why, *effect.warnings)))
        return result

    def _holds_for(self, effect):
        return isinstance(effect, SendEffect) and effect.word in self.rule.names

    def _why(self, effect, messages, count):
        if count > self.rule.limit:
            return (f"This run has {count} records to send, and the task allows at most {self.rule.limit} without a question. "
                    "So nothing was sent without one")
        if effect.identity not in self.approved:
            return ("Nobody has approved this step since the task was written or changed. "
                    "After your yes these addresses get it without a question")
        names = list(dict.fromkeys(canonical(address_of(m.fields), self.fmt) for m in messages))
        more = f" and {len(names) - NAMED} more" if len(names) > NAMED else ""
        return f"Nobody has approved sending this to {', '.join(names[:NAMED])}{more} yet. After your yes it goes there without a question"

    def approve(self, effect):
        """A person said yes to these records."""
        if not self._holds_for(effect):
            return
        self.approved.setdefault(effect.identity, set()).update(same(address_of(m.fields)) for m in effect.messages)
        steps = [{"step": identity._asdict(), "addresses": sorted(addresses)} for identity, addresses in self.approved.items()]
        data = json.dumps({"version": self.version, "steps": steps}, ensure_ascii=False, indent=1).encode("utf-8")
        try:
            self.env.write_bytes(self.path, data)
        except OSError as error:
            raise Fault("K503", f"{self.path} could not be written, so nothing was sent: {error}") from error


def permission_of(env, name, data, task, libs, fmt):
    """The Permission of a task file, or None if the task has no line `Send without asking`."""
    return Permission(env, name, digest(env, data, libs), task.unasked, fmt) if task.unasked else None
