"""What `try` and `debug` print after each step (spec 14)."""
from . import ast
from .effects import SaveEffect, listing
from .explain import sentence
from .outputs import note
from .table import format_table
from .values import fold, render


class Trace:
    """One line per step with the row count."""

    def __init__(self, show, today):
        self.show, self.today = show, today

    def __call__(self, depth, step, before, after):
        self.show(self.line(depth, step, after))

    def line(self, depth, step, after):
        text = f"{'    ' * depth}line {step.line:>3}  {sentence(step, self.today)}"
        return text if after is None else f"{text}  → {len(after.rows)} rows"


class DebugTrace(Trace):
    """The table after each step, optionally following some rows, then a pause."""

    def __init__(self, show, today, fmt, pause, watched=None):
        super().__init__(show, today)
        self.fmt, self.pause = fmt, pause
        self.watched, self.followed = watched, set()

    def __call__(self, depth, step, before, after):
        super().__call__(depth, step, before, after)
        if after is None:
            return
        if isinstance(step, (ast.Keep, ast.Remove, ast.Pick)):
            self.show(f"     Dropped: {len(before.rows) - len(after.rows)} rows")
        if self.watched is not None:
            self._follow(step, before, after)
        self.show(format_table(after, self.fmt) + "\n")
        self.pause()

    def _follow(self, step, before, after):
        if isinstance(step, (ast.Open, ast.Match)):
            self.followed |= {origin for row in after.rows for origin in row.origin
                              if any(fold(render(value, self.fmt)) == fold(self.watched) for value in row.values.values())}
        for origin in sorted(self.followed):
            old = next((row for row in before.rows if origin in row.origin), None)
            new = next((row for row in after.rows if origin in row.origin), None)
            if new is None and old is None:
                continue
            if new is None:
                state = "not in the opened table" if isinstance(step, ast.Open) else "dropped"
            elif len(new.origin) > 1 and (old is None or old.origin != new.origin):
                state = f"joined a group of {len(new.origin)} rows"
            else:
                state = "still there"
            self.show(f"     Followed {origin[0]} row {origin[1]}: {state}")

    def finish(self):
        if self.watched is not None and not self.followed:
            self.show(f"The followed value was found in no row: {self.watched}")


def describe_effects(effects, env):
    """Lines for the queued effects, as `try` shows them. `env` tells whether an old file is there."""
    lines = []
    for effect in effects:
        old = note(effect, env) if isinstance(effect, SaveEffect) else ""
        lines.append(f"- {effect.title()}{'.' if old else ''}{old}")
        if not isinstance(effect, SaveEffect):
            lines += listing(message.fields for message in effect.messages)
        elif effect.what == "drafts" and effect.table:
            lines += listing({name: value for name, value in row.values.items() if value is not None} for row in effect.table.rows)
    return "\n".join(lines).rstrip() or "(no file will be written, nothing will be sent)"
