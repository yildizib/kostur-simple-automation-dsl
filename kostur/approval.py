"""Preparing a task while nobody is there and approving it later (spec 12.4)."""
from dataclasses import dataclass, replace
from datetime import date

from . import pending
from .compiler import compile_task, compute_task
from .effects import SaveEffect, SendEffect, StoredSave
from .errors import Fault, Report
from .history import History, sent_notice
from .runner import Applier, EffectRunner, yes
from .trace import describe_effects
from .values import TR, canonical


class NotReady(Exception):
    """There is nothing that `approve` could apply; the message says why."""


class Capture:
    """Takes the bytes a `write` driver produces instead of writing them."""

    def __init__(self):
        self.data = b""

    def write_bytes(self, name, data):
        self.data = data


def prepare(name, task, host):
    """Computes the task, writes what needs no approval and stores the rest. The waiting file of `name` is replaced."""
    env = host.env
    env.lock()
    report, title, libs, fmt, effects, extra = Report(), name, (), TR, (), []
    try:
        compiled = compile_task(task, host)
        report, libs, fmt, title = compiled.report, compiled.libs, compiled.program.fmt, compiled.program.task.title or name
        if compiled.ok and (ctx := compute_task(compiled, host)):
            effects = _hold(EffectRunner(compiled.program, ctx, env), ctx.effects)
    except Fault as fault:
        extra.append(str(fault))
    except Exception as error:  # nobody is watching: the failure is stored, not lost
        extra.append(f"Unexpected error: {type(error).__name__}: {error}")
    failure = [str(d) for d in report.errors] + extra
    notices = [str(d) for d in report.sorted() if not d.is_error]
    waiting = pending.Waiting(env.today(), title, pending.digest(env, task, libs), libs, fmt, tuple(notices), tuple(failure),
                              () if failure else tuple(effects))
    pending.write(env, name, waiting)
    return waiting


def _hold(runner, effects):
    held = []
    for effect in effects:
        if isinstance(effect, SaveEffect):
            if not runner.asks(effect):
                runner.write(effect, runner.env)
                runner.env.show(f"{effect.file} written ({effect.count()} rows)")
                continue
            capture = Capture()
            runner.write(effect, capture)
            effect = StoredSave(effect.file, None, effect.place, effect.count(), capture.data)
        elif not effect.messages:
            continue
        held.append(effect)
    return held


@dataclass
class Run:
    """What the runner needs of a computed task."""
    title: str
    report: Report
    today: date
    history: History


def approve(name, task, host):
    """(runner, True if nothing failed) after applying the waiting effects. Raises K510, K511, K512 or NotReady, then nothing is touched."""
    env = host.env
    env.lock()
    waiting = pending.read(env, name, host.drivers)
    if waiting is None:
        raise NotReady("Nothing is prepared for this task. Prepare it first: kostur prepare")
    if waiting.digest != pending.digest(env, task, waiting.libs):
        raise Fault("K510", "The task or its libraries changed after the preparation; what you would approve no longer matches the task. "
                            "Prepare it again: kostur prepare")
    if waiting.failure:
        raise NotReady("The last preparation failed, there is nothing to approve:\n" + "\n".join(f"  {text}" for text in waiting.failure)
                       + "\nFix the task and prepare it again: kostur prepare")
    ctx = Run(waiting.title, Report(), env.today(), History(env))
    runner = HeldRunner(name, waiting, ctx, env)
    return runner, runner.start()


class HeldRunner(Applier):
    """Applies the stored effects and keeps the waiting file true after every record."""

    def __init__(self, name, waiting, ctx, env):
        super().__init__(ctx, env)
        self.name, self.waiting = name, waiting
        self.effects = list(waiting.effects)
        self.unanswered = False  # a question got no answer: there is no terminal
        self.left = {id(e): [e] if isinstance(e, StoredSave) else list(e.messages) for e in self.effects}

    def start(self):
        """Drops what the history already has (B05), shows the notices and applies the rest. True if nothing failed."""
        if not self.effects:
            self.env.show("Nothing is waiting for approval.")
        for index, effect in enumerate(self.effects):
            if isinstance(effect, SendEffect):
                self.effects[index] = self._without_sent(effect)
        if self.waiting.notices:
            self.env.show("Notices from the preparation:\n" + "\n".join(self.waiting.notices))
        good = self.apply(self.effects)
        if self.effects != list(self.waiting.effects) and not self.unanswered:
            self._rewrite()  # records sent by another run do not wait any more
        return good

    def _without_sent(self, effect):
        sent = [m.key for m in effect.messages
                if m.key is not None and self.ctx.history.already_sent(effect.identity, m.key, self.ctx.today, effect.every_days)]
        if not sent:
            return effect
        self.report(effect, "B05", sent_notice(sent))
        kept = replace(effect, messages=tuple(m for m in effect.messages if m.key not in sent))
        self.left[id(kept)] = list(kept.messages)
        return kept

    def asks(self, effect):
        return True

    def _write(self, effect):
        self.env.write_bytes(effect.file, effect.data)

    def _show(self, effect):
        day = canonical(self.waiting.day, self.waiting.fmt)
        self.env.show(f"Prepared on {day}:\n{describe_effects([effect])}\n")

    def _refused(self, effect):
        answer = self.env.ask(f"{effect.title()}. Delete this? [y/n] ")
        self.unanswered = self.unanswered or answer is None
        if yes(answer):
            self.left[id(effect)].clear()
            self.done.append(f"deleted: {effect.title()}")
            self._rewrite()

    def _settled(self, effect, message):
        left = self.left[id(effect)]
        left.clear() if message is None else left.remove(message)
        self._rewrite()

    def _rewrite(self):
        kept = [replace(e, messages=tuple(self.left[id(e)])) if isinstance(e, SendEffect) else e
                for e in self.effects if self.left[id(e)]]
        pending.write(self.env, self.name, replace(self.waiting, effects=tuple(kept)))
