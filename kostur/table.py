"""Tables, and turning a raw grid into one (spec 7)."""
import unicodedata
from dataclasses import dataclass
from datetime import date, datetime, time
from decimal import Context, Decimal

from .errors import Fault
from .schema import EMPTY, MIXED, TYPE_NAMES, Schema
from .values import TR, canonical, kind_of, read_text_cell, render

_CELL_DIGITS = Context(prec=15)


@dataclass(frozen=True)
class Row:
    values: dict
    origin: frozenset  # of (file, row number)

    def place(self):
        """Where the row came from, for messages."""
        if not self.origin:
            return "a table without rows"
        found = sorted(self.origin)
        shown = ", ".join(f"{file} row {number}" for file, number in found[:3])
        return shown + (f" and {len(found) - 3} more rows" if len(found) > 3 else "")


@dataclass(frozen=True)
class Table:
    columns: tuple
    rows: tuple

    def with_rows(self, rows):
        return Table(self.columns, tuple(rows))

    def without(self, columns):
        if not columns:
            return self
        return Table(tuple(c for c in self.columns if c not in columns), tuple(
            Row({c: v for c, v in row.values.items() if c not in columns}, row.origin) for row in self.rows))


def clean(text):
    return " ".join(unicodedata.normalize("NFC", text).split())


def _is_blank(cell):
    return cell is None or (isinstance(cell, str) and not cell.strip())


def _read_cell(cell, fmt):
    if _is_blank(cell):
        return None
    if isinstance(cell, bool):
        return cell
    if isinstance(cell, (int, float, Decimal)):
        number = Decimal(cell) if not isinstance(cell, float) else Decimal(repr(cell))
        return _CELL_DIGITS.plus(number) if number.is_finite() else str(cell)
    if isinstance(cell, datetime):
        return cell.date()
    if isinstance(cell, date):
        return cell
    if isinstance(cell, time):
        return f"{cell.hour:02}:{cell.minute:02}"
    return read_text_cell(unicodedata.normalize("NFC", str(cell)), fmt)


def _find_header(file, rows):
    if not rows:
        raise Fault("K405", f"{file} has no data.")
    best, size = None, 0
    for index, (_, cells) in enumerate(rows[:10]):
        filled = [c for c in cells if not _is_blank(c)]
        if all(isinstance(c, str) for c in filled) and len(filled) > size:
            best, size = index, len(filled)
    if best is None:
        raise Fault("K405", f"The header row of {file} was not found; one of the first 10 rows must hold only column names.")
    return best


def _is_digit_string(value):
    return isinstance(value, str) and value.isascii() and value.isdigit()


@dataclass(frozen=True)
class Part:
    """One file before its cells are understood."""
    file: str
    numbers: tuple  # the real row numbers
    columns: dict  # name -> raw cells
    notices: tuple


def read_part(file, grid):
    """Finds the header in the raw grid of a `read` driver."""
    rows = [(number, list(cells)) for number, cells in grid if not all(map(_is_blank, cells))]
    header = _find_header(file, rows)
    names, columns, notices = rows[header][1], {}, []
    width = max(len(cells) for _, cells in rows[header:])
    data = rows[header + 1:]
    for position in range(width):
        cell = names[position] if position < len(names) else None
        raw = [cells[position] if position < len(cells) else None for _, cells in data]
        if _is_blank(cell):
            if not all(map(_is_blank, raw)):
                notices.append(("B07", f"{file}: column {position + 1} has no header and was not read."))
            continue
        name = clean(cell)
        if name in columns:
            raise Fault("K406", f"The header '{name}' is in {file} twice.")
        columns[name] = raw
    return Part(file, tuple(number for number, _ in data), columns, tuple(notices))


def join_parts(parts, fmt=TR):
    """(Table, Schema, notices) of one or several files, one below the other; the cells of all decide the type of a column."""
    first = parts[0]
    _same_columns(first, parts[1:])
    origins = [(part.file, number) for part in parts for number in part.numbers]
    read = {}
    for name in first.columns:
        raw = [cell for part in parts for cell in part.columns[name]]
        read[name] = _code_column(raw, [_read_cell(c, fmt) for c in raw], fmt)
    places = [f"row {number}" if len(parts) == 1 else f"{file} row {number}" for file, number in origins]
    table = Table(tuple(first.columns), tuple(
        Row({name: values[i] for name, values in read.items()}, frozenset([origin])) for i, origin in enumerate(origins)))
    return table, _schema(read, places, fmt), [notice for part in parts for notice in part.notices]


def _same_columns(first, others):
    """The order may differ, the names may not."""
    found = []
    for part in others:
        missing = [f"'{name}'" for name in first.columns if name not in part.columns]
        extra = [f"'{name}'" for name in part.columns if name not in first.columns]
        kinds = [f"{word} {', '.join(names)}" for word, names in (("missing", missing), ("extra", extra)) if names]
        if kinds:
            found.append(f"{part.file}: {'; '.join(kinds)}.")
    if found:
        raise Fault("K409", f"Files opened together must have the same columns as the first one, {first.file}. {' '.join(found)}")


def build_table(file, grid, fmt=TR):
    """(Table, Schema, notices) of one file."""
    return join_parts([read_part(file, grid)], fmt)


def _code_column(raw, values, fmt):
    """`001, 002, 123` is a column of codes, not a mixed one (spec 6.2)."""
    filled = [v for v in values if v is not None]
    if not any(map(_is_digit_string, filled)) or not all(isinstance(v, Decimal) or _is_digit_string(v) for v in filled):
        return values
    return [value if not isinstance(value, Decimal) else cell.strip() if isinstance(cell, str) else canonical(value, fmt)
            for cell, value in zip(raw, values)]


def _schema(columns, places, fmt):
    types, examples = {}, {}
    for name, values in columns.items():
        first = {}
        for place, value in zip(places, values):
            if value is not None:
                first.setdefault(kind_of(value).value, (place, value))
        types[name] = EMPTY if not first else next(iter(first)) if len(first) == 1 else MIXED
        if len(first) > 1:
            examples[name] = ", ".join(f"{place}: {TYPE_NAMES[kind]} ({render(value, fmt)})"
                                       for kind, (place, value) in first.items())
    return Schema(types, True, examples)


def group_key(value):
    """Exact equality in type and value; keeps yes apart from 1."""
    return kind_of(value), value


def format_table(table, fmt=TR, limit=20):
    if not table.columns:
        return "(no columns)"
    cells = [[render(row.values[c], fmt).replace("\n", " ") for c in table.columns] for row in table.rows[:limit]]
    numeric = [any(isinstance(row.values[c], Decimal) for row in table.rows[:limit]) for c in table.columns]
    widths = [min(40, max(len(c), *(len(r[i]) for r in cells), 1)) for i, c in enumerate(table.columns)]

    def line(texts):
        parts = [(t if len(t) <= w else t[:w - 1] + "…") for t, w in zip(texts, widths)]
        return "  ".join(p.rjust(w) if n else p.ljust(w) for p, w, n in zip(parts, widths, numeric)).rstrip()

    out = [line(table.columns), "  ".join("-" * w for w in widths)] + [line(r) for r in cells]
    if len(table.rows) > limit:
        out.append(f"... {len(table.rows) - limit} more rows")
    if not table.rows:
        out.append("(no rows)")
    return "\n".join(out)
