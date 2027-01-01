import re

from .. import ast
from ..empty import are_empty, count_rows, places
from ..errors import Fault, SyntaxFault
from ..schema import DATE, EMPTY, NUMBER, TYPE_NAMES, UNKNOWN
from ..table import group_key
from ..text import OPERATORS, parse_columns, parse_name
from .base import Verb, check_columns

USAGES = ("Keep highest <column> per <column>", "Keep 3 highest <column>", "Keep first per <column>")
_WORDS = {"highest": NUMBER, "lowest": NUMBER, "latest": DATE, "earliest": DATE}
_TWIN = {"highest": "latest", "lowest": "earliest", "latest": "highest", "earliest": "lowest"}
_DESCENDING = ("highest", "latest")
MEANT = {"newest": "latest", "oldest": "earliest", "largest": "highest", "biggest": "highest", "smallest": "lowest", "top": "highest"}


def check_compared(which, column, groups, schema):
    """The column after `highest`, `lowest`, `latest` or `earliest`."""
    kind, wanted = schema.unmixed(column), _WORDS[which]
    if kind in (NUMBER, DATE) and kind != wanted:
        raise Fault("K303", f"The column '{column}' is {TYPE_NAMES[kind]}; write '{_TWIN[which]}' instead of '{which}'.")
    if kind not in (wanted, EMPTY, UNKNOWN):
        raise Fault("K303", f"The column '{column}' is {TYPE_NAMES[kind]}; '{which}' is used only on a {TYPE_NAMES[wanted]} column.")
    if column in groups:
        raise Fault("K308", f"'{column}' is both compared and grouped.")


class Pick(Verb):
    """`Keep` that chooses rows by their place in the table or in a group (spec 11.16)."""
    name, usage, node = "Keep", "  or  ".join(USAGES), ast.Pick

    def check(self, step, schema, ctx):
        check_columns(step.groups, schema, " after 'per'")
        if step.column is None:
            return schema
        check_compared(step.which, step.column, step.groups, schema)
        return schema

    def run(self, step, table, ctx):
        needed = [c for c in (step.column, *step.groups) if c is not None]
        groups, without = {}, []
        for index, row in enumerate(table.rows):
            if any(row.values[c] is None for c in needed):
                without.append(row)
            else:
                groups.setdefault(tuple(group_key(row.values[g]) for g in step.groups), []).append(index)
        self._notice_empty(needed, without, ctx)
        chosen, upper, lower = set(), set(), set()
        for members in groups.values():
            taken, same_taken, same_left = _choose(step, members, lambda i: table.rows[i].values[step.column])
            chosen.update(taken)
            upper.update(same_taken)
            lower.update(same_left)
        if lower:
            above, below = (places([table.rows[i] for i in sorted(part)]) for part in (upper, lower))
            ctx.add("B10", f"'{step.column}' is the same in several rows, so the rows higher in the table were taken. "
                           f"Taken: {above}. Not taken: {below}.")
        return table.with_rows(row for index, row in enumerate(table.rows) if index in chosen)

    @staticmethod
    def _notice_empty(needed, rows, ctx):
        if not rows:
            return
        columns = [c for c in needed if any(row.values[c] is None for row in rows)]
        message = f"{count_rows(rows, was=True)} left out because {are_empty(columns)}: {places(rows)}."
        if not ctx.report.frames:
            message += f" If that is right, write this line first: Keep {' and '.join(f'{c.written} is not empty' for c in columns)}"
        ctx.add("B08", message)

    def explain(self, step, today):
        each = f" of each {', '.join(step.groups)}" if step.groups else ""
        if step.column is None:
            return f"Only the first row{each} remains."
        which = f"the {step.which} '{step.column}'"
        return f"Only the row with {which}{each} remains." if step.count == 1 else f"Only the {step.count} rows with {which}{each} remain."


def _choose(step, members, value_of):
    """(the rows taken, those of them that share the last value, the rows left out that share it)."""
    if step.column is None:
        return members[:1], [], []
    ranked = sorted(members, key=value_of, reverse=step.which in _DESCENDING)
    taken, left = ranked[:step.count], ranked[step.count:]
    limit = value_of(taken[-1])
    same = [i for i in left if value_of(i) == limit]
    return taken, [i for i in taken if same and value_of(i) == limit], same


def parse_pick(src, line):
    """The node of `Keep highest ...`, or None if the line is a condition."""
    m = re.match(rf"(?:([0-9]+) )?({'|'.join(_WORDS)}|first)(?: |$)", src.mask)
    if operator := src.find(*OPERATORS):
        if m and m.end() < operator.start() and src[operator.end():].find("per"):
            raise SyntaxFault("K203", f"'{m[2]}' and a condition cannot be on one line; write the condition in a Keep line of its own.")
        return None
    if meant := re.match(rf"([0-9]+ )?({'|'.join(MEANT)}) ([0-9]+ )?", src.mask):
        word = MEANT[meant[2]]
        raise SyntaxFault("K203", f"Write '{word}' instead of '{meant[2]}': "
                                  f"Keep {meant[1] or meant[3] or ''}{word} {src.text[meant.end():]}")
    if not m:
        return None
    rest, which = src[m.end():].strip(), m[2]
    if by := rest.find("by"):
        column, groups = rest.cut(by)
        line = " ".join(filter(None, ("Keep", src.text[:m.end()].strip(), column.text, "per", groups.text)))
        raise SyntaxFault("K203", f"Write 'per' instead of 'by': {line}")
    per = rest.find("per")
    column, groups = rest.cut(per) if per else (rest, None)
    if per and not groups:
        raise _usage()
    groups = tuple(parse_columns(groups)) if per else ()
    if which == "first":
        if m[1] or column or not per:
            raise SyntaxFault("K203", "It is written like this: Keep first per <column>")
        return ast.Pick(1, which, None, groups, line=line)
    if not column:
        raise _usage()
    if found := re.match(r"([0-9]+) ", column.mask):
        raise SyntaxFault("K203", f"The number comes before the word: Keep {found[1]} {which} {rest.text[found.end():]}")
    count = int(m[1][:20]) if m[1] else 1
    if not count:
        raise SyntaxFault("K203", f"The number before '{which}' is 1 or more.")
    return ast.Pick(count, which, parse_name(column), groups, line=line)


def _usage():
    return SyntaxFault("K203", f"It is written like this: {'  or  '.join(USAGES)}")
