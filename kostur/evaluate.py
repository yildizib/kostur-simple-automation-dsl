"""Checking, evaluating and describing conditions, expressions and templates (spec 8, 9)."""
from decimal import Decimal
from operator import ge, gt, le, lt

from .ast import BinOp, Comparison, Field, Joined, Literal, Template
from .errors import Fault
from .schema import BOOL, DATE, EMPTY, NUMBER, TEXT, TYPE_NAMES, UNKNOWN
from .values import NUMBERS, RelativeDay, fold, kind_of, render

_NEEDS = {"over": NUMBER, "under": NUMBER, "at least": NUMBER, "at most": NUMBER, "before": DATE, "after": DATE}
_EQUALITY = ("is", "is not", "is any of", "is none of", "is empty", "is not empty")
_NEGATIVE = ("is not", "is none of")
_ORDER = {"over": gt, "after": gt, "under": lt, "before": lt, "at least": ge, "at most": le}


# Checking

def check_condition(condition, schema):
    if isinstance(condition, Comparison):
        _check_comparison(condition, schema)
        return
    for part in condition.parts:
        check_condition(part, schema)
    if condition.word == "or":
        _refuse_always_true(condition, schema)


def _check_comparison(part, schema):
    if part.operator in ("is empty", "is not empty", "contains"):
        schema.type(part.column)
        return
    column = schema.unmixed(part.column)
    for literal in part.values:
        _check_value(part, literal, column)


def _check_value(part, literal, column):
    kind = kind_of(literal.value).value
    needed = _NEEDS.get(part.operator)
    if needed:
        if column not in (needed, EMPTY, UNKNOWN):
            raise Fault("K303", f"The column '{part.column}' is {TYPE_NAMES[column]}; "
                                f"'{part.operator}' is used only on a {TYPE_NAMES[needed]} column.")
        if kind != needed:
            raise Fault("K303", f"After '{part.operator}' a {TYPE_NAMES[needed]} is needed, "
                                f"but '{literal.raw}' is {TYPE_NAMES[kind]}.")
    elif column not in (kind, EMPTY, UNKNOWN) and not (column == TEXT and not literal.quoted):
        raise Fault("K303", f"The column '{part.column}' is {TYPE_NAMES[column]}, but '{literal.raw}' is {TYPE_NAMES[kind]}.")


def _alternatives(condition):
    """The parts of an `or`, with an `or` in parentheses opened."""
    for part in condition.parts:
        if isinstance(part, Joined) and part.word == "or":
            yield from _alternatives(part)
        else:
            yield part


def _refuse_always_true(condition, schema):
    """K314: the alternatives on one column cover every cell (spec 8.1)."""
    columns = {}
    for part in _alternatives(condition):
        if isinstance(part, Comparison) and part.operator in _EQUALITY:
            columns.setdefault(part.column, []).append(part)
    for column, parts in columns.items():
        kind = schema.type(column)

        def key(literal):
            return fold(literal.value if literal.quoted else literal.raw) if kind == TEXT else \
                fold(literal.value) if isinstance(literal.value, str) else literal.value
        named = {key(v): v for part in parts for v in part.values}
        cells = {True, False} if kind == BOOL else {*named, "\0other"}
        if not all(any(_covers(part, cell, key) for part in parts) for cell in (None, *cells)):
            continue
        message = f"Every row meets this condition: {' or '.join(explain_condition(p) for p in parts)}."
        refused = {key(v): _shown(v) for part in parts if part.operator in _NEGATIVE for v in part.values}
        if len(refused) > 1:
            message += f" To leave out all of them write: {column} is none of {', '.join(refused.values())}"
        raise Fault("K314", message)


def _covers(part, cell, key):
    if part.operator in ("is empty", "is not empty"):
        return (cell is None) == (part.operator == "is empty")
    return (cell in [key(v) for v in part.values]) != (part.operator in _NEGATIVE)


