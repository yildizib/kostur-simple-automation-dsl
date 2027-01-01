"""Permission rules and the schema walk (spec 10)."""
from . import ast
from .calls import CalculateStep, SendStep
from .errors import Fault
from .evaluate import comparisons
from .history import identity_of
from .program import Calculate, Group, Send, walk
from .schema import Schema
from .values import Period, RelativeDay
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
        self.roles = {}  # identity -> the first `Use` entry that gives the file a role
        for use in task.uses:
            if use.role:
                self.roles.setdefault(self.identity(use.name), use)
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
        self._missed_days()
        self._unused(sends)
        if self.task.problems and not sends and not any(isinstance(s, ast.Invalid) for s, _ in self.steps):
            self.report.add(self.task.problems[0].line, "K203", "'Problem' is used only when there is a sending step.")

    def _starts_with_open(self, steps):
        first = steps[0] if steps else None
        while isinstance(first, Group) and first.steps:
            first = first.steps[0]
        if first is not None and not isinstance(first, (ast.Open, ast.Invalid)):
            self.report.add(steps[0].line, "K204", "The first step must open a table: Open <file>")

    def _sends(self, sends):
        seen = set()
        for step, frames in sends:
            if step.word not in self.words:
                self.add(step, frames, "K310", f"'{step.word}' is not allowed; add {step.word} to the Use line.")
            if step.word not in self.approved:
                self.add(step, frames, "K311", f"Sending needs approval; add: Ask me before {step.word}")
            if step.once_per is None and self.task.when:
                self.add(step, frames, "U02", f"A scheduled task has no 'once per'; every run sends {step.word} to the same people.")
            identity = identity_of(self.task.title, step)
            if identity in seen:
                self.add(step, frames, "K309", f"The same {step.word} step is there twice; their histories would mix.")
            seen.add(identity)

    def _missed_days(self):
        for step, frames in self.steps:
            if self.task.when and isinstance(step, ast.Keep):
                for message in filter(None, (_missed(part, self.task.when.days) for part in comparisons(step.condition))):
                    self.add(step, frames, "U04", message)

    def _files(self, sends):
        reads = [(file, s, f) for s, f in self.steps for file in ast.files_read(s)]
        saves = [(s.file, s, f) for s, f in self.steps if isinstance(s, ast.Save)]
        for file, step, frames in reads + saves:
            if self.identity(file) not in self.allowed:
                self.add(step, frames, "K310", f"{file} is not allowed; add {file} to the Use line.")
        for step, frames in self.steps:
            seen = set()
            for file in ast.files_read(step):
                if self.identity(file) in seen:
                    self.add(step, frames, "K317", f"{file} is written twice in this step, so its rows would count twice. Write it once.")
                seen.add(self.identity(file))
        self._roles(reads, saves)
        sources = {self.identity(file) for file, _, _ in reads}
        reserved = {self.identity(file): s.word for s, _ in sends for file in s.driver.reserved}
        targets = set()
        for file, step, frames in saves:
            identity = self.identity(file)
            if identity in sources:
                self.add(step, frames, "K312", f"{file} is a file this task reads and cannot be written over. Give it another name.")
            if identity in targets:
                self.add(step, frames, "K313", f"{file} is saved twice.")
            if identity in reserved:
                self.add(step, frames, "K313", f"{file} is already used by {reserved[identity]}. Give it another name.")
            targets.add(identity)

    def _roles(self, reads, saves):
        for use in self.task.uses:
            first = self.roles.get(self.identity(use.name)) if use.role else None
            if first and (first.role, first.replacing) != (use.role, use.replacing):
                self.report.add(use.line, "K316", f"{use.name} has two different roles on the Use line. Write it once, with one role.")
        for role, steps, what in (("output", reads, "opened"), ("input", saves, "written")):
            for file, step, frames in steps:
                use = self.roles.get(self.identity(file))
                if use and use.role == role:
                    self.add(step, frames, "K316", f"{file} is {what} here, but the Use line {use.line} says 'as {role}'. "
                             "Change the role there, or take another file here.")

    def _unused(self, sends):
        words = {s.word for s, _ in self.steps if isinstance(s, (Send, Calculate, Group))}
        if any(isinstance(s, ast.Invalid) for s, _ in self.steps):
            return
        files = {self.identity(file) for s, _ in self.steps
                 for file in ([s.file] if isinstance(s, ast.Save) else ast.files_read(s))}
        for use in self.task.uses:
            if (use.name not in words) if use.kind == "step" else (self.identity(use.name) not in files):
                self.report.add(use.line, "U01", f"{use.name} on the Use line is never used.")
        effects = {s.word for s, _ in sends} | ({"Save"} if any(isinstance(s, ast.Save) for s, _ in self.steps) else set())
        for approval in self.task.approvals:
            if approval.name not in effects:
                self.report.add(approval.line, "U01", f"{approval.name} on the Ask me line is never used.")


def _missed(part, days):
    """Why a comparison in a `Keep` looks at other days than those between two runs, or None (U04)."""
    value = part.values[0].value if part.values and isinstance(part.values[0], ast.Literal) else None
    if days == "month" and isinstance(value, Period) and (value.which, value.unit) == ("last", "days") and 28 <= value.count <= 31:
        return (f"Months are not equally long, so 'in last {value.count} days' every month leaves out a day or takes one twice. "
                f"For the whole month before, write: {part.column.written} in last month")
    if days == "weekday" and part.operator == "is" and value == RelativeDay(0):
        return ("The task does not run on Saturday and Sunday, so the rows of those days are never kept. "
                f"Write 'every day' in the When line, or to look back on Monday: {part.column.written} in last 3 days")
    return None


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

    def source_schema(self, files):
        if self.sources is None:
            return Schema.unknown()
        return self.sources.schema(files, self.add)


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
