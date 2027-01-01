from .. import ast
from ..empty import notice_not_calculated
from ..errors import SyntaxFault
from ..evaluate import check_expression, describe, evaluate
from ..expr import parse_expression, parse_template
from ..schema import UNKNOWN
from ..table import Row, Table
from ..text import parse_name, usage_fault
from .base import Verb


class Add(Verb):
    name, usage, node = "Add", "Add <new-column>: <expression>", ast.Add

    def parse(self, src, line):
        name, *rest = src.split(":")
        if len(rest) != 1 or not rest[0]:
            raise usage_fault(self.usage)
        inside = rest[0].quoted
        if inside is None and rest[0].text.startswith('"'):
            raise SyntaxFault("K203", f"There is extra text next to the quoted text: {rest[0].text}")
        value = parse_expression(rest[0]) if inside is None else parse_template(inside)
        return ast.Add(parse_name(name), value, line=line)

    def check(self, step, schema, ctx):
        schema.must_be_new(step.name)
        kind = ctx.attempt(lambda: check_expression(step.value, schema), UNKNOWN)
        return schema.adding(step.name, kind)

    def run(self, step, table, ctx):
        notice_not_calculated(step.name, lambda row: step.value, table.rows, ctx)
        return add_column(table, step.name, lambda row: evaluate(step.value, row, ctx))

    def explain(self, step, today):
        return f"The column '{step.name}' is added: {describe(step.value)}."


def add_column(table, name, value_of):
    return Table(table.columns + (name,), tuple(Row({**r.values, name: value_of(r)}, r.origin) for r in table.rows))
