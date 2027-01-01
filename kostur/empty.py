"""Notices about the rows that an empty cell decided about (spec 8.5, 9.3)."""
from collections import namedtuple

from .ast import BinOp, Comparison, DatePart, Field, Joined, Literal, Template
from .evaluate import evaluate, holds

_SHOWN = 5
_Decided = namedtuple("_Decided", "rows columns parts")  # parts: {comparison: its empty columns}

_KEEP = {True: ("{} stayed although", "To leave such rows out, write: Keep"),
         False: ("{} left out because", "To keep such rows, write: Keep")}
_REMOVE = {True: ("{} removed because", "To keep such rows, write: Remove"),
           False: ("{} not removed because", "To remove such rows too, write: Remove")}


def notice_filtered(step, rows, ctx, keeps):
    """B08 for the rows of a `Keep` or `Remove` whose condition could have gone the other way with a filled cell."""
    for truth, found in _decided(step.condition, rows, ctx).items():
        said, advice = (_KEEP if keeps else _REMOVE)[truth]
        count = count_rows(found.rows) if truth and keeps else count_rows(found.rows, was=True)
        message = f"{said.format(count)} {are_empty(found.columns)}: {places(found.rows)}."
        if not ctx.report.frames:  # the words of a library are not the words of the task
            message += f" {advice} {written(_flipped(step.condition, truth, found.parts))}"
        ctx.add("B08", message)


def notice_chosen(step, rows, ctx):
    """B08 for the rows of a `Choose` that passed a condition only because a cell is empty."""
    named, columns = [], {}
    for row in rows:
        passed = {}
        for _, condition in step.cases:
            passed.update(dict.fromkeys(c for columns_of in _open_parts(condition, row, ctx).values() for c in columns_of))
            if holds(condition, row, ctx):
                for column in _said_empty(condition):
                    passed.pop(column, None)
                break
        if passed:
            named.append(row)
            columns.update(passed)
    if named:
        message = f"'{step.name}' was chosen for {count_rows(named)} although {are_empty(columns)}: {places(named)}."
        if not ctx.report.frames:
            tests = " or ".join(f"{c.written} is empty" for c in columns)
            result = "<number>" if isinstance(step.default, Literal) else '"..."'
            message += f" To say what such rows get, write this line first: {result} when {tests}"
        ctx.add("B08", message)


def notice_not_calculated(name, value_of, rows, ctx):
    """B09 for the rows where a calculation, `month of`, `year of` or a text with `{ }` stays empty. `value_of(row)` is its expression."""
    named, columns = [], {}
    for row in rows:
        expr = value_of(row)
        if isinstance(expr, (BinOp, DatePart, Template)) and (missing := [c for c in _columns(expr) if row.values[c] is None]) \
                and evaluate(expr, row, ctx) is None:
            named.append(row)
            columns.update(dict.fromkeys(missing))
    if named:
        ctx.add("B09", f"'{name}' is empty in {count_rows(named)} because {are_empty(columns)}: {places(named)}.")


def notice_left_out(what, result, rows, ctx):
    """B11 for the cells that a total, an average, a highest value ... had to leave out. `result` has the `column` and the new `name`."""
    rows = [row for row in rows if row.values[result.column] is None]
    if rows:
        message = (f"{count_rows(rows, was=True)} left out of the {what} '{result.name}' "
                   f"because {are_empty([result.column])}: {places(rows)}.")
        if not ctx.report.frames and what not in ("latest", "earliest"):
            message += f" If an empty cell means 0, write this line first: Fill {result.column.written} with 0"
        ctx.add("B11", message)


def places(rows):
    """Where the rows came from: the first ones, and how many more there are."""
    shown, more = rows[:_SHOWN], len(rows) - _SHOWN
    if all(len(row.origin) == 1 for row in shown):
        files = {}
        for row in shown:
            (file, number), = row.origin
            files.setdefault(file, []).append(str(number))
        text = "; ".join(f"{file} row{'s' if len(numbers) > 1 else ''} {', '.join(numbers)}" for file, numbers in files.items())
    else:
        text = "; ".join(row.place() for row in shown)
    return text + (f" and {more} more" if more > 0 else "")


