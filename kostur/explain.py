"""Describes a task in English sentences, without reading data (`explain`)."""
from . import ast
from .check import STEP_OF
from .program import Group, walk


DAYS = {"day": "day", "weekday": "weekday", "monday": "Monday", "tuesday": "Tuesday", "wednesday": "Wednesday",
        "thursday": "Thursday", "friday": "Friday", "saturday": "Saturday", "sunday": "Sunday"}


def when_text(when):
    which = f"day {when.day} of every month" if when.days == "month" else f"every {DAYS[when.days]}"
    return f"{which} {when.hour:02d}:{when.minute:02d}"


def sentence(step, today):
    """One sentence for one bound step, as it would work today."""
    if isinstance(step, Group):
        return f"The step {step.word} ({step.file}):"
    if isinstance(step, ast.Invalid):
        return "(a step that is not understood)"
    return STEP_OF[type(step)].explain(step, today)


def explain(program, today):
    task = program.task
    lines = [task.title or "(task without a title)", ""]
    if task.when is not None:
        lines.append(f"When: {when_text(task.when)} (to set it up: kostur schedule)")
    lines.append(f"It may use: {', '.join(u.name for u in task.uses) or 'no file and no sending'}")
    lines += ["", "Steps:"]
    lines += [f"  {'    ' * len(frames)}- {sentence(step, today)}" for step, frames in walk(program.steps)]
    if task.approvals or task.problems:
        lines.append("")
    if task.approvals:
        lines.append(f"You are asked first: {', '.join(a.name for a in task.approvals)}")
    lines += [f"A row where '{p.column}' is empty is skipped when sending, and you are told." for p in task.problems]
    return "\n".join(lines)
