"""What the verbs that make one row out of a group share (spec 11.8)."""
from ..errors import Fault, SyntaxFault
from ..table import Row, Table, group_key
from ..text import parse_columns, parse_name, usage_fault
from .base import check_columns


def grouped(table, groups, column, value_of):
    """One row per distinct group, in order of first appearance; without groups one row, also for an empty table."""
    found = {} if groups else {(): []}
    for row in table.rows:
        found.setdefault(tuple(group_key(row.values[g]) for g in groups), []).append(row)
    rows = [Row({**{g: members[0].values[g] for g in groups}, column: value_of(members)},
                frozenset().union(*(m.origin for m in members))) for members in found.values()]
    return Table(tuple(groups) + (column,), tuple(rows))


def parse_grouped(src, verb, counting=False):
    """(column, groups, new name) of `<column> by <groups> as <new-column>`; `counting` has no column."""
    found = src.find("as")
    left, name = src.cut(found) if found else (src, None)
    if name and not left.find("by") and (by := name.find("by")):
        name, groups = name.cut(by)
        if not name or not groups:
            raise usage_fault(verb.usage)
        raise SyntaxFault("K203", f"'as' comes last: {' '.join(filter(None, (verb.name, left.text, 'by', groups.text, 'as', name.text)))}")
    by = left.find("by")
    column, groups = left.cut(by) if by else (left, None)
    if bool(column) == counting or (by and not groups):
        raise usage_fault(verb.usage)
    column = None if counting else parse_name(column)
    groups = tuple(parse_columns(groups)) if by else ()
    if not name:
        usual = column.written if column else "number of rows" if "count" in groups else "count"
        raise SyntaxFault("K203", f"The result needs a name: {' '.join(filter(None, (verb.name, left.text, 'as', usual)))}")
    return column, groups, parse_name(name)


def check_grouped(groups, name, schema):
    """The groups exist, are listed once, and leave the new name free."""
    check_columns(groups, schema, " in 'by'")
    if name in groups:
        raise Fault("K308", f"'{name}' is already a column of 'by'; give the result another name after 'as'.")


def each(groups):
    return f"For each {', '.join(groups)}" if groups else "For the whole table"


def left(groups):
    return "only these columns remain" if groups else "only this one row remains"
