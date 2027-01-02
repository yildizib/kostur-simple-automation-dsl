"""Checking, evaluating and describing conditions, expressions and templates (spec 8, 9)."""
import re
from datetime import timedelta
from decimal import Decimal
from operator import ge, gt, le, lt

from .ast import BinOp, Comparison, DatePart, Days, Field, Joined, Literal, Template
from .errors import Fault
from .schema import BOOL, DATE, EMPTY, NUMBER, TEXT, TYPE_NAMES, UNKNOWN
from .values import NUMBERS, MonthEnd, RelativeDay, fold, kind_of, other_spellings, render

_NEEDS = {"over": NUMBER, "under": NUMBER, "at least": NUMBER, "at most": NUMBER, "before": DATE, "after": DATE,
          "from": DATE, "until": DATE, "in": DATE}
_EQUALITY = ("is", "is not", "is any of", "is none of", "is empty", "is not empty")
_NEGATIVE = ("is not", "is none of")
_ORDER = {"over": gt, "after": gt, "under": lt, "before": lt, "at least": ge, "at most": le, "from": ge, "until": le}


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
        for value in part.values:
            refuse_unclear(value, schema, text=True, operator=part.operator)
        return
    column = schema.unmixed(part.column)
    for value in part.values:
        if isinstance(value, Field):
            _check_columns(part, value.column, column, schema.unmixed(value.column))
        else:
            if part.operator != "in":
                refuse_unclear(value, schema, text=column == TEXT, operator=part.operator)
            _check_value(part, value, column)


def _check_columns(part, other, kind, other_kind):
    needed = _NEEDS.get(part.operator)
    known = {k for k in (kind, other_kind) if k not in (EMPTY, UNKNOWN)}
    if len(known) < 2 and (not needed or known <= {needed}):
        return
    hint = f" '{part.operator}' needs two {TYPE_NAMES[needed]} columns." if needed else " Only columns of the same type can be compared."
    raise Fault("K303", f"The column '{part.column}' is {TYPE_NAMES[kind]} and the column '{other}' is {TYPE_NAMES[other_kind]}.{hint}")


def refuse_unclear(literal, schema, text=False, operator=None):
    """K315: a bare word that is a value and the name of a column. `text`: it is compared with a text, so quotes are right.
    A list and `contains` take no column, so brackets are not suggested there."""
    if literal.quoted or literal.given or literal.raw not in schema:
        return
    if text or isinstance(literal.value, str):
        value = f'"{literal.raw}"'
    else:
        value = next((s for s in other_spellings(literal.value, literal.raw) if s not in schema), f'"{literal.raw}"')
    column = (f"After '{operator}' no column can be written" if operator in ("contains", "is any of", "is none of", "with")
              else f"For the column write [{literal.raw}]")
    advice = f", for the value write {value}"
    if isinstance(literal.value, MonthEnd) and not text:  # it has one spelling only
        advice = ". To use the day, give the column another name in the file"
    raise Fault("K315", f"'{literal.raw}' is a value and also the name of a column. {column}{advice}")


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


def comparisons(condition):
    """Every comparison of a condition."""
    if isinstance(condition, Comparison):
        return [condition]
    return [found for part in condition.parts for found in comparisons(part)]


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
        if isinstance(part, Comparison) and part.operator in _EQUALITY and not any(isinstance(v, Field) for v in part.values):
            columns.setdefault(part.column, []).append(part)
    for column, parts in columns.items():
        kind = schema.type(column)

        def key(literal):
            return fold(literal.value if literal.quoted else literal.raw) if kind == TEXT else \
                fold(literal.value) if isinstance(literal.value, str) else literal.value
        cells = {True, False} if kind == BOOL else {"\0other", *(key(v) for part in parts for v in part.values)}
        if not all(any(_covers(part, cell, key) for part in parts) for cell in (None, *cells)):
            continue
        message = f"Every row meets this condition: {' or '.join(explain_condition(p, None) for p in parts)}."
        refused = {key(v): v.written for part in parts if part.operator in _NEGATIVE for v in part.values}
        if len(refused) > 1:
            message += f" To leave out all of them write: {parts[0].column.written} is none of {', '.join(refused.values())}"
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
        _refuse_other_units(expr.column, schema)
        return schema.type(expr.column)
    if isinstance(expr, Literal):
        refuse_unclear(expr, schema)
        return kind_of(expr.value).value
    if isinstance(expr, DatePart):
        return _check_date_part(expr, schema)
    if isinstance(expr, Days):
        _refuse_column_name(expr, schema)
        raise Fault("K305", f"'{expr.raw}' is written only after a date and '+' or '-', such as: Due Date + {expr.raw}")
    return _check_operation(expr, schema)


