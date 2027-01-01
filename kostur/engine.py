"""Computes every step in memory and queues effects (spec 12.1). Touches nothing outside."""
from .check import STEP_OF
from .errors import Fault
from .history import History, planned_day
from .outputs import ASK, KEEP, REPLACE
from .program import Group
from .table import Table


class RunContext:
    """What a step may use while it runs."""

    def __init__(self, program, sources, report, folder, today, show, tell=lambda text: None):
        self.title, self.problems, self.fmt = program.task.title, program.task.problems, program.fmt
        self.sources, self.report, self.today = sources, report, today
        self.show, self.tell = show, tell  # a table; a text
        self.history = History(folder)
        self.planned = planned_day(program.task.when, today)
        self.identity = folder.identity
        self.outputs = {folder.identity(u.name): REPLACE if u.replacing else KEEP for u in program.task.uses if u.role == "output"}
        self.names, self.effects, self.line = {}, [], 0

    def add(self, code, message):
        self.report.add(self.line, code, message)

    def source_table(self, files):
        return self.sources.table(files)

    def old_file(self, file):
        """What `Use` says about an older file of that name (spec 12.3)."""
        return self.outputs.get(self.identity(file), ASK)

    def place(self, line):
        """(line, where) in the form of a Diagnostic."""
        frames = self.report.frames
        return (frames[0][1], f"{frames[-1][0]}, line {line}") if frames else (line, "")


class Stopped(Exception):
    """A task error at run time; it is already in the report."""


def compute(steps, table, ctx, observe=None, depth=0):
    """The last table. `observe(depth, step, before, after)` is called after each step."""
    for step in steps:
        ctx.line = step.line
        before = table
        if isinstance(step, Group):
            if observe:
                observe(depth, step, before, None)
            outer, ctx.names = ctx.names, {}
            with ctx.report.enter(step.file, step.line):
                table = compute(step.steps, table, ctx, observe, depth + 1)
            ctx.names = outer
            table = table.without(step.own(table.columns))
            continue
        try:
            table = STEP_OF[type(step)].run(step, table, ctx)
        except Fault as fault:
            ctx.report.fault(step.line, fault)
            raise Stopped from fault
        if observe:
            observe(depth, step, before, table)
    return table


EMPTY_TABLE = Table((), ())
