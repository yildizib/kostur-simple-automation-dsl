"""What a library step leaves and what it may not name (E10-T07, spec 10.2, 16.5)."""
from decimal import Decimal as D

import pytest

from kostur import cli
from tests.memory import World, task
from tests.test_names_in_libraries import alone, library

ROWS = ["who|debt|day|both", "A|5|1.12.2026|x", "B|6|2.12.2026|y", "A|7|3.1.2027|z"]
OWN = library("Add both: debt * 2\nKeep both over 10\nAdd out: both + 1", "debt column,out new column")


def world(**libs):
    return World({"a.mem": ROWS}, libs)


def steps(body, imports="mem, l"):
    return task(f"Open a.mem\n{body}\nShow", imports)  # the table after `Show` is the one that left the step


def text(rows):
    return [tuple(str(value) for value in row) for row in rows]


# C1: what the library makes for itself

def test_e10_t07_c1_only_the_columns_named_by_the_task_leave_the_step():
    plain = World({"a.mem": [row.rsplit("|", 1)[0] for row in ROWS]}, {"l": OWN})
    columns, rows = plain.table(steps("S\n  debt debt\n  out out"))
    assert columns == ("who", "debt", "day", "out")
    assert [(row[1], row[3]) for row in rows] == [(D(6), D(13)), (D(7), D(15))]
    error, = plain.check(steps("S\n  debt debt\n  out out\nSort by both")).report.errors
    assert error.code == "K301" and "'both'" in error.message and "who, debt, day, out" in error.message


def test_e10_t07_c1_the_same_step_twice():
    columns, rows = world(l=OWN).table(steps("S\n  debt debt\n  out one\nS\n  debt one\n  out two"))
    assert columns == ("who", "debt", "day", "both", "one", "two")
    assert [row[-2:] for row in rows] == [(D(13), D(27)), (D(15), D(31))]


@pytest.mark.parametrize("body, left", [
    ('Choose m\n  "x" when debt over 5\n  "y" otherwise', ("who", "debt", "day", "both")),
    ("Summarize by who\n  count as n\n  total debt as sum", ("who",)),
    ("Total debt by who as sum", ("who",)),
    ("Count by who as n", ("who",)),
    ("Add m: year of day\nFill m with \"x\"\nKeep m is not empty\nSort by m", ("who", "debt", "day", "both")),
    ("Add m: day + 3 days\nAdd n: m - day\nKeep highest n per who", ("who", "debt", "day", "both")),
    ("Add m: who\nAdd n: \"{m}!\"\nJoin n by m", ()),
])
def test_e10_t07_c1_every_verb_that_makes_a_column(body, left):
    own = library(body, "who column,debt column,day column")
    assert alone(own) == []
    columns, rows = world(l=own).table(steps("S\n  who who\n  debt debt\n  day day"))
    assert columns == left and rows


def test_e10_t07_c1_a_step_inside_a_step_leaves_only_what_the_outer_one_named():
    inner = library("Add tmp: debt * 2\nAdd out: tmp * 1", "debt column,out new column", "Inner", "low")
    outer = library("Add tmp: debt + 1\nInner\n  debt tmp\n  out mine\nAdd out: mine + tmp", "debt column,out new column", imports="low")
    columns, rows = world(l=outer, low=inner).table(steps("S\n  debt debt\n  out tmp"))
    assert columns == ("who", "debt", "day", "both", "tmp") and [row[-1] for row in rows] == [D(18), D(21), D(24)]


# C2: columns of the task

def test_e10_t07_c2_a_column_of_the_task_with_the_same_name_stays_as_it_is():
    columns, rows = world(l=OWN).table(steps("S\n  debt debt\n  out out"))
    assert columns == ("who", "debt", "day", "both", "out")
    assert text(rows) == [("B", "6", "2026-12-02", "y", "13"), ("A", "7", "2027-01-03", "z", "15")]


def test_e10_t07_c2_the_given_column_may_have_the_name_of_an_inner_one():
    table = World({"a.mem": ["both|n", "3|a", "8|b"]}, {"l": OWN})
    columns, rows = table.table(steps("S\n  debt both\n  out out"))
    assert columns == ("both", "n", "out") and text(rows) == [("8", "b", "17")]