def _refuse_column_name(expr, schema):
    """K315: `30 days` or `month of birth` may also be the name of a column."""
    if (words := describe(expr)) in schema:
        raise Fault("K315", f"'{words}' is a calculation with dates and also the name of a column. For the column write [{words}]")


_OTHER_UNITS = re.compile(r"-?[0-9][0-9.,]* (?:days?|weeks?|months?|years?)")


def _refuse_other_units(column, schema):
    """`1 day` or `2 weeks`, unless it is a column."""
    if not column.bracketed and schema.known and column not in schema and _OTHER_UNITS.fullmatch(column):
        raise Fault("K203", f"'{column}' cannot be written. A date is moved by a whole number of days, such as: Due Date + 30 days")


def _check_date_part(expr, schema):
    if not expr.column.bracketed:
        _refuse_column_name(expr, schema)
    kind = schema.unmixed(expr.column)
    if kind in (EMPTY, UNKNOWN):
        return kind
    if kind != DATE:
        raise Fault("K303", f"'{expr.unit} of' needs a date column; the column '{expr.column}' is {TYPE_NAMES[kind]}.")
    return TEXT


def _check_operation(expr, schema):
    def type_of(side):
        kind = check_expression(side, schema)
        return schema.unmixed(side.column) if isinstance(side, Field) else kind
    if isinstance(expr.right, Days) and expr.op in ("+", "-"):
        _refuse_column_name(expr.right, schema)
        left = type_of(expr.left)
        if left not in (DATE, EMPTY, UNKNOWN):
            raise Fault("K305", f"Days are added only to a date, but {_written(expr.left)} is {TYPE_NAMES[left]}: {describe(expr)}")
        return left
    if isinstance(expr.left, Days) and expr.op == "+" and not isinstance(expr.right, Days):
        _refuse_column_name(expr.left, schema)
        raise Fault("K305", f"Write the date first: {_written(expr.right)} + {expr.left.raw}")
    left, right = type_of(expr.left), type_of(expr.right)
    if UNKNOWN in (left, right):
        return UNKNOWN
    if EMPTY in (left, right):
        return EMPTY
    if left == right == NUMBER or (left == right == DATE and expr.op == "-"):
        return NUMBER
    message = f"'{expr.op}' cannot be done between {TYPE_NAMES[left]} and {TYPE_NAMES[right]}: {describe(expr)}."
    if {left, right} == {DATE, NUMBER} and (expr.op == "+" or (expr.op == "-" and left == DATE)):
        day, number = (expr.left, expr.right) if left == DATE else (expr.right, expr.left)
        if isinstance(number, Literal) and number.raw.isdigit():
            message += f" For days write: {_written(day)} {expr.op} {int(number.raw)} days"
        else:
            message += f" Only a fixed whole number of days can be used, such as: {_written(day)} {expr.op} 30 days"
    raise Fault("K305", message)


# Evaluating

def literal_value(literal, today):
    return literal.value.resolve(today) if isinstance(literal.value, (RelativeDay, MonthEnd)) else literal.value


def holds(condition, row, run):
    if isinstance(condition, Comparison):
        return _compare(condition, row, run)
    return (any if condition.word == "or" else all)(holds(part, row, run) for part in condition.parts)


def _equal(cell, literal, run):
    """Whether a cell is the literal; a filled cell of another column comes as it is."""
    if not isinstance(literal, Literal):
        return fold(cell) == fold(literal) if isinstance(cell, str) and isinstance(literal, str) else cell == literal
    if isinstance(cell, str):
        return fold(cell) == fold(literal.value if literal.quoted else literal.raw)
    value = literal_value(literal, run.today)
    return kind_of(cell) == kind_of(value) and cell == value


def _compare(part, row, run):
    cell, operator = row.values[part.column], part.operator
    values = [row.values[v.column] if isinstance(v, Field) else v for v in part.values]
    if operator == "is empty":
        return cell is None
    if operator == "is not empty":
        return cell is not None
    if cell is None or None in values:
        return operator in _NEGATIVE
    if operator == "contains":
        return fold(values[0].raw) in fold(render(cell, run.fmt))
    if operator in _EQUALITY:
        return any(_equal(cell, value, run) for value in values) != (operator in _NEGATIVE)
    if operator == "in":
        first, last = values[0].value.resolve(run.today)
        return first <= cell <= last
    limit = literal_value(values[0], run.today) if isinstance(values[0], Literal) else values[0]
    return _ORDER[operator](cell, limit)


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
    if isinstance(expr, DatePart):
        day = row.values[expr.column]
        return day and (f"{day.year:04}" if expr.unit == "year" else f"{day.year:04}-{day.month:02}")
    if isinstance(expr.right, Days):
        return _moved(expr, evaluate(expr.left, row, run), row)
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


