"""Describes a task in English sentences, without reading data (`explain`)."""
from . import ast
from .check import STEP_OF
from .program import Group, file_written, walk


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


def _uses(program):
    """What the `Use` line permits, and what the steps do with each file."""
    steps = [step for step, _ in walk(program.steps)]
    read = {file for s in steps for file in ast.files_read(s)}
    written = {file_written(s) for s in steps} - {None}
    kinds = {"It may read": [], "It may write": [], "An old file moves to the folder 'old'": [],
             "An old file is replaced, no copy is kept": [], "It may send with": [], "Not used by any step": []}
    for use in program.task.uses:
        if use.kind == "step":
            kinds["It may send with"].append(use.name)
            continue
        if use.every:
            used = use.role or any(file.rpartition("/")[0] == use.every.folder for file in read)
            kinds["It may read" if used else "Not used by any step"].append(use.name)
            continue
        places = [kind for kind, files, role in (("It may read", read, "input"), ("It may write", written, "output"))
                  if use.name in files or use.role == role]
        for place in places or ["Not used by any step"]:
            kinds[place].append(use.name)
        if use.role == "output":
            kinds["An old file is replaced, no copy is kept" if use.replacing else "An old file moves to the folder 'old'"].append(use.name)
    return [f"{kind}: {', '.join(names)}" for kind, names in kinds.items() if names] or ["It may use no file and no sending."]


def explain(program, today):
    task = program.task
    lines = [task.title or "(task without a title)", ""]
    if task.when is not None:
        lines.append(f"When: {when_text(task.when)} (to set it up: kostur schedule)")
    lines += _uses(program)
    lines += ["", "Steps:"]
    lines += [f"  {'    ' * len(frames)}- {sentence(step, today)}" for step, frames in walk(program.steps)]
    if task.approvals:
        lines.append("")
        lines.append(f"You are asked first: {', '.join(a.name for a in task.approvals)}")
    if task.unasked:
        lines.append("")
        lines.append(f"Sent without a question: {', '.join(task.unasked.names)}, at most {task.unasked.limit} in one run. "
                     "You are asked the first time, after every change of the task, and about every new address.")
    return "\n".join(lines)
