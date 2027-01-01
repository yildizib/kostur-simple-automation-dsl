"""A second calculation of the verbs of E09 and the files of E10, written from spec.md alone.

It imports nothing of `kostur`, so that one mistake is not made twice.
"""
from collections import namedtuple
from datetime import timedelta
from decimal import ROUND_HALF_EVEN, ROUND_HALF_UP, Context, Decimal

EXACT = Context(prec=28, rounding=ROUND_HALF_EVEN)
ALPHABET = "abcçdefgğhıijklmnoöpqrsştuüvwxyz"
HIDDEN = "-"  # before the name of a column that a library step was not given
NO_DOUBT = ("is empty", "is not empty")

Row = namedtuple("Row", "values origin")  # {column: value}, the sorted places it comes from: (file, row number)
Table = namedtuple("Table", "types rows")  # {column: "number", "date", "bool" or "text"}
Test = namedtuple("Test", "column operator others")  # others: what it is compared with
Parts = namedtuple("Parts", "word parts")  # "and" or "or"
Column = namedtuple("Column", "name")
Period = namedtuple("Period", "word unit days")  # ("last", "week", None), ("next", None, 5)
Sum = namedtuple("Sum", "sign left right")
Days = namedtuple("Days", "count")
DatePart = namedtuple("DatePart", "part name")
Text = namedtuple("Text", "parts")  # a template: strings and Columns
Notice = namedtuple("Notice", "line code said")


# Values (spec 3.5, 6.3, 6.4)

def fold(text):
    return "".join("i" if letter in "İIı" else letter.lower() for letter in text)


def same(left, right):
    return fold(left) == fold(right) if isinstance(left, str) else left == right


def shown(value):
    """A value in a text, with the format `tr`."""
    if isinstance(value, bool):
        return "evet" if value else "hayır"
    if isinstance(value, Decimal):
        rounded = value.quantize(Decimal("0.01"), ROUND_HALF_UP)
        whole, cents = f"{abs(rounded):.2f}".split(".")
        groups = []
        while whole:
            whole, group = whole[:-3], whole[-3:]
            groups.insert(0, group)
        return ("-" if rounded < 0 else "") + ".".join(groups) + ("" if cents == "00" else f",{cents}")
    return value if isinstance(value, str) else f"{value.day:02}.{value.month:02}.{value.year:04}"


def in_period(day, period, today):
    if period.days:
        ahead = (day - today).days
        return 0 <= (ahead if period.word == "next" else -ahead) < period.days
    if period.unit == "week":
        return day.isocalendar()[:2] == (today - timedelta(days=7)).isocalendar()[:2]
    if period.unit == "year":
        return day.year == today.year - 1
    month = today if period.word == "this" else today.replace(day=1) - timedelta(days=1)
    return (day.year, day.month) == (month.year, month.month)


# Conditions (spec 8)

def compare(operator, left, others, today):
    if operator in ("is", "is any of"):
        return any(same(left, other) for other in others)
    if operator in ("is not", "is none of"):
        return not any(same(left, other) for other in others)
    other = others[0]
    if operator == "in":
        return in_period(left, other, today)
    if operator == "contains":
        return fold(other) in fold(shown(left))
    return {"over": left > other, "after": left > other, "under": left < other, "before": left < other,
            "at least": left >= other, "from": left >= other, "at most": left <= other, "until": left <= other}[operator]


def empty_cells(test, row):
    names = [test.column] + [other.name for other in test.others if isinstance(other, Column)]
    return {name for name in names if row.values[name] is None}


def true(condition, row, today, doubtful=None):
    """Whether the row meets the condition; `doubtful` is the answer for every comparison on an empty cell."""
    if isinstance(condition, Parts):
        results = [true(part, row, today, doubtful) for part in condition.parts]
        return True in results if condition.word == "or" else False not in results
    empty = empty_cells(condition, row)
    if condition.operator in NO_DOUBT:
        return bool(empty) == (condition.operator == "is empty")
    if empty:
        return condition.operator in ("is not", "is none of") if doubtful is None else doubtful
    others = [row.values[other.name] if isinstance(other, Column) else other for other in condition.others]
    return compare(condition.operator, row.values[condition.column], others, today)


def tests_of(condition):
    return [test for part in condition.parts for test in tests_of(part)] if isinstance(condition, Parts) else [condition]


def deciding_columns(condition, row, today):
    """The empty columns that decided about the row (8.5)."""
    if true(condition, row, today, True) == true(condition, row, today, False):
        return set()
    result = true(condition, row, today)
    found = set()
    for test in tests_of(condition):
        if test.operator not in NO_DOUBT and true(test, row, today) == result:
            found |= empty_cells(test, row)
    return found


