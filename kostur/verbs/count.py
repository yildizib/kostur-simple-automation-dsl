from decimal import Decimal

from .. import ast
from ..schema import NUMBER
from .base import Verb
from .groups import check_grouped, each, grouped, left, parse_grouped


class Count(Verb):
    name, usage, node = "Count", "Count by <column>, ... as <new-column>  or  Count as <new-column>", ast.Count
    needs_rest = False

    def parse(self, src, line):
        _, groups, name = parse_grouped(src, self, counting=True)
        return ast.Count(groups, name, line=line)

    def check(self, step, schema, ctx):
        check_grouped(step.groups, step.name, schema)
        return schema.only(step.groups).adding(step.name, NUMBER)

    def run(self, step, table, ctx):
        return grouped(table, step.groups, step.name, lambda members: Decimal(len(members)))

    def explain(self, step, today):
        return f"{each(step.groups)}, the number of rows is written to the column '{step.name}'; {left(step.groups)}."
