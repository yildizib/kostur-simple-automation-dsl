"""E10-T04: several files are opened as one table (spec 7.5)."""
import json
from datetime import date
from decimal import Decimal as D

import pytest

from kostur import cli
from kostur.compiler import Host, compile_task, compute_task
from kostur.env import MemoryEnvironment
from kostur_libs import LIBRARIES
from tests.memory import World, task
from tests.test_std import DRIVERS, book

A = ["name|amount", "Ali|1", "Can|2"]
B = ["name|amount", "Zed|30"]


def world(**tables):
    return World({name.replace("_", "."): rows for name, rows in tables.items()})


def run(made, steps, **options):
    """(columns, rows, notices) of the last table."""
    compiled = made.check(task(steps, **options))
    assert not compiled.report.errors, compiled.report.errors
    tables = []
    assert compute_task(compiled, made.host, lambda depth, step, before, after: tables.append(after)) is not None
    return tables[-1].columns, [tuple(row.values.values()) for row in tables[-1].rows], compiled.report.sorted()


def error(made, steps, **options):
    (found,) = made.check(task(steps, **options)).report.errors
    return found.code, found.message


def test_e10_t04_c1_the_rows_stand_one_below_the_other_in_the_order_written():
    made = world(a_mem=A, b_mem=B)
    assert run(made, "Open a.mem, b.mem")[:2] == (("name", "amount"), [("Ali", 1), ("Can", 2), ("Zed", 30)])
    assert run(made, "Open b.mem, a.mem")[1] == [("Zed", 30), ("Ali", 1), ("Can", 2)]
    assert sorted(set(made.reads)) == ["a.mem", "b.mem"]


def test_e10_t04_c1_files_of_different_types():
    data = {"a.csv": b"name;amount;day\nAli;1.250,50;02.01.2026\n",
            "b.xlsx": book(["Report of Denver"], [], ["day", "name", "amount"], [date(2026, 1, 3), "Can", 7])}
    where = Host(MemoryEnvironment(data), DRIVERS, LIBRARIES)
    compiled = compile_task(b"T\nUse a.csv, b.xlsx\nDo\n  Open a.csv, b.xlsx\n  Show\n", where)
    assert not compiled.report.errors
    tables = []
    compute_task(compiled, where, lambda depth, step, before, after: tables.append(after))
    assert [tuple(row.values.values()) for row in tables[-1].rows] == [
        ("Ali", D("1250.50"), date(2026, 1, 2)), ("Can", 7, date(2026, 1, 3))]


def test_e10_t04_c1_all_files_decide_the_type_of_a_column():
    made = world(a_mem=["code|x", "001|"], b_mem=["code|x", "123|5"])
    assert run(made, "Open a.mem, b.mem")[1] == [("001", None), ("123", 5)]
    assert run(made, "Open b.mem")[1] == [(123, 5)]
    assert run(made, "Open a.mem, b.mem\nTotal x by code as t")[1] == [("001", 0), ("123", 5)]


def test_e10_t04_c1_a_file_is_read_once_also_when_it_is_opened_alone():
    made = world(a_mem=A, b_mem=B)
    run(made, "Open a.mem, b.mem\nCall it all\nOpen a.mem\nOpen b.mem, a.mem\nOpen all")
    assert sorted(made.reads) == ["a.mem", "b.mem"]


def test_e10_t04_c1_a_file_without_rows_is_no_error():
    assert run(world(a_mem=["name|amount"], b_mem=B), "Open a.mem, b.mem")[1] == [("Zed", 30)]


def test_e10_t04_c2_another_order_of_the_columns_is_accepted():
    made = world(a_mem=A, b_mem=["amount|name", "30|Zed"])
    assert run(made, "Open a.mem, b.mem")[:2] == (("name", "amount"), [("Ali", 1), ("Can", 2), ("Zed", 30)])


