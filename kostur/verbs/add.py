import re

from .. import ast
from ..empty import notice_not_calculated
from ..errors import Fault, SyntaxFault
from ..evaluate import check_expression, describe, describe_days, evaluate
from ..expr import parse_expression, parse_template
from ..schema import EMPTY, NUMBER, TYPE_NAMES, UNKNOWN
from ..table import Row, Table
from ..text import parse_name, usage_fault
from ..values import rounded
from .base import Verb


class Add(Verb):
    name, usage, node = "Add", "Add <new-column>: <expression>", ast.Add

    def parse(self, src, line):
        name, *rest = src.split(":")
        if len(rest) != 1 or not rest[0]:
            raise usage_fault(self.usage)
        calculation, places = _places(rest[0], name)
        inside = calculation.quoted
        if inside is None and calculation.text.startswith('"'):
            raise SyntaxFault("K203", f"There is extra text next to the quoted text: {calculation.text}")
        value = parse_expression(calculation) if inside is None else parse_template(inside)
        return ast.Add(parse_name(name), value, places, line=line)

    def check(self, step, schema, ctx):
        schema.must_be_new(step.name)
        kind = ctx.attempt(lambda: check_expression(step.value, schema), UNKNOWN)
        if step.places is not None and kind not in (NUMBER, EMPTY, UNKNOWN):
            ctx.attempt(lambda: _refuse_rounding(step, schema), None)
        return schema.adding(step.name, kind)

    def run(self, step, table, ctx):
        notice_not_calculated(step.name, lambda row: step.value, table.rows, ctx)
        return add_column(table, step.name, lambda row: rounded(evaluate(step.value, row, ctx), step.places))

    def explain(self, step, today):
        return f"The column '{step.name}' is added: {describe_days(step.value, today)}{_said(step.places)}."


def _places(src, name):
    """The calculation without `, rounded to <n>`, and the number of places or None."""
    *before, last = src.split(",")
    if before and re.match(r"round(ed|ing)?\b", last.mask, re.IGNORECASE):
        calculation = src[:len(src.text) - len(last.text)].strip()[:-1].strip()
    elif m := re.search(r" rounded to -?[0-9]+$", src.mask):
        calculation, last = src[:m.start()], None
    else:
        return src, None
    if not calculation or calculation.text.startswith('"'):
        raise SyntaxFault("K203", "Only the result of a calculation can be rounded, such as: "
                                  f"Add {name.text}: <number column> / 3, rounded to 2")
    if last and (m := re.fullmatch("rounded to ([0-6])", last.mask)):
        return calculation, int(m[1])
    message = f"Rounding is written like this, with 0 to 6 places: Add {name.text}: {calculation.text}, rounded to 2"
    if last is None and not re.search(r" [-+*/] ", src.mask):
        message += f". If it is the name of a column, write [{src.text}]"
    raise SyntaxFault("K203", message)


def _refuse_rounding(step, schema):
    if isinstance(step.value, ast.Field):
        schema.unmixed(step.value.column)
    kind = TYPE_NAMES[check_expression(step.value, schema)]
    raise Fault("K305", f"Only a number can be rounded, but {describe(step.value)} is {kind}. Delete ', rounded to {step.places}'")


def _said(places):
    if places is None:
        return ""
    if places == 0:
        return ", rounded to a whole number"
    return f", rounded to {places} decimal place{'s' if places > 1 else ''}"


def add_column(table, name, value_of):
    return Table(table.columns + (name,), tuple(Row({**r.values, name: value_of(r)}, r.origin) for r in table.rows))