def check_expression(expr, schema):
    """The type of the expression, or a fault."""
    if isinstance(expr, Template):
        for part in expr.parts:
            if isinstance(part, Field):
                schema.type(part.column)
        return TEXT
    if isinstance(expr, Field):
        return schema.type(expr.column)
    if isinstance(expr, Literal):
        return kind_of(expr.value).value
    left, right = (schema.unmixed(side.column) if isinstance(side, Field) else check_expression(side, schema)
                   for side in (expr.left, expr.right))
    if UNKNOWN in (left, right):
        return UNKNOWN
    if EMPTY in (left, right):
        return EMPTY
    if left == right == NUMBER or (left == right == DATE and expr.op == "-"):
        return NUMBER
    raise Fault("K305", f"'{expr.op}' cannot be done between {TYPE_NAMES[left]} and {TYPE_NAMES[right]}: {describe(expr)}")


# Evaluating

def literal_value(literal, today):
    return literal.value.resolve(today) if isinstance(literal.value, RelativeDay) else literal.value


def holds(condition, row, run):
    if isinstance(condition, Comparison):
        return _compare(condition, row.values[condition.column], run)
    return (any if condition.word == "or" else all)(holds(part, row, run) for part in condition.parts)


def _equal(cell, literal, run):
    if isinstance(cell, str):
        return fold(cell) == fold(literal.value if literal.quoted else literal.raw)
    value = literal_value(literal, run.today)
    return kind_of(cell) == kind_of(value) and cell == value


def _compare(part, cell, run):
    operator = part.operator
    if operator == "is empty":
        return cell is None
    if operator == "is not empty":
        return cell is not None
    if cell is None:
        return operator in _NEGATIVE
    if operator == "contains":
        return fold(part.values[0].raw) in fold(render(cell, run.fmt))
    if operator in _EQUALITY:
        return any(_equal(cell, literal, run) for literal in part.values) != (operator in _NEGATIVE)
    return _ORDER[operator](cell, literal_value(part.values[0], run.today))


def evaluate(expr, row, run):
    if isinstance(expr, Field):
        return row.values[expr.column]
    if isinstance(expr, Literal):
        return literal_value(expr, run.today)
    if isinstance(expr, Template):
        texts = []
        for part in expr.parts:
            value = part if isinstance(part, str) else evaluate(part, row, run)
            if value is None:
                return None
            texts.append(value if isinstance(part, str) else render(value, run.fmt))
        return "".join(texts).strip() or None
    left, right = evaluate(expr.left, row, run), evaluate(expr.right, row, run)
    if left is None or right is None:
        return None
    if not isinstance(left, Decimal):
        return Decimal((left - right).days)
    if expr.op == "/":
        if right == 0:
            raise Fault("K501", f"Division by zero: {describe(expr)} ({row.place()}).")
        return NUMBERS.divide(left, right)
    return {"+": NUMBERS.add, "-": NUMBERS.subtract, "*": NUMBERS.multiply}[expr.op](left, right)


# Describing

def describe(expr, inner=False):
    """The written form of an expression."""
    if isinstance(expr, Field):
        return str(expr.column)
    if isinstance(expr, Literal):
        return f'"{expr.raw}"' if expr.quoted else expr.raw
    if isinstance(expr, Template):
        return '"' + "".join(p if isinstance(p, str) else "{" + describe(p) + "}" for p in expr.parts) + '"'
    if isinstance(expr, BinOp):
        text = f"{describe(expr.left, True)} {expr.op} {describe(expr.right, True)}"
        return f"({text})" if inner else text
    return str(expr)


def _day_phrase(value, operator):
    if not isinstance(value, RelativeDay):
        return f"{operator} {render(value)}"
    return f"{operator} today" if value.days == 0 else f"{operator} {value.days} days ago"


def _shown(literal):
    return f'"{literal.raw}"' if literal.quoted else literal.raw


def explain_condition(condition):
    if isinstance(condition, Joined):
        return f" {condition.word} ".join(
            f"({explain_condition(p)})" if isinstance(p, Joined) else explain_condition(p) for p in condition.parts)
    column, operator, values = condition.column, condition.operator, condition.values
    if operator in ("before", "after"):
        return f"{column} is {_day_phrase(values[0].value, operator)}"
    if operator in ("is any of", "is none of"):
        return f"{column} {operator} {', '.join(map(_shown, values))}"
    if operator == "contains":
        return f'{column} contains "{values[0].raw}"'
    if values and not operator.startswith("is"):
        operator = f"is {operator}"
    return " ".join([column, operator, *(v.raw for v in values)])