# Expressions (spec 9)

def value(expression, row, today):
    if isinstance(expression, Column):
        return row.values[expression.name]
    if isinstance(expression, DatePart):
        day = row.values[expression.name]
        return day and (f"{day.year:04}-{day.month:02}" if expression.part == "month" else f"{day.year:04}")
    if isinstance(expression, Text):
        cells = [value(part, row, today) if isinstance(part, Column) else part for part in expression.parts]
        return None if None in cells else "".join(shown(cell) for cell in cells)
    if not isinstance(expression, Sum):
        return expression
    left, right = value(expression.left, row, today), value(expression.right, row, today)
    if left is None or right is None:
        return None
    if isinstance(right, Days):
        return left + timedelta(days=right.count if expression.sign == "+" else -right.count)
    if not isinstance(left, Decimal):
        return Decimal((left - right).days)
    return {"+": EXACT.add, "-": EXACT.subtract, "*": EXACT.multiply, "/": EXACT.divide}[expression.sign](left, right)


def is_calculated(expression):
    return isinstance(expression, (Sum, DatePart)) or isinstance(expression, Text) and any(isinstance(p, Column) for p in expression.parts)


# Notices (spec 8.5)

def names(rows):
    """The rows as a notice writes them, without its limit of five."""
    if all(len(row.origin) == 1 for row in rows):
        found = {}
        for row in rows:
            file, number = row.origin[0]
            found.setdefault(file, []).append(str(number))
        return "; ".join(f"{file} row{'s' if len(numbers) > 1 else ''} {', '.join(numbers)}" for file, numbers in found.items())
    return "; ".join(one_place(row.origin) for row in rows)


def one_place(origin):
    more = f" and {len(origin) - 3} more rows" if len(origin) > 3 else ""
    return ", ".join(f"{file} row {number}" for file, number in origin[:3]) + more if origin else "a table without rows"


def notice(line, code, rows):
    return [Notice(line, code, (len(rows), names(rows)))] if rows else []


# Files (spec 7.5, 7.6)

def file_name(path):
    return path.split("/")[-1]


def files_of(folder, extension, paths):
    """The files that `Open every` reads, in their order."""
    found = [path for path in paths if path.startswith(folder + "/") and "/" not in path[len(folder) + 1:]
             and path.lower().endswith(extension) and not file_name(path).startswith((".", "~$"))]
    return sorted(found, key=lambda path: letters(file_name(path)))


def opened(files, line, types, into=None, every=False):
    """One table of several files. `files` is {path: [(row number, {column: value})]} in the order of reading."""
    notices = [Notice(line, "B13", tuple(files))] if every else []
    stems = {path: file_name(path).rsplit(".", 1)[0] for path in files}
    extra = {into: "text"} if into else {}
    for stem in dict.fromkeys(stems.values()) if into else ():
        if len(same_name := [path for path in files if stems[path] == stem]) > 1:
            notices.append(Notice(line, "B12", (stem, tuple(same_name))))
    rows = [Row({name: values[name] for name in types} | {name: stems[path] for name in extra}, ((path, number),))
            for path, found in files.items() for number, values in found]
    return Table({**types, **extra}, rows), notices


# Library steps (spec 16.5)

def into_body(table, names):
    """The table as the body sees it: {column of the task: its parameter}. What was not given stays, out of sight."""
    return renamed(table, {name: names.get(name, HIDDEN + name) for name in table.types})


def out_of_body(table, names):
    """Back in the task: {parameter: column of the task}. A column that the body made for itself is gone."""
    return renamed(table, {name: name[1:] if name.startswith(HIDDEN) else names.get(name) for name in table.types})


def renamed(table, names):
    return Table({names[name]: kind for name, kind in table.types.items() if names[name]},
                 [Row({names[name]: value for name, value in row.values.items() if names[name]}, row.origin) for row in table.rows])


# Verbs (spec 11): each takes a table and gives the new one and its notices. `line` is the line of the step.

def keep(table, line, today, condition, remove=False):
    met = [true(condition, row, today) for row in table.rows]
    decided = [bool(deciding_columns(condition, row, today)) for row in table.rows]
    notices = [n for result in (True, False)
               for n in notice(line, "B08", [r for r, m, d in zip(table.rows, met, decided, strict=True) if d and m == result])]
    return Table(table.types, [r for r, m in zip(table.rows, met, strict=True) if m != remove]), notices


