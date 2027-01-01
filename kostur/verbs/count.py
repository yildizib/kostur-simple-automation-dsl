from decimal import Decimal

from .. import ast
from ..errors import Fault
from ..schema import NUMBER
from ..text import after, parse_columns
from .base import Verb, check_columns
from .total import grouped


class Count(Verb):
    name, usage, node = "Count", "Count by <column>, ...", ast.Count

    def parse(self, src, line):
        return ast.Count(tuple(parse_columns(after(src, "by", self.usage))), line=line)

    def check(self, step, schema, ctx):
        check_columns(step.groups, schema, " in 'by'")
        if "count" in step.groups:
            raise Fault("K308", "'count' is the name of the result column and cannot be a group.")
        return schema.only(step.groups).adding("count", NUMBER)

    def run(self, step, table, ctx):
        return grouped(table, step.groups, "count", lambda members: Decimal(len(members)))

    def explain(self, step, today):
        return f"For each {', '.join(step.groups)}, the number of rows is written to the column 'count'."
