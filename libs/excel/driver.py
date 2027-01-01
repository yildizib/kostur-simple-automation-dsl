"""`xlsx` driver (spec 18.2)."""
import io
import warnings
from datetime import date
from decimal import Decimal

import openpyxl
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from openpyxl.styles import Alignment

from kostur.drivers import Driver, DriverFault

CELL_LIMIT = 32767  # characters in one Excel cell


def _first_sheet(data, values):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")  # unsupported decorations, such as data validation
        return openpyxl.load_workbook(io.BytesIO(data), data_only=values).worksheets[0]


def read(source):
    data = source.read_bytes()
    try:
        values, formulas = _first_sheet(data, True), _first_sheet(data, False)
    except Exception as error:
        raise DriverFault("K404", f"{source.name} cannot be opened; it is not a valid .xlsx file, "
                                    "or it is protected by a password.") from error
    grid = []
    for row, written in zip(values.iter_rows(), formulas.iter_rows()):
        for cell, formula in zip(row, written):
            if cell.data_type == "e":
                raise DriverFault("K408", f"{source.name} has an Excel error in cell {cell.coordinate}: {cell.value}")
            # "str" without a value is a formula whose result is an empty text
            if formula.data_type == "f" and cell.value is None and cell.data_type != "str":
                raise DriverFault("K407", f"the formula in cell {cell.coordinate} of {source.name} has no result; "
                                          "open the file in Excel and save it.")
        grid.append((row[0].row, [cell.value for cell in row]))
    return grid


def write(target, columns, rows):
    book = openpyxl.Workbook()
    sheet = book.active
    for number, values in enumerate([columns] + rows, 1):
        for position, value in enumerate(values, 1):
            if value is not None:
                _fill(sheet.cell(number, position), value, target, columns[position - 1])
    out = io.BytesIO()
    book.save(out)
    target.write_bytes(out.getvalue())


def _fill(cell, value, target, column):
    if isinstance(value, Decimal):
        cell.value = value
    elif isinstance(value, date):
        cell.value = value
        cell.number_format = "DD.MM.YYYY"
    else:
        text = ILLEGAL_CHARACTERS_RE.sub("", target.text(value))
        if len(text) > CELL_LIMIT:
            raise DriverFault("K503", f"column '{column}', row {cell.row}: the text has {len(text)} characters; "
                                      f"one Excel cell holds at most {CELL_LIMIT} characters.")
        cell.value = text
        cell.data_type = "s"  # never a formula, even if it starts with "="
        if "\n" in text:
            cell.alignment = Alignment(wrap_text=True, vertical="top")


DRIVER = Driver("xlsx", read=read, write=write)
