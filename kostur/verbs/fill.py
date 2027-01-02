from .. import ast
from ..errors import Fault
from ..evaluate import literal_value, real_day, refuse_unclear
from ..expr import parse_filling
from ..schema import EMPTY, TEXT, TYPE_NAMES, UNKNOWN
from ..table import Row
from ..text import parse_name, usage_fault
from ..values import kind_of, parse_literal
from .base import Verb


class Fill(Verb):
    name, usage, node = "Fill", "Fill <column> with <value>", ast.Fill

    def parse(self, src, line):
        found = src.find("with")
        left, right = src.cut(found) if found else (None, None)
        if not left or not right:
            raise usage_fault(self.usage)
        return ast.Fill(parse_name(left), parse_filling(right), line=line)

    def check(self, step, schema, ctx):
        kind, value = schema.unmixed(step.column), step.value
        refuse_unclear(value, schema, text=kind == TEXT, operator="with")
        given = kind_of(value.value).value
        if kind == EMPTY:
            return schema.adding(step.column, given)
        if kind not in (given, UNKNOWN):
            raise Fault("K303", f"The column '{step.column}' is {TYPE_NAMES[kind]}, "
                                f"but {value.written} is {TYPE_NAMES[given]}. {_hint(value, kind)}")
        return schema

    def run(self, step, table, ctx):
        value = literal_value(step.value, ctx.today)
        return table.with_rows(Row({**r.values, step.column: value}, r.origin) if r.values[step.column] is None else r for r in table.rows)

    def explain(self, step, today):
        return f"Empty cells in the column '{step.column}' become {step.value.written}{real_day(step.value, today)}."


def _hint(value, kind):
    if kind == TEXT:
        return f'Write it in quotes: "{value.raw}"'
    if value.quoted and kind_of(parse_literal(value.raw)).value == kind:
        return f"Write it without quotes: {value.raw}"
    return "Empty cells are filled with a value of the same type."
