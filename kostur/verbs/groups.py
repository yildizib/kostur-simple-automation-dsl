"""What the verbs that make one row out of a group share (spec 11.8, 11.17)."""
from decimal import Decimal
from functools import reduce

from ..errors import Fault, SyntaxFault
from ..schema import EMPTY, NUMBER, TYPE_NAMES, UNKNOWN
from ..table import Row, Table, group_key
from ..text import parse_columns, parse_name, usage_fault
from ..values import NUMBERS
from .base import check_columns

_DONE = {"total": "totalled", "average": "averaged"}


def total_of(numbers):
    return reduce(NUMBERS.add, numbers, Decimal(0))


def average_of(numbers):
    return NUMBERS.divide(total_of(numbers), Decimal(len(numbers))) if numbers else None


def filled(column, value_of):
    """`value_of` the cells of the column that are not empty."""
    return lambda members: value_of([m.values[column] for m in members if m.values[column] is not None])


def number_of_rows(members):
    return Decimal(len(members))


def grouped(table, groups, results):
    """One row per distinct group, in order of first appearance; without groups one row, also for an empty table.

    `results` is {new column: function of the rows of a group}.
    """
    found = {} if groups else {(): []}
    for row in table.rows:
        found.setdefault(tuple(group_key(row.values[g]) for g in groups), []).append(row)
    rows = [Row({**{g: members[0].values[g] for g in groups}, **{name: value_of(members) for name, value_of in results.items()}},
                frozenset().union(*(m.origin for m in members))) for members in found.values()]
    return Table((*groups, *results), tuple(rows))


def parse_grouped(src, verb, counting=False):
    """(column, groups, new name) of `<column> by <groups> as <new-column>`; `counting` has no column."""
    found = src.find("as")
    left, name = src.cut(found) if found else (src, None)
    if name and not left.find("by") and (by := name.find("by")):
        name, groups = name.cut(by)
        if not name or not groups:
            raise usage_fault(verb.usage)
        raise SyntaxFault("K203", f"'as' comes last: {_line(verb.name, left.text, 'by', groups.text, 'as', name.text)}")
    by = left.find("by")
    column, groups = left.cut(by) if by else (left, None)
    if bool(column) == counting or (by and not groups):
        raise usage_fault(verb.usage)
    column = None if counting else parse_name(column)
    groups = tuple(parse_columns(groups)) if by else ()
    if not name:
        usual = column.written if column else "number of rows" if "count" in groups else "count"
        raise needs_a_name(verb.name, left.text, "as", usual)
    return column, groups, parse_name(name)


def needs_a_name(*words):
    return SyntaxFault("K203", f"The result needs a name: {_line(*words)}")


def _line(*words):
    return " ".join(filter(None, words))


def check_grouped(groups, name, schema):
    """The groups exist, are listed once, and leave the new name free."""
    check_columns(groups, schema, " in 'by'")
    check_free(name, groups)


def check_free(name, groups):
    if name in groups:
        raise Fault("K308", f"'{name}' is already a column of 'by'; give the result another name after 'as'.")


def check_added(what, column, groups, schema):
    """The column of a total or an average."""
    kind = schema.unmixed(column)
    if kind not in (NUMBER, EMPTY, UNKNOWN):
        raise Fault("K303", f"The column '{column}' is {TYPE_NAMES[kind]}; only numbers can be {_DONE[what]}.")
    if column in groups:
        raise Fault("K308", f"'{column}' is both {_DONE[what]} and grouped.")


def each(groups):
    return f"For each {', '.join(groups)}" if groups else "For the whole table"


def what_is_left(groups):
    return "only these columns remain" if groups else "only this one row remains"
