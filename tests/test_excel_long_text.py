"""Long and multi-line text in an Excel file (spec 18.2)."""
import io

import openpyxl
import pytest

from kostur.drivers import Source, Target
from kostur.env import MemoryEnvironment
from kostur.errors import Fault
from kostur.values import canonical
from kostur_libs.excel import driver as workbook

LIMIT = 32767


def write(rows, env=None):
    env = env or MemoryEnvironment()
    workbook.write(Target("b.xlsx", env, canonical), ["a", "Kalem"], rows)
    return env


def test_e02_t05_c1_a_text_at_the_limit_is_written_whole():
    env = write([["x", "y" * LIMIT]])
    sheet = openpyxl.load_workbook(io.BytesIO(env.files["b.xlsx"])).active
    assert sheet["B2"].value == "y" * LIMIT


def test_e02_t05_c1_a_longer_text_stops_the_task_and_names_column_and_row():
    with pytest.raises(Fault) as fault:
        write([["x", "short"], ["z", "y" * (LIMIT + 1)]])
    assert "'Kalem' sütunu, 3. satır" in fault.value.message
    assert str(LIMIT + 1) in fault.value.message


def test_e02_t05_c1_no_file_is_written_when_one_text_is_too_long():
    env = MemoryEnvironment({"b.xlsx": b"old"})
    with pytest.raises(Fault):
        write([["x", "short"], ["z", "y" * (LIMIT + 1)]], env)
    assert env.files["b.xlsx"] == b"old"


def test_e02_t05_c2_a_cell_with_line_breaks_wraps_and_reads_back_unchanged():
    text = "F-201 - 100 TL\nF-202 - 200 TL\nF-203 - 300 TL"
    env = write([["x", text]])
    sheet = openpyxl.load_workbook(io.BytesIO(env.files["b.xlsx"])).active
    assert sheet["B2"].alignment.wrap_text is True
    assert sheet["A2"].alignment.wrap_text is not True
    assert workbook.read(Source("b.xlsx", env))[1][1] == ["x", text]
