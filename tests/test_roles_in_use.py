"""E10-T01: the role of a file in `Use`, and a `Use` line that goes on (spec 2, 4, 10.2)."""
from datetime import date

import pytest

from kostur.explain import explain
from kostur.parser import parse_task
from tests.memory import World, task

TABLES = {"a.mem": ["k|v", "1|2"], "b.mem": ["k|w", "1|3"]}
STEPS = "Open a.mem\nMatch with b.mem by k\nSave as out.mem"


def checked(use, steps=STEPS):
    return [(d.line, d.code, d.message) for d in World(TABLES).check(task(steps, use=use)).report.sorted()]


def uses(lines):
    parsed, found = parse_task("Title\n" + lines + "\nDo\n  Show\n")
    return [(u.name, u.role, u.line) for u in parsed.uses], [(d.line, d.code, d.message) for d in found]


# C1

@pytest.mark.parametrize("use", ["a.mem, b.mem, out.mem", "a.mem as input, b.mem, out.mem", "a.mem, b.mem, out.mem as output",
                                 "a.mem as input, b.mem as input, out.mem as output", "[a.mem] as input, b.mem, [out.mem]  as  output"])
def test_e10_t01_c1_none_some_or_all_files_have_a_role(use):
    assert checked(use) == []


def test_e10_t01_c1_the_role_is_in_the_tree_also_with_turkish_names():
    assert uses("Use  müşteri listesi.xlsx as input, [satış as özet.xlsx] as output, Email") == (
        [("müşteri listesi.xlsx", "input", 2), ("satış as özet.xlsx", "output", 2), ("Email", None, 2)], [])


@pytest.mark.parametrize("entry, part", [
    ("a.mem as source", "<file> as input, <file> as output or <file> as output replacing old"),
    ("a.mem as Input", "<file> as input"), ("a.mem as", "<file> as input"),
    ("as input", "<file> as input"), ("sales as of May.mem", "in square brackets"), ("Email as output", "write only Email")])
def test_e10_t01_c1_another_role_is_refused_with_the_right_spelling(entry, part):
    found, faults = uses(f"Use  {entry}")
    assert found == [] and [f[:2] for f in faults] == [(2, "K203")] and part in faults[0][2]


# C2

def test_e10_t01_c2_an_input_that_is_saved_is_refused_at_the_step():
    (line, code, message), = checked("a.mem, b.mem, out.mem as input")
    assert (line, code) == (7, "K316") and "out.mem is written here, but the Use line 3 says 'as input'" in message


@pytest.mark.parametrize("use, line", [("a.mem as output, b.mem, out.mem", 5), ("a.mem, b.mem as output, out.mem", 6)])
def test_e10_t01_c2_an_output_that_is_opened_or_matched_is_refused_at_the_step(use, line):
    (at, code, message), = checked(use)
    assert (at, code) == (line, "K316") and "is opened here, but the Use line 3 says 'as output'" in message


def test_e10_t01_c2_a_file_has_one_role():
    assert [f[:2] for f in checked("a.mem as input, b.mem, out.mem as output, out.mem as input")] == [(3, "K316")]


def test_e10_t01_c2_the_line_of_the_entry_is_named_when_use_goes_on():
    text = task(STEPS, use="a.mem,\n  b.mem,\n  out.mem as input")
    (diagnostic,) = World(TABLES).check(text).report.sorted()
    assert diagnostic.line == 9 and "the Use line 5 says" in diagnostic.message


# C3

def test_e10_t01_c3_a_line_that_ends_with_a_comma_goes_on():
    assert uses("Use  a.mem as input,\n\n  # the result\n  b.mem,  \n\tc.mem as output, Email") == (
        [("a.mem", "input", 2), ("b.mem", None, 5), ("c.mem", "output", 6), ("Email", None, 6)], [])


@pytest.mark.parametrize("lines", ["Use  a.mem,", "Use  a.mem,\n", "Use  a.mem,\n  Do"])
def test_e10_t01_c3_a_comma_with_nothing_after_it_is_refused(lines):
    faults = uses(lines)[1]
    assert faults[0][:2] == (2, "K104") and "ends with a comma, but nothing follows" in faults[0][2]


def test_e10_t01_c3_the_last_comma_of_a_line_that_went_on_is_refused_there():
    assert [f[:2] for f in uses("Use  a.mem,\n  b.mem,")[1]] == [(3, "K104")]


def test_e10_t01_c3_an_indented_line_without_a_comma_before_it_is_refused_with_advice():
    found, faults = uses("Use  a.mem\n  b.mem")
    assert found == [("a.mem", None, 2)]
    assert faults[0][:2] == (3, "K104") and "put a comma at the end of the line before" in faults[0][2]


def test_e10_t01_c3_an_empty_entry_is_refused_and_no_other_section_goes_on():
    assert [f[:2] for f in uses("Use  a.mem,,\n  b.mem")[1]] == [(2, "K107")]
    assert [f[1] for f in uses("Import  mem,\n  other\nUse  a.mem")[1]] == ["K107", "K104"]


# C4

def told(use, steps=STEPS):
    return explain(World(TABLES).check(task(steps, use=use), with_data=False).program, date(2026, 12, 31)).splitlines()


@pytest.mark.parametrize("use, old", [
    ("a.mem, b.mem, out.mem", []),
    ("a.mem as input, b.mem as input, out.mem as output", ["An old file moves to the folder 'old': out.mem"])])
def test_e10_t01_c4_explain_says_what_is_read_and_what_is_written(use, old):
    lines = told(use)
    assert lines[2:5 + len(old)] == ["It may read: a.mem, b.mem", "It may write: out.mem", *old, ""]


def test_e10_t01_c4_explain_names_a_file_that_no_step_uses_and_a_task_without_use():
    assert "Not used by any step: c.mem" in told("a.mem, b.mem, out.mem, c.mem")
    assert "It may use no file and no sending." in told("", "Show")
