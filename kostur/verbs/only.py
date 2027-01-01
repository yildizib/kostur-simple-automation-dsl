from .. import ast
from ..table import Row, Table
from ..text import parse_columns
from .base import Verb, check_columns


class Only(Verb):
    name, usage, node = "Only", "Only <column>, ...", ast.Only

    def parse(self, src, line):
        return ast.Only(tuple(parse_columns(src)), line=line)

    def check(self, step, schema, ctx):
        check_columns(step.columns, schema)
        return schema.only(step.columns)

    def run(self, step, table, ctx):
        return Table(step.columns, tuple(Row({c: r.values[c] for c in step.columns}, r.origin) for r in table.rows))

    def explain(self, step, today):
        return f"Only these columns remain: {', '.join(step.columns)}."
