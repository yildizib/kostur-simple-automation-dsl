"""Applies the queued effects, asking first (spec 12.2, 12.3, 13.3)."""
from dataclasses import replace

from .drivers import DriverFault, SendContext, Target, Unclear
from .effects import SaveEffect, SendEffect
from .errors import Fault
from .history import Attempt, address_of
from .outputs import ASK, note, reason, store
from .screen import Screen
from .values import canonical, fold


def yes(answer):
    """Only `y` or `yes` approves (spec 12.2)."""
    return answer is not None and fold(answer.strip()) in ("y", "yes")


class Capture:
    """Takes the bytes a `write` driver produces instead of writing them."""

    def __init__(self):
        self.data = b""

    def write_bytes(self, name, data):
        self.data = data


class Applier:
    """Asks, writes and sends in queue order and reports what happened.

    `ctx` has title, report, today, planned, fmt and history. A subclass says how a `Save` is written and may react
    to approval (`_head`, `_refused`) and to each finished record (`_settled`).
    """

    remarks = ()  # warnings for every screen

    def __init__(self, ctx, env, permission=None):
        self.ctx, self.env, self.permission = ctx, env, permission
        self.done = []
        self.sent = []  # (word, address) of every record that went out without a question
        self.contexts = {}  # (word, place) of a send step -> its context, once prepared

    def unclear_apart(self, effects):
        """The records that may have arrived already become effects of their own, after the others of their step."""
        result = []
        try:
            self.ctx.history.load()
        except Fault:
            return effects  # `_apply` reports it at the step
        for effect in effects:
            groups = {}
            if isinstance(effect, SendEffect):
                for message in effect.messages:
                    attempt = self.ctx.history.unclear(effect.identity, message)
                    groups.setdefault(attempt and attempt.day, []).append(message)
            days = sorted(groups, key=lambda day: (day is not None, day or self.ctx.today))
            result += [replace(effect, messages=tuple(groups[day]), unclear=day) for day in days] or [effect]
        return result

    def apply(self, effects):
        """True if nothing failed. Completed effects are in `done`."""
        try:
            return self._apply(effects)
        finally:
            for context in self.contexts.values():
                if context.session:
                    context.session.close()

    def _apply(self, effects):
        for effect in effects:
            if isinstance(effect, SendEffect) and effect.messages and (effect.word, effect.place) not in self.contexts:
                try:
                    self.ctx.history.load()
                    self.contexts[effect.word, effect.place] = self._prepare(effect)
                except Fault as fault:
                    self.report(effect, fault.code, fault.message)
                    return False
        for effect in effects:
            step = self._save if isinstance(effect, SaveEffect) else self._send
            try:
                step(effect)
            except Fault as fault:
                self.report(effect, fault.code, fault.message)
                return False
        return True

    def report(self, effect, code, message):
        line, where = effect.place
        report = self.ctx.report
        if where:
            file, _, inner = where.partition(", line ")
            with report.enter(file, line):
                report.add(int(inner), code, message)
        else:
            report.add(line, code, message)

    def _head(self, text):
        """The first line of the approval screen."""
        return text

    def _refused(self, effect):
        """After a refusal. True if nothing more has to be asked: the unclear records did arrive."""
        if not (isinstance(effect, SendEffect) and effect.unclear):
            return False
        if not yes(self.env.ask("Did they arrive? Then they count as sent, and nobody is asked about them again. [y/n] ")):
            return False
        for message in effect.messages:
            self._settled(effect, message)
            self.ctx.history.arrived(effect.identity, message)
        self.done.append(f"{effect.word}: {len(effect.messages)} records counted as sent")
        return True

    def _settled(self, effect, message):
        """After a record was sent or skipped (B04), or after a `Save` was written (message None)."""

    def ask_or_list(self, question, screens):
        """The answer; for `list` it shows every record and asks again."""
        while (answer := self.env.ask(f"{question} [y/n/list] ")) is not None and fold(answer.strip()) == "list":
            for screen in screens:
                self.env.show(screen.everything())
        return answer

    def _approved(self, effect, head, question):
        """Shows the approval screen and asks; `list` shows every record and asks again (spec 12.5)."""
        screen = Screen(effect, self.ctx.history, self.ctx.fmt)
        self.env.show(screen.text(self._head(head), self.remarks))
        if yes(self.ask_or_list(f"{head} {question}", [screen])):
            return True
        self.report(effect, "B06", f"Not approved, not done: {effect.title()}.")
        self._refused(effect)
        return False

    def _save(self, effect):
        if self.asks(effect) and not self._approved(effect, f"{effect.title()}.{note(effect, self.env)}", "Do you approve?"):
            return
        self.save(effect)
        self._settled(effect, None)

    def save(self, effect):
        """Writes the file, keeps the old one if `Use` says so, and tells it in `done`."""
        copy = store(self.env, effect, self.bytes_of(effect))
        self.done.append(f"{effect.file} written ({effect.count()} {effect.what})" + (f"; the old file is now {copy}" if copy else ""))

    def _prepare(self, effect):
        context = SendContext(self.env, self.ctx.title, self.ctx.today)
        if effect.driver.prepare is None:
            return context
        try:
            return replace(context, session=effect.driver.prepare(context))
        except Exception as error:
            raise Fault("K503", f"{effect.word} cannot be sent: {reason(error)}") from error

    def _send(self, effect):
        context = self.contexts.get((effect.word, effect.place))
        if context is None or not effect.messages:
            return
        session = f" ({context.session.note})" if context.session else ""
        question = self._unclear_question(effect) if effect.unclear else "Do you approve?"
        if not effect.free:
            if not self._approved(effect, f"{effect.title()}{session}.", question):
                return
            if self.permission:
                self.permission.approve(effect)
        sent, history, attempt = 0, self.ctx.history, Attempt(self.ctx.today, self.ctx.planned)
        try:
            for message in effect.messages:
                before = history.begin(effect.identity, message, attempt)
                try:
                    effect.driver.send(message.fields, context)
                except DriverFault as fault:
                    if not isinstance(fault, Unclear):
                        history.refused(effect.identity, message, before)
                    if fault.code != "B04":
                        raise
                    self.report(effect, "B04", f"Skipped, {fault.message} ({message.origin})")
                    self._settled(effect, message)
                    continue
                sent += 1
                if effect.free:
                    self.sent.append((effect.word, canonical(address_of(message.fields), self.ctx.fmt)))
                self._settled(effect, message)
                history.arrived(effect.identity, message)  # last: an interruption before it leaves the record unclear
        except Exception as error:
            raise Fault("K503", f"{effect.word} stopped: {reason(error)} ({message.origin}). "
                                f"{sent} of {len(effect.messages)} records are done.") from error
        finally:
            if sent:
                whom = f" without a question, to {', '.join(address for _, address in self.sent[-sent:])}" if effect.free else ""
                self.done.append(f"{effect.word}: {sent} records sent{whom}")

    def _unclear_question(self, effect):
        names = [canonical(address_of(m.fields), self.ctx.fmt) for m in effect.messages]
        more = f" and {len(names) - 5} more" if len(names) > 5 else ""
        return (f"Sending to {', '.join(names[:5])}{more} was interrupted on {canonical(effect.unclear, self.ctx.fmt)}, "
                "and nobody knows whether it arrived. Send again?")


