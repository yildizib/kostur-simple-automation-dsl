"""What a task wrote, in a form that two runs can be compared by."""
import openpyxl


def readable(path):
    """A written file as text, so that a difference can be read.

    An Excel file also holds the time at which it was written, so its bytes differ from run to run.
    """
    if path.suffix != ".xlsx":
        return path.read_bytes().decode("utf-8-sig").replace("\r\n", "\n")
    lines = []
    for sheet in openpyxl.load_workbook(path):
        lines.append(f"[{sheet.title}]")
        lines += [" | ".join(f"{c.value!r} ({c.number_format})" for c in row) for row in sheet.iter_rows()]
    return "\n".join(lines) + "\n"
