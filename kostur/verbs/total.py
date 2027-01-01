from decimal import Decimal
from functools import reduce

from .. import ast
from ..errors import Fault
from ..schema import EMPTY, NUMBER, TYPE_NAMES, UNKNOWN
from ..table import Row, Table, group_key
from ..text import cut_at_by, parse_columns, parse_name
from ..values import NUMBERS
from .base import Verb, check_columns


def grouped(table, groups, column, value_of):
    """One row per distinct group, in order of first appearance."""
    found = {}
    for row in table.rows:
        found.setdefault(tuple(group_key(row.values[g]) for g in groups), []).append(row)
    rows = [Row({**{g: members[0].values[g] for g in groups}, column: value_of(members)},
                frozenset().union(*(m.origin for m in members))) for members in found.values()]
    return Table(tuple(groups) + (column,), tuple(rows))


class Total(Verb):
    name, usage, node = "Total", "Total <column> by <column>, ...", ast.Total

    def parse(self, src, line):
        column, groups = cut_at_by(src, self.usage)
        return ast.Total(parse_name(column), tuple(parse_columns(groups)), line=line)

    def check(self, step, schema, ctx):
        kind = schema.unmixed(step.column)
        if kind not in (NUMBER, EMPTY, UNKNOWN):
            raise Fault("K303", f"The column '{step.column}' is {TYPE_NAMES[kind]}; only numbers can be totalled.")
        check_columns(step.groups, schema, " in 'by'")
        if step.column in step.groups:
            raise Fault("K308", f"'{step.column}' is both totalled and grouped.")
        return schema.only(step.groups).adding(step.column, NUMBER)

    def run(self, step, table, ctx):
        def total(members):
            return reduce(NUMBERS.add, (m.values[step.column] for m in members if m.values[step.column] is not None), Decimal(0))
        return grouped(table, step.groups, step.column, total)

    def explain(self, step, today):
        return f"For each {', '.join(step.groups)}, '{step.column}' is totalled; only these columns remain."