@pytest.mark.parametrize("body, given", [("Keep kind is open", "kind"), ("Keep kind is any of open, closed", "kind"),
                                         ("Add m: kind + 30 days\nKeep m is not empty", "day"), ("Keep kind contains open", "kind")])
def test_e10_t07_c2_a_word_of_the_library_never_means_a_column_of_the_task(body, given):
    rows = ["kind|day|open|30 days", "open|1.12.2026|x|1", "closed|2.12.2026|y|2"]
    made = World({"a.mem": rows}, {"l": library(body, "kind column")})
    assert made.check(steps(f"S\n  kind {given}")).ok


def test_e10_t07_c2_a_word_that_is_a_column_of_the_library_itself_is_still_unclear():
    found = alone(library("Add open: 1\nKeep kind is open", "kind column"))
    assert [code for _, code, _ in found] == ["K315"]


def test_e10_t07_c2_the_screen_shows_the_names_as_they_are_written(tmp_path, capsys):
    (tmp_path / "lib").mkdir()
    (tmp_path / "lib/l.lib").write_text(OWN, "utf-8")
    (tmp_path / "a.csv").write_text("debt;both\n5;x\n6;y\n", "utf-8")
    (tmp_path / "t.task").write_text("T\nImport l\nUse a.csv, c.csv as output\nDo\n  Open a.csv\n  S\n    debt debt\n    out out\n"
                                     "  Save as c.csv\n", "utf-8")
    for command in ("explain", "try", "run"):
        assert cli.main([command, str(tmp_path / "t.task")]) == 0
    assert "The column 'both' is added: debt * 2." in capsys.readouterr().out
    assert (tmp_path / "c.csv").read_text("utf-8-sig").splitlines() == ["debt;both;out", "6;y;13"]


# C3: files

@pytest.mark.parametrize("body, advice", [
    ("Open a.mem", "'Open a.mem' in the task, before"), ("Open a.mem, b.mem", "'Open a.mem, b.mem' in the task, before"),
    ("Open every .mem in box", "'Open every .mem in box' in the task, before"),
    ("Match with a.mem by who", "'Match with a.mem' in the task, before"), ("Save as c.mem", "'Save as c.mem' in the task, after")])
def test_e10_t07_c3_a_library_names_no_file(body, advice):
    own = library(f"{body}\nShow", "who column")
    (_, code, message), = alone(own)
    assert code == "K612" and advice in message
    found = world(l=own).check(task("Open a.mem\nS\n  who who\nS\n  who who", "mem, l", "a.mem, b.mem, c.mem")).report.errors
    assert [(d.line, d.code, d.where) for d in found] == [(6, "K612", "l.lib, line 6")]


def test_e10_t07_c3_a_table_that_the_library_named_can_be_opened_and_matched():
    own = library("Call it all\nTotal debt by who as sum\nCall it sums\nOpen all\nMatch with sums by who\nAdd out: debt / sum * 12",
                  "who column,debt column,out new column")
    assert alone(own) == []
    columns, rows = world(l=own).table(steps("S\n  who who\n  debt debt\n  out part"))
    assert columns == ("who", "debt", "day", "both", "part") and [row[-1] for row in rows] == [D(5), D(12), D(7)]


# C4: the first step

@pytest.mark.parametrize("call, imports", [("S\n  debt debt\n  out out", "mem, l"), ("Double\n  from debt\n  into x", "mem, calc")])
def test_e10_t07_c4_a_library_step_is_never_the_first(call, imports):
    found = World({"a.mem": ROWS}, {"l": OWN}).check(task(f"{call}\nOpen a.mem", imports)).report.errors
    error = next(d for d in found if d.code == "K204")
    assert error.line == 5 and "Write first: Open <file>" in error.message and call.split("\n")[0] in error.message


def test_e10_t07_c4_after_open_the_step_may_come():
    assert world(l=OWN).check(steps("S\n  debt debt\n  out out")).ok
