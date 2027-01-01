"""Preparing a task while nobody is there and approving it later (spec 12.4)."""
from dataclasses import dataclass, replace
from datetime import date

from . import pending
from .compiler import compile_task, compute_task
from .effects import SaveEffect, SendEffect, StoredSave
from .errors import Fault, Report
from .history import History, planned_day, sent_notice
from .parser import parse_task
from .permission import permission_of
from .runner import Applier, EffectRunner, yes
from .screen import Screen
from .values import TR, Format, canonical


class NotReady(Exception):
    """There is nothing that `approve` could apply; the message says why."""


def prepare(name, task, host):
    """Computes the task, writes what needs no approval and stores the rest beside what still waits from before (spec 12.4)."""
    env = host.env
    env.lock()
    before, damaged = _before(name, host)
    report, title, libs, fmt, effects, written, extra, planned = Report(), name, (), TR, (), (), [], env.today()
    try:
        compiled = compile_task(task, host)
        report, libs, fmt, title = compiled.report, compiled.libs, compiled.program.fmt, compiled.program.task.title or name
        planned = planned_day(compiled.program.task.when, env.today())
        if compiled.ok and (ctx := compute_task(compiled, host)):
            effects, written = _hold(EffectRunner(compiled.program, ctx, env), ctx.effects)
    except Fault as fault:
        extra.append(str(fault))
    except Exception as error:  # nobody is watching: the failure is stored, not lost
        extra.append(f"Unexpected error: {type(error).__name__}: {error}")
    failure = [str(d) for d in report.errors] + extra
    notices = damaged + [str(d) for d in report.sorted() if not d.is_error]
    waiting = pending.Waiting(env.today(), planned, title, pending.digest(env, task, libs), libs, fmt, tuple(notices), tuple(failure),
                              () if failure else tuple(effects))
    # after a failure `effects` and `written` are empty, so nothing that waits is replaced
    shelf = Shelf(env, name, [*(pending.without_replaced(old, waiting, written, env.identity) for old in before), waiting])
    shelf.write()
    if waiting.effects and compiled.program.task.unasked:
        permission = permission_of(env, name, task, compiled.program.task, libs, fmt)
        FreeRunner(shelf, len(shelf.preparations) - 1, Run.of(waiting, Report(), env), env, [], permission).start()
    return shelf.preparations[-1]


def _before(name, host):
    """(the preparations so far, notices): an unreadable file is kept under another name, not written over."""
    try:
        return pending.read(host.env, name, host.drivers), []
    except Fault as fault:
        return (), [f"{fault.message} It is now {pending.set_aside(host.env, name)}; what waited in it is not asked about any more."]


def _hold(runner, effects):
    """(what waits, the files that were written)"""
    held, written = [], []
    for effect in effects:
        if isinstance(effect, SaveEffect):
            if not runner.asks(effect):
                runner.save(effect)
                written.append(effect.file)
                runner.env.show(runner.done[-1])
                continue
            effect = StoredSave(effect.file, None, effect.place, effect.old, effect.records(runner.ctx.fmt), runner.bytes_of(effect),
                                what=effect.what, filters=effect.filters, warnings=effect.warnings)
        elif not effect.messages:
            continue
        held.append(effect)
    return held, written


@dataclass
class Run:
    """What the runner needs of a computed task."""
    title: str
    report: Report
    today: date
    planned: date
    fmt: Format
    history: History

    @classmethod
    def of(cls, waiting, report, env, history=None):
        return cls(waiting.title, report, env.today(), waiting.planned, waiting.fmt, history or History(env))


class Shelf:
    """The waiting file of one task, kept true after every record."""

    def __init__(self, env, name, preparations):
        self.env, self.name, self.preparations = env, name, list(preparations)

    def put(self, index, effects, **more):
        self.preparations[index] = replace(self.preparations[index], effects=tuple(effects), **more)
        self.write()

    def write(self):
        pending.write(self.env, self.name, self.preparations)


def approve(name, task, host):
    """(runner, True if nothing failed) after applying the waiting effects, those of the last preparation first.

    Raises K510, K511, K512 or NotReady, then nothing is touched."""
    env = host.env
    env.lock()
    shelf = Shelf(env, name, pending.read(env, name, host.drivers))
    if not shelf.preparations:
        raise NotReady("Nothing is prepared for this task. Prepare it first: kostur prepare")
    last = shelf.preparations[-1]
    if last.digest != pending.digest(env, task, last.libs):
        raise Fault("K510", "The task or its libraries changed after the preparation; what you would approve no longer matches the task. "
                            "Prepare it again: kostur prepare")
    waiting = [index for index in reversed(range(len(shelf.preparations))) if shelf.preparations[index].effects]
    if last.failure:
        failed = "The last preparation failed, {}:\n" + "\n".join(f"  {text}" for text in last.failure + last.notices)
        if not waiting:
            raise NotReady(failed.format("there is nothing to approve") + "\nFix the task and prepare it again: kostur prepare")
        env.show(failed.format("but something waits from before") + "\n")
    elif not waiting:
        env.show("Nothing is waiting for approval.")
    if not last.failure and not last.effects:
        waiting.insert(0, len(shelf.preparations) - 1)  # its notices are shown
    report, history, done = Report(), History(env), []
    permission = permission_of(env, name, task, parse_task(task)[0], last.libs, last.fmt)
    runner, good = None, True
    for index in waiting:
        one = shelf.preparations[index]
        runner = HeldRunner(shelf, index, Run.of(one, report, env, history), env, done, permission)
        good = runner.start() if one.digest == pending.digest(env, task, one.libs) else runner.outdated()
        if not good:
            break
    return runner, good


