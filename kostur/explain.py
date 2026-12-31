"""Describes a task in Turkish sentences, without reading data (`acikla`)."""
from . import ast
from .check import STEP_OF
from .program import Group, walk


def sentence(step):
    """One sentence for one bound step."""
    if isinstance(step, Group):
        return f"{step.word} adımı ({step.file}):"
    if isinstance(step, ast.Invalid):
        return "(anlaşılamayan adım)"
    return STEP_OF[type(step)].explain(step)


def explain(program):
    task = program.task
    lines = [task.title or "(başlıksız görev)", ""]
    if task.when:
        lines.append(f"Ne zaman: {task.when} (zamanlayıcı henüz yok; elle çalıştırılır)")
    lines.append(f"Kullanabildikleri: {', '.join(u.name for u in task.uses) or 'hiçbir dosya ya da gönderim'}")
    lines += ["", "Adımlar:"]
    lines += [f"  {'    ' * len(frames)}- {sentence(step)}" for step, frames in walk(program.steps)]
    if task.approvals or task.problems:
        lines.append("")
    if task.approvals:
        lines.append(f"Önce size sorulur: {', '.join(a.name for a in task.approvals)}")
    lines += [f"'{p.column}' boş olan satır gönderimde atlanır ve bildirilir." for p in task.problems]
    return "\n".join(lines)
