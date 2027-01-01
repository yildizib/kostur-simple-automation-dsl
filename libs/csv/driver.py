"""`csv` driver: separated text files (spec 18.1)."""
import csv
import io
from collections import Counter
from itertools import islice

from kostur.drivers import Driver, DriverFault


def decode(data, name="the file"):
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        try:
            return data.decode("cp1254")
        except UnicodeDecodeError:
            raise DriverFault("K404", f"the character encoding of {name} is not known; save it as UTF-8.") from None


def _records(text, separator):
    return csv.reader(io.StringIO(text, newline=""), delimiter=separator, strict=True)


def find_separator(text):
    best, most = ";", 0
    for separator in ";\t,":
        try:
            filled = (cells for cells in _records(text, separator) if any(cell.strip() for cell in cells))
            widths = [len(cells) for cells in islice(filled, 10)]
        except csv.Error:
            continue
        if not widths or (separator != ";" and widths[0] < 2):
            continue
        same = max(Counter(width for width in widths if width > 1).values(), default=0)
        if same > most:
            best, most = separator, same
    return best


def encode(rows, new=True, separator=";"):
    out = io.StringIO(newline="")
    csv.writer(out, delimiter=separator, lineterminator="\r\n").writerows(rows)
    return out.getvalue().encode("utf-8-sig" if new else "utf-8")


def read(source):
    text = decode(source.read_bytes(), source.name)
    reader = _records(text, find_separator(text))
    grid, start = [], 1
    try:
        for cells in reader:
            grid.append((start, cells))
            start = reader.line_num + 1
    except csv.Error as error:
        raise DriverFault("K404", f"{source.name} cannot be read after row {start}: {error}") from error
    return grid


def write(target, columns, rows):
    separator = ";" if target.decimal == "," else ","
    target.write_bytes(encode([columns] + [[target.text(value) for value in row] for row in rows], separator=separator))


DRIVER = Driver("csv", read=read, write=write)