def test_e10_t04_c2_other_columns_are_refused_file_by_file():
    made = world(a_mem=A, b_mem=["name|Amount|phone", "Zed|30|1"], c_mem=A, d_mem=["name", "Eve"])
    assert error(made, "Open a.mem, b.mem, c.mem, d.mem") == (
        "K409", "Files opened together must have the same columns as the first one, a.mem. "
                "b.mem: missing 'amount'; extra 'Amount', 'phone'. d.mem: missing 'amount'.")


def test_e10_t04_c2_nothing_is_written_when_they_differ(tmp_path, capsys):
    (tmp_path / "a.csv").write_text("name;amount\nAli;1\n", "utf-8")
    (tmp_path / "b.csv").write_text("name;total\nCan;1\n", "utf-8")
    (tmp_path / "t.task").write_text("T\nUse a.csv, b.csv, c.csv as output\nDo\n  Open a.csv, b.csv\n  Save as c.csv\n", "utf-8")
    assert cli.main(["run", str(tmp_path / "t.task")]) == 1
    assert "b.csv: missing 'amount'; extra 'total'." in capsys.readouterr().err
    assert not (tmp_path / "c.csv").exists()


def test_e10_t04_c3_the_name_of_the_file_without_folder_and_extension():
    made = World({"in/izmir.mem": A, "2026.01.mem": B})
    columns, rows, _ = run(made, "Open in/izmir.mem, 2026.01.mem, file name as branch", use="in/izmir.mem, 2026.01.mem")
    assert columns == ("name", "amount", "branch")
    assert rows == [("Ali", 1, "izmir"), ("Can", 2, "izmir"), ("Zed", 30, "2026.01")]


def test_e10_t04_c3_the_column_is_text_and_works_in_the_next_steps():
    made = world(a_mem=A, b_mem=B)
    assert run(made, "Open a.mem, b.mem, file name as [File at]\nKeep [File at] is not b\nTotal amount by [File at] as t")[1] == [("a", 3)]
    assert run(world(a_mem=A), "Open a.mem, file name as f")[1] == [("Ali", 1, "a"), ("Can", 2, "a")]
    assert error(made, "Open a.mem, b.mem, file name as f\nKeep f over 1")[0] == "K303"
    assert run(World({"2026.mem": A}), "Open 2026.mem, file name as year\nKeep year contains 2026")[1][0] == ("Ali", 1, "2026")


def test_e10_t04_c3_an_existing_column_is_refused():
    assert error(world(a_mem=A, b_mem=B), "Open a.mem, b.mem, file name as name")[0] == "K307"


def test_e10_t04_c3_two_files_with_the_same_name_are_told():
    made = World({"x/may.mem": A, "y/may.mem": B})
    notices = run(made, "Open x/may.mem, y/may.mem, file name as m", use="x/may.mem, y/may.mem")[2]
    assert [(d.code, d.message) for d in notices] == [
        ("B12", "'m' is 'may' for the rows of x/may.mem and y/may.mem; they cannot be told apart.")]


@pytest.mark.parametrize("line", ["Open file name as f", "Open a.mem, file name", "Open a.mem, file name as",
                                  "Open a.mem, file name as f, b.mem", "Open a.mem,", "Open a.mem, all",
                                  "Open all, file name as f", "Open a.mem, b.mem as f"])
def test_e10_t04_c3_other_spellings_are_refused(line):
    codes = world(a_mem=A, b_mem=B).codes(task(line, use="a.mem, b.mem"))
    assert set(codes) & {"K203", "K107"}, codes


def test_e10_t04_c4_mixed_types_name_the_file_and_the_row():
    made = world(a_mem=["title", "name|amount", "Ali|1"], b_mem=["name|amount", "Can|2", "Zed|many"])
    code, message = error(made, "Open a.mem, b.mem\nTotal amount by name as t")
    assert code == "K304" and "a.mem row 3: number (1)" in message and "b.mem row 3: text (many)" in message


