"""Permission rules and the schema walk (spec 10)."""
from . import ast
from .calls import CalculateStep, SendStep
from .errors import Fault
from .history import identity_of
from .program import Calculate, Group, Send, walk
from .schema import Schema
from .verbs import VERB_OF

STEP_OF = {**VERB_OF, Calculate: CalculateStep(), Send: SendStep()}


# Permission rules (spec 10.2)

def check_rules(program, folder, report):
    task, steps = program.task, list(walk(program.steps))
    _Rules(task, steps, folder, report).check(program.steps)


class _Rules:
    def __init__(self, task, steps, folder, report):
        self.task, self.steps, self.report = task, steps, report
        self.identity = folder.identity
        self.allowed = {self.identity(u.name) for u in task.uses if u.kind == "file"}
        self.words = {u.name for u in task.uses if u.kind == "step"}
        self.approved = {a.name for a in task.approvals}

    def add(self, step, frames, code, message):
        """Reports at the step; inside a body the call line comes first."""
        if frames:
            self.report.frames[:] = list(frames)
        self.report.add(step.line, code, message)
        self.report.frames.clear()

    def check(self, top):
        self._starts_with_open(top)
        sends = [(s, f) for s, f in self.steps if isinstance(s, Send)]
        self._sends(sends)
        self._files(sends)
        self._unused(sends)
        if self.task.problems and not sends and not any(isinstance(s, ast.Invalid) for s, _ in self.steps):
            self.report.add(self.task.problems[0].line, "K203", "'Problem' yalnızca bir gönderim adımı varsa kullanılır.")

    def _starts_with_open(self, steps):
        first = steps[0] if steps else None
        while isinstance(first, Group) and first.steps:
            first = first.steps[0]
        if first is not None and not isinstance(first, (ast.Open, ast.Invalid)):
            self.report.add(steps[0].line, "K204", "İlk adım bir tablo açmalı: Open <file>")

    def _sends(self, sends):
        seen = set()
        for step, frames in sends:
            if step.word not in self.words:
                self.add(step, frames, "K310", f"'{step.word}' için izin yok; Use satırına {step.word} ekleyin.")
            if step.word not in self.approved:
                self.add(step, frames, "K311", f"Gönderim onay ister; şunu ekleyin: Ask me before {step.word}")
            if step.once_per is None and self.task.when:
                self.add(step, frames, "U02", f"Zamanlanmış görevde 'once per' yok; her çalışmada aynı kişilere {step.word} gider.")
            identity = identity_of(self.task.title, step)
            if identity in seen:
                self.add(step, frames, "K309", f"Aynı {step.word} adımı iki kez var; geçmişleri karışır.")
            seen.add(identity)

    def _files(self, sends):
        reads = [(s.source.name, s, f) for s, f in self.steps if isinstance(s, (ast.Open, ast.Match)) and s.source.kind == "file"]
        saves = [(s.file, s, f) for s, f in self.steps if isinstance(s, ast.Save)]
        for file, step, frames in reads + saves:
            if self.identity(file) not in self.allowed:
                self.add(step, frames, "K310", f"{file} için izin yok; Use satırına {file} ekleyin.")
        sources = {self.identity(file) for file, _, _ in reads}
        reserved = {self.identity(file): s.word for s, _ in sends for file in s.driver.reserved}
        targets = set()
        for file, step, frames in saves:
            identity = self.identity(file)
            if identity in sources:
                self.add(step, frames, "K312", f"{file} bu görevin okuduğu dosya, üzerine yazılamaz. Başka bir ad verin.")
            if identity in targets:
                self.add(step, frames, "K313", f"{file} dosyasına iki kez kaydediliyor.")
            if identity in reserved:
                self.add(step, frames, "K313", f"{file} dosyasını {reserved[identity]} kullanıyor. Başka bir ad verin.")
            targets.add(identity)

    def _unused(self, sends):
        words = {s.word for s, _ in self.steps if isinstance(s, (Send, Calculate, Group))}
        if any(isinstance(s, ast.Invalid) for s, _ in self.steps):
            return
        files = {self.identity(getattr(s, "file", None) if isinstance(s, ast.Save) else s.source.name) for s, _ in self.steps
                 if isinstance(s, ast.Save) or (isinstance(s, (ast.Open, ast.Match)) and s.source.kind == "file")}
        for use in self.task.uses:
            if (use.name not in words) if use.kind == "step" else (self.identity(use.name) not in files):
                self.report.add(use.line, "U01", f"Use satırındaki {use.name} hiç kullanılmıyor.")
        effects = {s.word for s, _ in sends} | ({"Save"} if any(isinstance(s, ast.Save) for s, _ in self.steps) else set())
        for approval in self.task.approvals:
            if approval.name not in effects:
                self.report.add(approval.line, "U01", f"Ask me satırındaki {approval.name} hiç kullanılmıyor.")


# Schema walk (spec 10.3)

class CheckContext:
    """What a step may use while it is checked."""

    def __init__(self, report, sources, problems=()):
        self.report, self.sources, self.problems = report, sources, problems
        self.names, self.line = {}, 0

    def add(self, code, message):
        self.report.add(self.line, code, message)

    def attempt(self, action, otherwise):
        try:
            return action()
        except Fault as fault:
            self.report.fault(self.line, fault)
            return otherwise

    def source_schema(self, file):
        if self.sources is None:
            return Schema.unknown()
        return self.sources.schema(file, self.add)


def check_schemas(steps, ctx, schema=None):
    schema = schema or Schema.unknown()
    for step in steps:
        ctx.line = step.line
        if isinstance(step, ast.Invalid):
            schema = Schema.unknown()
        elif isinstance(step, Group):
            schema = _check_group(step, schema, ctx)
        else:
            before = schema
            schema = ctx.attempt(lambda: STEP_OF[type(step)].check(step, before, ctx), Schema.unknown())
    return schema


def _check_group(step, schema, ctx):
    def parameters():
        for column in step.columns:
            schema.type(column)
        for column in step.new_columns:
            schema.must_be_new(column)
        return True
    if not ctx.attempt(parameters, False):
        return Schema.unknown()
    outer, ctx.names = ctx.names, {}
    with ctx.report.enter(step.file, step.line):
        result = check_schemas(step.steps, ctx, schema)
    ctx.names = outer
    return result