def fill(table, line, today, column, filling):
    return Table(table.types, [row._replace(values={k: filling if k == column and v is None else v for k, v in row.values.items()})
                               for row in table.rows]), []


def add(table, line, today, name, kind, expression):
    return with_column(table, line, name, kind, [(row, expression) for row in table.rows], today)


def with_column(table, line, name, kind, chosen, today):
    rows = [Row({**row.values, name: value(expression, row, today)}, row.origin) for row, expression in chosen]
    missing = [row for row, (_, expression) in zip(rows, chosen, strict=True) if is_calculated(expression) and row.values[name] is None]
    return Table({**table.types, name: kind}, rows), notice(line, "B09", missing)


def choose(table, line, today, name, kind, cases, otherwise):
    chosen, named = [], []
    for row in table.rows:
        result, columns, said = otherwise, set(), set()
        for expression, condition in cases:
            columns |= deciding_columns(condition, row, today)
            if true(condition, row, today):
                result, said = expression, {test.column for test in tests_of(condition) if test.operator == "is empty"}
                break
        chosen.append((row, result))
        if columns - said:
            named.append(row)
    result, notices = with_column(table, line, name, kind, chosen, today)
    return result, notice(line, "B08", named) + notices


def groups_of(rows, by):
    """Lists of rows, in the order in which their groups appear."""
    found = {}
    for row in rows:
        found.setdefault(tuple(row.values[name] for name in by), []).append(row)
    return list(found.values())


def pick(table, line, today, count, word, column, per):
    usable = [row for row in table.rows if all(row.values[name] is not None for name in [*per, *([column] if column else [])])]
    numbers, taken, same_taken, same_left = {id(row): n for n, row in enumerate(table.rows)}, [], [], []
    for group in groups_of(usable, per):
        if word == "first":
            taken.append(group[0])
            continue
        left, mine = list(group), []
        while left and len(mine) < count:
            best = (max if word in ("highest", "latest") else min)(row.values[column] for row in left)
            mine.append(left.pop(next(i for i, row in enumerate(left) if row.values[column] == best)))
        taken += mine
        if also := [row for row in left if row.values[column] == mine[-1].values[column]]:
            same_left += also
            same_taken += [row for row in mine if row.values[column] == mine[-1].values[column]]
    chosen, same_taken, same_left = (sorted(rows, key=lambda row: numbers[id(row)]) for rows in (taken, same_taken, same_left))
    counted = {id(row) for row in usable}
    notices = notice(line, "B08", [row for row in table.rows if id(row) not in counted])
    if same_left:
        notices.append(Notice(line, "B10", (names(same_taken), names(same_left))))
    return Table(table.types, chosen), notices


def result_of(word, cells):
    if word == "count":
        return Decimal(len(cells))
    cells = [cell for cell in cells if cell is not None]
    if word in ("total", "average"):
        total = Decimal(0)
        for cell in cells:
            total = EXACT.add(total, cell)
        return total if word == "total" else EXACT.divide(total, Decimal(len(cells))) if cells else None
    return (max if word in ("highest", "latest") else min)(cells) if cells else None


def summarize(table, line, today, by, results):
    """`results` is a list of (line, word, column or None, new name); `Total`, `Average` and `Count` have one."""
    groups = groups_of(table.rows, by) if by else [table.rows]
    rows, notices = [], []
    for group in groups:
        cells = {name: group[0].values[name] for name in by}
        for _, word, column, name in results:
            cells[name] = result_of(word, [row.values[column] if column else True for row in group])
        rows.append(Row(cells, tuple(sorted({number for row in group for number in row.origin}))))
    for where, _, column, _ in results:
        if column:
            notices += notice(where, "B11", [row for row in table.rows if row.values[column] is None])
    types = {name: table.types[name] for name in by}
    types.update({name: "date" if word in ("latest", "earliest") else "number" for _, word, _, name in results})
    return Table(types, rows), notices


def letters(text):
    text = text.replace("I", "ı").replace("İ", "i").lower()
    return [(2, ALPHABET.index(x)) if x in ALPHABET else (1, int(x)) if x in "0123456789" else (0, ord(x)) for x in text]


def sort(table, line, today, column, highest_first):
    def key(row):
        return letters(row.values[column]) if table.types[column] == "text" else row.values[column]
    filled = [row for row in table.rows if row.values[column] is not None]
    ordered = sorted(reversed(filled), key=key)[::-1] if highest_first else sorted(filled, key=key)
    return Table(table.types, ordered + [row for row in table.rows if row.values[column] is None]), []