class EffectRunner(Applier):
    """Applies the effects of a computed task (`run`)."""

    def __init__(self, program, ctx, env, permission=None):
        super().__init__(ctx, env, permission)
        self.program = program
        self.approvals = {a.name for a in program.task.approvals}

    def apply(self, effects):
        effects = self.unclear_apart(effects)
        return super().apply(self.permission.split(effects) if self.permission else effects)

    def asks(self, effect):
        """Spec 12.2: a `Save` asks if it is named in `Ask me`, or if the file exists and is not `as output`."""
        return "Save" in self.approvals or (effect.old == ASK and self.env.exists(effect.file))

    def bytes_of(self, effect):
        """The file as the driver of its type writes it (spec 12.3)."""
        taken = Capture()
        _, _, writer = self.program.file_types[effect.file.rsplit(".", 1)[1].lower()]
        target = Target(effect.file, taken, lambda value: canonical(value, self.program.fmt), self.program.fmt.decimal)
        rows = [[row.values[c] for c in effect.table.columns] for row in effect.table.rows]
        try:
            writer.write(target, list(effect.table.columns), rows)
        except Exception as error:
            still = f" The old result is still there: {effect.file}." if self.env.exists(effect.file) else ""
            raise Fault("K503", f"{effect.file} could not be written. ({reason(error)}){still}") from error
        return taken.data
