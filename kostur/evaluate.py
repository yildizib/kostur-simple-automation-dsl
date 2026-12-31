"""Checking, evaluating and describing conditions, expressions and templates (spec 8, 9)."""
from decimal import Decimal

from .ast import BinOp, Field, Literal, Template
from .errors import Fault
from .schema import DATE, EMPTY, NUMBER, TEXT, TURKISH, UNKNOWN
from .values import NUMBERS, RelativeDay, fold, kind_of, render

_NEEDS = {"over": NUMBER, "under": NUMBER, "before": DATE, "after": DATE}


# Checking

def check_condition(condition, schema):
    for part in condition.any_of:
        _check_comparison(part, schema)


def _check_comparison(part, schema):
    if part.operator in ("is empty", "is not empty", "contains"):
        schema.type(part.column)
        return
    column = schema.unmixed(part.column)
    literal = kind_of(part.literal.value).value
    needed = _NEEDS.get(part.operator)
    if needed:
        if column not in (needed, EMPTY, UNKNOWN):
            raise Fault("K303", f"'{part.column}' sütunu {TURKISH[column]}; "
                                f"'{part.operator}' yalnızca {TURKISH[needed]} sütununda kullanılır.")
        if literal != needed:
            raise Fault("K303", f"'{part.operator}' kelimesinden sonra {TURKISH[needed]} gelmeli, '{part.literal.raw}' {TURKISH[literal]}.")
    elif column not in (literal, EMPTY, UNKNOWN) and not (column == TEXT and not part.literal.quoted):
        raise Fault("K303", f"'{part.column}' sütunu {TURKISH[column]}, ama '{part.literal.raw}' {TURKISH[literal]}.")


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
    raise Fault("K305", f"{TURKISH[left]} ile {TURKISH[right]} arasında '{expr.op}' yapılamaz: {describe(expr)}")


# Evaluating

def literal_value(literal, today):
    return literal.value.resolve(today) if isinstance(literal.value, RelativeDay) else literal.value


def holds(condition, row, run):
    return any(_compare(part, row.values[part.column], run) for part in condition.any_of)


def _compare(part, cell, run):
    operator = part.operator
    if operator == "is empty":
        return cell is None
    if operator == "is not empty":
        return cell is not None
    if cell is None:
        return operator == "is not"
    if operator == "contains":
        return fold(part.literal.raw) in fold(render(cell, run.fmt))
    value = literal_value(part.literal, run.today)
    if operator in ("is", "is not"):
        if isinstance(cell, str):
            same = fold(cell) == fold(part.literal.value if part.literal.quoted else part.literal.raw)
        else:
            same = kind_of(cell) == kind_of(value) and cell == value
        return same == (operator == "is")
    return cell > value if operator in ("over", "after") else cell < value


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
            raise Fault("K501", f"Sıfıra bölünüyor: {describe(expr)} ({row.place()}).")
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


_SENTENCES = {"is": "{c} değeri {v}", "is not": "{c} değeri {v} değil", "over": "{c}, {v} değerinden büyük",
              "under": "{c}, {v} değerinden küçük", "contains": "{c} içinde \"{v}\" geçiyor",
              "is empty": "{c} boş", "is not empty": "{c} dolu"}


def _day_phrase(value, operator):
    side = "önce" if operator == "before" else "sonra"
    if not isinstance(value, RelativeDay):
        return f"{render(value)} tarihinden {side}"
    return f"bugünden {side}" if value.days == 0 else f"{value.days} gün önceki tarihten {side}"


def explain_condition(condition):
    parts = []
    for part in condition.any_of:
        if part.operator in ("before", "after"):
            parts.append(f"{part.column}, {_day_phrase(part.literal.value, part.operator)}")
        else:
            value = part.literal and (render(part.literal.value) if isinstance(part.literal.value, bool) else part.literal.raw)
            parts.append(_SENTENCES[part.operator].format(c=part.column, v=value))
    return " veya ".join(parts)
