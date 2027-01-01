"""Computes every step in memory and queues effects (spec 12.1). Touches nothing outside."""
from dataclasses import dataclass, replace

from . import ast
from .check import STEP_OF
from .errors import Fault
from .history import History, planned_day
from .outputs import ASK, KEEP, REPLACE
from .program import Group
from .table import Table


# What a person has to know before approving. Sent before (B05), opened files (B13) and the like are no reason to hesitate.
WARNINGS = {"B01", "B02", "B04", "B08", "B09", "B10", "B11", "B12", "U03", "U05"}


@dataclass(frozen=True)
class Story:
    """How a table came about: what the approval screen says about it (spec 12.5)."""
    filters: tuple = ()  # sentences
    warnings: tuple = ()  # (code, message)

    def and_warnings(self, more):
        return replace(self, warnings=tuple(dict.fromkeys(self.warnings + tuple(more))))


class RunContext:
    """What a step may use while it runs."""

    def __init__(self, program, sources, report, folder, today, show, tell=lambda text: None):
        self.title, self.fmt = program.task.title, program.fmt
        self.sources, self.report, self.today = sources, report, today
        self.show, self.tell = show, tell  # a table; a text
        self.history = History(folder)
        self.planned = planned_day(program.task.when, today)
        self.identity = folder.identity
        self.outputs = {folder.identity(u.name): REPLACE if u.replacing else KEEP for u in program.task.uses if u.role == "output"}
        self.names, self.effects, self.line = {}, [], 0
        self.story, self.stories = Story(), {}  # of the current table; of the tables with a given name

    def tell_story(self, step, first):
        """After a step: what it means for the current table, and for the effects it queued, from number `first` on."""
        source = getattr(step, "source", None)
        named = self.stories.get(source.name, Story()) if source and source.kind == "name" else Story()
        if isinstance(step, ast.Open):
            self.story = named
        elif isinstance(step, ast.Match):
            self.story = self.story.and_warnings(named.warnings)
        elif isinstance(step, (ast.Keep, ast.Remove, ast.Pick)):
            self.story = replace(self.story, filters=(*self.story.filters, STEP_OF[type(step)].explain(step, self.today)))
        place = self.place(step.line)
        self.story = self.story.and_warnings((d.code, d.message) for d in self.report.found
                                             if d.code in WARNINGS and (d.line, d.where) == place)
        if isinstance(step, ast.Call):
            self.stories[step.name] = self.story
        for index in range(first, len(self.effects)):
            self.effects[index] = replace(self.effects[index], filters=self.story.filters, warnings=self.story.warnings)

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
            outer, ctx.names, stories, ctx.stories = ctx.names, {}, ctx.stories, {}
            with ctx.report.enter(step.file, step.line):
                table = compute(step.steps, table, ctx, observe, depth + 1)
            ctx.names, ctx.stories = outer, stories
            table = table.without(step.own(table.columns))
            continue
        queued = len(ctx.effects)
        try:
            table = STEP_OF[type(step)].run(step, table, ctx)
        except Fault as fault:
            ctx.report.fault(step.line, fault)
            raise Stopped from fault
        ctx.tell_story(step, queued)
        if observe:
            observe(depth, step, before, table)
    return table


EMPTY_TABLE = Table((), ())
