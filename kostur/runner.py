"""Applies the queued effects, asking first (spec 12.2, 12.3, 13.3)."""
from dataclasses import replace

from .drivers import DriverFault, SendContext, Target
from .effects import SaveEffect, SendEffect
from .errors import Fault
from .values import canonical, fold


def yes(answer):
    """Only `e` or `evet` approves (spec 12.2)."""
    return answer is not None and fold(answer.strip()) in ("e", "evet")


class Applier:
    """Asks, writes and sends in queue order and reports what happened.

    `ctx` has title, report, today and history. A subclass says how a `Save` is written and may react
    to approval (`_show`, `_refused`) and to each finished record (`_settled`).
    """

    def __init__(self, ctx, env):
        self.ctx, self.env = ctx, env
        self.done = []
        self.contexts = {}  # id of a send effect -> its context, once prepared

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
            if isinstance(effect, SendEffect) and effect.messages:
                try:
                    self.contexts[id(effect)] = self._prepare(effect)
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
            file, _, inner = where.partition(", satır ")
            with report.enter(file, line):
                report.add(int(inner), code, message)
        else:
            report.add(line, code, message)

    def _show(self, effect):
        """Before the question."""

    def _refused(self, effect):
        """After a refusal."""

    def _settled(self, effect, message):
        """After a record was sent or skipped (B04), or after a `Save` was written (message None)."""

    def _approved(self, effect, question):
        self._show(effect)
        answer = self.env.ask(question)
        if yes(answer):
            return True
        self.report(effect, "B06", f"Onaylanmadı, yapılmadı: {effect.title()}.")
        self._refused(effect)
        return False

    def _save(self, effect):
        exists = self.env.exists(effect.file)
        if self.asks(effect):
            note = " Dosya var, üzerine yazılacak." if exists else ""
            if not self._approved(effect, f"{effect.title()}.{note} Onaylıyor musunuz? [e/h] "):
                return
        self._write(effect)
        self.done.append(f"{effect.file} yazıldı ({effect.count()} satır)")
        self._settled(effect, None)

    def _prepare(self, effect):
        context = SendContext(self.env, self.ctx.title, self.ctx.today)
        if effect.driver.prepare is None:
            return context
        try:
            return replace(context, session=effect.driver.prepare(context))
        except Exception as error:
            raise Fault("K503", f"{effect.word} gönderilemez: {reason(error)}") from error

    def _send(self, effect):
        context = self.contexts.get(id(effect))
        if context is None:
            return
        note = f" ({context.session.note})" if context.session else ""
        if not self._approved(effect, f"{effect.title()}{note}. Onaylıyor musunuz? [e/h] "):
            return
        done = "taslak yazıldı" if effect.driver.drafts else "kayıt gönderildi"
        sent = 0
        try:
            for message in effect.messages:
                try:
                    effect.driver.send(message.fields, context)
                except DriverFault as fault:
                    if fault.code != "B04":
                        raise
                    self.report(effect, "B04", f"Atlandı, {fault.message} ({message.origin})")
                    self._settled(effect, message)
                    continue
                sent += 1
                if message.key is not None:
                    self.ctx.history.record(effect.identity, message.key, self.ctx.today)
                self._settled(effect, message)
        except Exception as error:
            raise Fault("K503", f"{effect.word} durdu: {reason(error)} ({message.origin}). "
                                f"{len(effect.messages)} kayıttan {sent} tanesi tamamlandı.") from error
        finally:
            if sent:
                self.done.append(f"{effect.word}: {sent} {done}")


class EffectRunner(Applier):
    """Applies the effects of a computed task (`calistir`)."""

    def __init__(self, program, ctx, env):
        super().__init__(ctx, env)
        self.program = program
        self.approvals = {a.name for a in program.task.approvals}

    def asks(self, effect):
        """Spec 12.2: a `Save` asks if it is named in `Ask me` or the file exists."""
        return self.env.exists(effect.file) or "Save" in self.approvals

    def write(self, effect, folder):
        """Writes the table through the driver of the file type; `folder` takes the bytes (spec 12.3)."""
        _, _, writer = self.program.file_types[effect.file.rsplit(".", 1)[1].lower()]
        target = Target(effect.file, folder, lambda value: canonical(value, self.program.fmt), self.program.fmt.decimal)
        rows = [[row.values[c] for c in effect.table.columns] for row in effect.table.rows]
        try:
            writer.write(target, list(effect.table.columns), rows)
        except Exception as error:
            raise Fault("K503", f"{effect.file} yazılamadı; dosya açıksa kapatıp yeniden deneyin. ({reason(error)})") from error

    def _write(self, effect):
        self.write(effect, self.env)


def reason(error):
    return error.message if isinstance(error, Fault) else str(error) or type(error).__name__