def test_e10_t04_c4_notices_and_errors_name_the_file_and_the_row():
    made = world(a_mem=A + ["|4"], b_mem=B + ["Eve|", "Oya|"])
    (notice,) = run(made, "Open a.mem, b.mem\nKeep amount over 0")[2]
    assert notice.code == "B08" and "b.mem rows 3, 4." in notice.message
    made = world(a_mem=A, b_mem=B + ["Ali|3"], c_mem=["name|z", "Ali|1"])
    compiled = made.check(task("Open c.mem\nMatch with all by name", use="a.mem, b.mem, c.mem")
                          .replace("Open c.mem", "Open a.mem, b.mem\n  Call it all\n  Open c.mem"))
    assert not compiled.report.errors and compute_task(compiled, made.host) is None
    (found,) = compiled.report.errors
    assert found.code == "K502" and "a.mem row 2, b.mem row 3" in found.message


@pytest.mark.parametrize("broken, code", [(None, "K403"), (b"{", "K404"), (b"[]", "K405"), (b"[[1]]", "K405"), (b'[["x", "x"]]', "K406")])
def test_e10_t04_c4_a_file_that_cannot_be_read_is_named(broken, code):
    made = world(a_mem=A)
    if broken:
        made.env.files["b.mem"] = broken
    found, message = error(made, "Open a.mem, b.mem")
    assert found == code and "b.mem" in message and "a.mem" not in message


def test_e10_t04_c4_a_column_without_a_header_names_its_file():
    made = world(a_mem=A, b_mem=["name|amount", ["Zed", 30, 5]])
    (notice,) = run(made, "Open a.mem, b.mem")[2]
    assert (notice.code, notice.message) == ("B07", "b.mem: column 3 has no header and was not read.")


def test_e10_t04_c4_an_unreadable_encoding_names_the_file():
    where = Host(MemoryEnvironment({"a.csv": b"n\n1\n", "b.csv": b"n\n\x81\x8d\n"}), DRIVERS, LIBRARIES)
    (found,) = compile_task(b"T\nUse a.csv, b.csv\nDo\n  Open a.csv, b.csv\n  Show\n", where).report.errors
    assert found.code == "K404" and "b.csv" in found.message


def test_e10_t04_c4_debug_follows_a_row_of_the_second_file(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr("builtins.input", lambda *_: "")
    (tmp_path / "a.csv").write_text("name;amount\nAli;1\n", "utf-8")
    (tmp_path / "b.csv").write_text("name;amount\nCan;2\n", "utf-8")
    (tmp_path / "t.task").write_text("T\nUse a.csv, b.csv\nDo\n  Open a.csv, b.csv\n  Keep amount over 1\n  Show\n", "utf-8")
    assert cli.main(["debug", str(tmp_path / "t.task"), "--watch", "Can"]) == 0
    assert "Followed b.csv row 2: still there" in capsys.readouterr().out


def test_e10_t04_c5_the_same_file_twice_is_refused():
    made = world(a_mem=A, b_mem=B)
    assert error(made, "Open a.mem, b.mem, a.mem") == (
        "K317", "a.mem is written twice in this step, so its rows would count twice. Write it once.")
    assert made.codes(task("Open a.mem, A.MEM", use="a.mem, A.MEM")) == ["K317"] or made.env.identity("a") != made.env.identity("A")
    assert made.codes(task("Open a.mem, b.mem\nOpen a.mem")) == []


def test_every_file_needs_its_permission_and_role():
    made = world(a_mem=A, b_mem=B)
    assert error(made, "Open a.mem, b.mem", use="a.mem") == ("K310", "b.mem is not allowed; add b.mem to the Use line.")
    assert error(made, "Open a.mem, b.mem", use="a.mem, b.mem as output")[0] == "K316"
    assert error(made, "Open a.mem, b.mem\nSave as b.mem")[0] == "K312"
    assert "K401" in made.codes(task("Open a.mem, b.zzz", use="a.mem, b.zzz"))
    assert json.loads(made.env.files["b.mem"])[1] == ["Zed", "30"]
