"""What a task wrote, in a form that two runs can be compared by."""
import csv
import re
from decimal import Decimal

import openpyxl

LARGE, SHOWN = 200, 20  # a file with more rows is kept as its first rows, their number and the totals
NUMBER = re.compile(r"-?(0|[1-9]\d*)([.,]\d+)?")


def readable(path):
    """A written file as text, so that a difference can be read.

    An Excel file also holds the time at which it was written, so its bytes differ from run to run.
    """
    if path.suffix == ".xlsx":
        sheets = [(f"[{sheet.title}]\n", list(sheet.iter_rows())) for sheet in openpyxl.load_workbook(path)]
        return "".join(title + _shortened([" | ".join(f"{c.value!r} ({c.number_format})" for c in row) + "\n" for row in rows],
                                          [[c.value for c in row] for row in rows]) for title, rows in sheets)
    text = path.read_bytes().decode("utf-8-sig").replace("\r\n", "\n")
    if path.suffix != ".csv":
        return text
    lines = text.splitlines(keepends=True)
    return _shortened(lines, list(csv.reader(lines, delimiter=";" if ";" in lines[0] else ",")) if lines else [])


def _shortened(lines, rows):
    """All the lines, or for a large table the first ones and what shows a change in any of the others."""
    if len(rows) - 1 <= LARGE:
        return "".join(lines)
    totals = [f"total {name}: {total}\n" for name, *cells in zip(*rows, strict=True) if (total := _total(cells)) is not None]
    return "".join([*lines[:SHOWN + 1], f"... {len(rows) - 1} rows in all\n", *totals])


def _total(cells):
    """The sum of a column that holds only numbers and empty cells; None for any other column."""
    texts = [str(cell) for cell in cells if cell not in (None, "")]
    if not texts or not all(NUMBER.fullmatch(text) for text in texts):
        return None
    return sum(Decimal(text.replace(",", ".")) for text in texts)