def count_rows(rows, was=False):
    if len(rows) == 1:
        return "1 row" + (" was" if was else "")
    return f"{len(rows)} rows" + (" were" if was else "")


def are_empty(columns):
    return " or ".join(f"'{c}'" for c in columns) + " is empty"


def _columns(expr):
    if isinstance(expr, (DatePart, Field)):
        return [expr.column]
    inside = (expr.left, expr.right) if isinstance(expr, BinOp) else expr.parts if isinstance(expr, Template) else ()
    return [c for part in inside for c in _columns(part)]


# Conditions

def _empty_columns(part, row):
    """The empty columns that a comparison looks at; `is empty` itself is never in doubt."""
    if part.operator in ("is empty", "is not empty"):
        return []
    columns = [part.column, *(v.column for v in part.values if isinstance(v, Field))]
    return [c for c in dict.fromkeys(columns) if row.values[c] is None]


def _truth(condition, row, run, doubtful):
    """The condition if every comparison on an empty cell were `doubtful`."""
    if isinstance(condition, Comparison):
        return doubtful if _empty_columns(condition, row) else holds(condition, row, run)
    return (any if condition.word == "or" else all)(_truth(part, row, run, doubtful) for part in condition.parts)


def _doubtful_parts(condition, row):
    """{comparison: its empty columns} of every comparison on an empty cell."""
    if isinstance(condition, Comparison):
        empty = _empty_columns(condition, row)
        return {condition: empty} if empty else {}
    return {k: v for part in condition.parts for k, v in _doubtful_parts(part, row).items()}


def _open_parts(condition, row, run):
    """The comparisons that had to be true or false for an empty cell, if the whole condition hangs on them; otherwise {}."""
    parts = _doubtful_parts(condition, row)
    if not parts or _truth(condition, row, run, True) == _truth(condition, row, run, False):
        return {}
    truth = holds(condition, row, run)
    return {part: columns for part, columns in parts.items() if holds(part, row, run) == truth}


def _said_empty(condition):
    """The columns for which the condition itself says `is empty`."""
    if isinstance(condition, Comparison):
        return [condition.column] if condition.operator == "is empty" else []
    return [c for part in condition.parts for c in _said_empty(part)]


def _decided(condition, rows, run):
    """{truth of the condition: what an empty cell decided}."""
    found = {}
    for row in rows:
        if parts := _open_parts(condition, row, run):
            decided = found.setdefault(holds(condition, row, run), _Decided([], {}, {}))
            decided.rows.append(row)
            for part, columns in parts.items():
                decided.columns.update(dict.fromkeys(columns))
                decided.parts.setdefault(part, {}).update(dict.fromkeys(columns))
    return found


def _flipped(condition, truth, parts):
    """The condition with the other answer for the empty cells of `parts`."""
    if isinstance(condition, Comparison):
        if condition not in parts:
            return condition
        word, operator = ("and", "is not empty") if truth else ("or", "is empty")
        return Joined(word, (condition, *(Comparison(column, operator) for column in parts[condition])))
    own, added = [], []
    for part in (_flipped(p, truth, parts) for p in condition.parts):
        if isinstance(part, Joined) and part.word == condition.word:
            own.append(part.parts[0])
            added += part.parts[1:]
        else:
            own.append(part)
    return Joined(condition.word, tuple(dict.fromkeys(own + added)))


def written(condition):
    """The condition as it stands in a task."""
    if isinstance(condition, Joined):
        return f" {condition.word} ".join(f"({written(p)})" if isinstance(p, Joined) else written(p) for p in condition.parts)
    return " ".join([condition.column.written, condition.operator, ", ".join(v.written for v in condition.values)]).strip()