class HeldRunner(Applier):
    """Applies the stored effects of one preparation and keeps the waiting file true after every record."""

    def __init__(self, shelf, index, ctx, env, done, permission):
        super().__init__(ctx, env, permission)
        self.shelf, self.index, self.waiting, self.done = shelf, index, shelf.preparations[index], done
        self.effects = list(self.waiting.effects)
        self.unanswered = False  # a question got no answer: there is no terminal
        self.left = {}  # id of an effect -> what still waits of it
        self.day = canonical(self.waiting.day, self.waiting.fmt)
        if index < len(shelf.preparations) - 1:
            self.remarks = (f"This is from an older preparation, of {self.day}. The situation may have changed since then; "
                            "look whether it is still right.",)

    def start(self):
        """Drops what the history already has (B05), shows the notices and applies the rest. True if nothing failed."""
        self.effects = self.unclear_apart([self._without_sent(e) if isinstance(e, SendEffect) else e for e in self.effects])
        self.left = {id(e): [e] if isinstance(e, StoredSave) else list(e.messages) for e in self.effects}
        notices = [*self.waiting.notices, *filter(None, [self.waiting.unasked.stopped])]
        if notices:
            self.env.show(f"Notices from the preparation of {self.day}:\n" + "\n".join(notices))
        good = self.apply(self.effects)
        if self.effects != list(self.waiting.effects) and not self.unanswered:
            self._rewrite()  # records sent by another run do not wait any more
        return good

    def outdated(self):
        """The task changed since: nothing can be approved, and nothing is deleted without a yes. True: nothing failed."""
        count = sum(effect.count() for effect in self.effects)
        self.env.show(f"{count} records from {self.day} wait in their old form. "
                      "The task changed since then, so they can no longer be approved:\n"
                      + "\n".join(pending.waits(self.waiting)) + "\n")
        answer = self.ask_or_list("Delete them?", [Screen(effect, self.ctx.history, self.ctx.fmt) for effect in self.effects])
        if yes(answer):
            self.shelf.put(self.index, ())
            self.done.append(f"deleted: {count} records from {self.day}")
        return True

    def _without_sent(self, effect):
        sent = [m.key for m in effect.messages
                if m.key is not None and self.ctx.history.already_sent(effect.identity, m.key, self.ctx.planned, effect.every_days)]
        if not sent:
            return effect
        self.report(effect, "B05", sent_notice(sent))
        return replace(effect, messages=tuple(m for m in effect.messages if m.key not in sent))

    def asks(self, effect):
        return True

    def bytes_of(self, effect):
        return effect.data

    def _head(self, text):
        return f"{text}\nPrepared on {self.day}."

    def _refused(self, effect):
        if super()._refused(effect):
            return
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

    def _kept(self):
        return [replace(e, messages=tuple(self.left[id(e)]), unclear=None) if isinstance(e, SendEffect) else e
                for e in self.effects if self.left[id(e)]]

    def _rewrite(self):
        self.shelf.put(self.index, self._kept())


class FreeRunner(HeldRunner):
    """Sends right after a preparation what needs no question (spec 12.6). Everything waits already, so an interruption loses nothing."""

    def start(self):
        """True if nothing failed. What was sent, and why it stopped, is stored with what still waits."""
        self.effects = self.permission.split(self.unclear_apart(self.effects))
        self.left = {id(e): [e] if isinstance(e, StoredSave) else list(e.messages) for e in self.effects}
        good = self.apply([e for e in self.effects if isinstance(e, SendEffect) and e.free])
        found = self.ctx.report.sorted()
        self._rewrite(" ".join(str(d) for d in found if d.is_error), [str(d) for d in found if not d.is_error])
        return good

    def _rewrite(self, stopped="", notices=()):
        """The parts of one step wait as one effect, so that they are asked about together."""
        parts = {}
        for effect in self._kept():
            key = effect.identity if isinstance(effect, SendEffect) else effect.file
            first = parts.get(key)
            parts[key] = replace(effect, free=False) if isinstance(effect, SendEffect) else effect
            if first:
                parts[key] = replace(first, messages=first.messages + effect.messages,
                                     warnings=tuple(dict.fromkeys(effect.warnings + first.warnings)))
        self.shelf.put(self.index, parts.values(), unasked=pending.Unasked(tuple(self.sent), stopped),
                       notices=(*self.waiting.notices, *notices))