def columns_of(expr):
    """The columns whose values the expression uses, each once, in the order written."""
    if isinstance(expr, (Field, DatePart)):
        return [expr.column]
    parts = expr.parts if isinstance(expr, Template) else (expr.left, expr.right) if isinstance(expr, BinOp) else ()
    return list(dict.fromkeys(c for part in parts for c in columns_of(part)))


def _moved(expr, day, row):
    days = timedelta(days=expr.right.count)
    try:
        return day and (day + days if expr.op == "+" else day - days)
    except OverflowError:
        raise Fault("K110", f"The result is not a date on the calendar: {describe(expr)} ({row.place()}).") from None


# Describing

def _written(expr):
    """An operand as it stands in a task, for a message that suggests a line."""
    return expr.written if isinstance(expr, Field) else describe(expr, True)


def describe(expr, inner=False):
    """The written form of an expression."""
    if isinstance(expr, Field):
        return str(expr.column)
    if isinstance(expr, Literal):
        return expr.written
    if isinstance(expr, DatePart):
        return f"{expr.unit} of {expr.column}"
    if isinstance(expr, Days):
        return expr.raw
    if isinstance(expr, Template):
        return '"' + "".join(p if isinstance(p, str) else "{" + describe(p) + "}" for p in expr.parts) + '"'
    if isinstance(expr, BinOp):
        text = f"{describe(expr.left, True)} {expr.op} {describe(expr.right, True)}"
        return f"({text})" if inner else text
    return str(expr)


def real_day(literal, today):
    """What a reader cannot see in `last day of last month`: the day that it is."""
    return f" (today that is {render(literal.value.resolve(today))})" if isinstance(literal.value, MonthEnd) and today else ""


def describe_days(expr, today):
    """The written form of an expression, and the real day of every month end in it."""
    def ends(part):
        if isinstance(part, BinOp):
            return ends(part.left) | ends(part.right)
        return {part.raw: part} if isinstance(part, Literal) and isinstance(part.value, MonthEnd) else {}
    found = ends(expr)
    if isinstance(expr, Literal):
        return describe(expr) + real_day(expr, today)
    days = " and ".join(f"{raw} is {render(literal.value.resolve(today))}" for raw, literal in found.items())
    return describe(expr) + (f" (today {days})" if days else "")


def _day_phrase(literal, operator, today):
    value = literal.value
    if isinstance(value, MonthEnd):
        return f"{operator} {literal.raw}{real_day(literal, today)}"
    if not isinstance(value, RelativeDay):
        return f"{operator} {render(value)}"
    return f"{operator} today" if value.days == 0 else f"{operator} {value.days} days ago"


_SAID = {"from": "on or after", "until": "on or before"}


def explain_condition(condition, today):
    """The condition in words; a period is shown with its real days of `today`."""
    if isinstance(condition, Joined):
        return f" {condition.word} ".join(
            f"({explain_condition(p, today)})" if isinstance(p, Joined) else explain_condition(p, today) for p in condition.parts)
    column, operator, values = condition.column, condition.operator, condition.values
    if values and isinstance(values[0], Field):
        words = {"is": "is the same as", "is not": "is not the same as"}.get(operator, f"is {_SAID.get(operator, operator)}")
        return f"{column} {words} the column '{values[0].column}'"
    if operator in ("before", "after", "from", "until"):
        return f"{column} is {_day_phrase(values[0], _SAID.get(operator, operator), today)}"
    if operator == "in":
        first, last = values[0].value.resolve(today)
        return f"{column} is in {values[0].raw} (today that is {render(first)} to {render(last)})"
    if operator in ("is any of", "is none of"):
        return f"{column} {operator} {', '.join(v.written + real_day(v, today) for v in values)}"
    if operator == "contains":
        return f'{column} contains "{values[0].raw}"'
    if values and not operator.startswith("is"):
        operator = f"is {operator}"
    return " ".join([column, operator, *(v.raw + real_day(v, today) for v in values)])
