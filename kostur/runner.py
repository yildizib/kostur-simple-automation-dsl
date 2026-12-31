"""Applies the queued effects, asking first (spec 12.2, 12.3, 13.3)."""
from dataclasses import replace

from .drivers import DriverFault, SendContext, Target
from .effects import SaveEffect, SendEffect
from .errors import Fault
from .values import canonical, fold


class EffectRunner:
    def __init__(self, program, ctx, env):
        self.program, self.ctx, self.env = program, ctx, env
        self.approvals = {a.name for a in program.task.approvals}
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
                    self._report(effect, fault.code, fault.message)
                    return False
        for effect in effects:
            step = self._save if isinstance(effect, SaveEffect) else self._send
            try:
                step(effect)
            except Fault as fault:
                self._report(effect, fault.code, fault.message)
                return False
        return True

    def _report(self, effect, code, message):
        line, where = effect.place
        report = self.ctx.report
        if where:
            file, _, inner = where.partition(", satır ")
            with report.enter(file, line):
                report.add(int(inner), code, message)
        else:
            report.add(line, code, message)

    def _approved(self, effect, question):
        answer = self.env.ask(question)
        if answer is not None and fold(answer.strip()) in ("e", "evet"):
            return True
        self._report(effect, "B06", f"Onaylanmadı, yapılmadı: {effect.title()}.")
        return False

    def _save(self, effect):
        exists = self.env.exists(effect.file)
        if exists or "Save" in self.approvals:
            note = " Dosya var, üzerine yazılacak." if exists else ""
            if not self._approved(effect, f"{effect.title()}.{note} Onaylıyor musunuz? [e/h] "):
                return
        _, _, writer = self.program.file_types[effect.file.rsplit(".", 1)[1].lower()]
        target = Target(effect.file, self.env, lambda value: canonical(value, self.program.fmt), self.program.fmt.decimal)
        rows = [[row.values[c] for c in effect.table.columns] for row in effect.table.rows]
        try:
            writer.write(target, list(effect.table.columns), rows)
        except Exception as error:
            raise Fault("K503", f"{effect.file} yazılamadı; dosya açıksa kapatıp yeniden deneyin. ({_reason(error)})") from error
        self.done.append(f"{effect.file} yazıldı ({len(rows)} satır)")

    def _prepare(self, effect):
        context = SendContext(self.env, self.program.task.title, self.ctx.today)
        if effect.driver.prepare is None:
            return context
        try:
            return replace(context, session=effect.driver.prepare(context))
        except Exception as error:
            raise Fault("K503", f"{effect.word} gönderilemez: {_reason(error)}") from error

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
                    self._report(effect, "B04", f"Atlandı, {fault.message} ({message.origin})")
                    continue
                sent += 1
                if message.key is not None:
                    self.ctx.history.record(effect.identity, message.key, self.ctx.today)
        except Exception as error:
            raise Fault("K503", f"{effect.word} durdu: {_reason(error)} ({message.origin}). "
                                f"{len(effect.messages)} kayıttan {sent} tanesi tamamlandı.") from error
        finally:
            if sent:
                self.done.append(f"{effect.word}: {sent} {done}")


def _reason(error):
    return error.message if isinstance(error, Fault) else str(error) or type(error).__name__
