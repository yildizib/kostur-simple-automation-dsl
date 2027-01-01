"""E09-T04: notices about rows that an empty cell decided about (spec 8.5)."""
import random
import re

import pytest

from tests.memory import World, task

ROWS = ["row|amount|paid|city|state", "1|100|40|Van|no", "2|100||Van|", "3|100|100||no", "4||5|Bursa|yes", "5|700||Bursa|no"]


def world(table=ROWS, libs=None):
    return World({"a.mem": table}, libs)


def noticed(steps, table=ROWS, libs=None, imports="mem"):
    """(rows that are left, [(code, message)])."""
    compiled, _, tables = world(table, libs).compute(task(f"Open a.mem\n{steps}", imports))
    return [str(row.values["row"]) for row in tables[-1].rows], [(d.code, d.message) for d in compiled.report.sorted()]


# C1

@pytest.mark.parametrize("step, left, message", [
    ("Keep state is no", ["1", "3", "5"],
     "1 row was left out because 'state' is empty: a.mem row 3. To keep such rows, write: Keep state is no or state is empty"),
    ("Keep paid under 50", ["1", "4"],
     "2 rows were left out because 'paid' is empty: a.mem rows 3, 6. To keep such rows, write: Keep paid under 50 or paid is empty"),
    ("Keep paid under amount", ["1"], "3 rows were left out because 'paid' or 'amount' is empty: a.mem rows 3, 5, 6. "
     "To keep such rows, write: Keep paid under amount or paid is empty or amount is empty"),
    ("Keep city is not Van", ["3", "4", "5"],
     "1 row stayed although 'city' is empty: a.mem row 4. To leave such rows out, write: Keep city is not Van and city is not empty"),
    ("Remove amount under 200", ["4", "5"],
     "1 row was not removed because 'amount' is empty: a.mem row 5. "
     "To remove such rows too, write: Remove amount under 200 or amount is empty"),
    ("Remove city is none of Van, Bursa", ["1", "2", "4", "5"],
     "1 row was removed because 'city' is empty: a.mem row 4. "
     "To keep such rows, write: Remove city is none of Van, Bursa and city is not empty"),
    ("Keep state is no and amount over 500", ["5"], None),
    ("Keep paid over 50 and (city is Van or city is Bursa)", [],
     "3 rows were left out because 'paid' or 'city' is empty: a.mem rows 3, 4, 6. To keep such rows, write: "
     "Keep (paid over 50 or paid is empty) and (city is Van or city is Bursa or city is empty)")])
def test_e09_t04_c1_keep_and_remove_name_the_rows_and_suggest_a_line(step, left, message):
    found, notices = noticed(step)
    assert found == left
    assert notices == ([("B08", message)] if message else [])


def test_e09_t04_c1_a_name_and_a_value_keep_their_brackets_and_quotes():
    table = ["row|Paid by|no", '1||x', '2|a "b"|x']
    _, notices = noticed('Keep [Paid by] is "a ""b"""', table)
    assert notices[0][1].endswith('write: Keep [Paid by] is "a ""b""" or [Paid by] is empty')


def test_e09_t04_c1_inside_a_library_the_rows_are_named_without_a_line():
    lib = "Library l\n\nStep S\n  which column\nDo\n  Keep which is no\n"
    _, notices = noticed("S\n  which state", libs={"l": lib}, imports="mem, l")
    assert notices == [("B08", "1 row was left out because 'state' is empty: a.mem row 3.")]


def _condition(draw, depth=0):
    if depth == 2 or draw.random() < .5:
        return draw.choice(["a is 1", "a is not 1", "b over 1", "b is none of 1, 2", "a under b", "a is not [b]", "c is x", "c contains x",
                            "c is empty", "b is not empty", "a is any of 2, 3"])
    parts = [_condition(draw, depth + 1) for _ in range(2)]
    return f" {draw.choice(['and', 'or'])} ".join(f"({p})" if re.search(" and | or ", p) else p for p in parts)


def test_e09_t04_c1_the_suggested_line_decides_the_other_way_for_just_the_named_rows():
    draw, tried = random.Random(4), 0
    cells = [(a, b, c) for a in ("", "1", "2") for b in ("", "1", "3") for c in ("", "x", "y")]
    table = ["row|a|b|c"] + [f"{n}|{'|'.join(row)}" for n, row in enumerate(cells, 1)]
    for _ in range(400):
        verb, condition = draw.choice(["Keep", "Remove"]), _condition(draw)
        step = f"{verb} {condition}"
        if not world(table).check(task(f"Open a.mem\n{step}")).ok:
            continue  # an `or` that every row meets
        left, notices = noticed(step, table)
        for _, message in notices:
            other = message.split("write: ")[1]
            named = int(message.split()[0])
            if not world(table).check(task(f"Open a.mem\n{other}")).ok:
                continue
            now, _ = noticed(other, table)
            assert len(set(now) ^ set(left)) >= named, (step, message)
            assert all("" in cells[int(row) - 1] for row in set(now) ^ set(left)), (step, other)
            tried += 1
    assert tried > 200


# C2

@pytest.mark.parametrize("step", [
    "Keep state is no or state is empty", "Keep state is no and state is not empty", "Keep state is empty", "Remove paid is not empty",
    "Remove city is Van or city is empty", "Keep amount is not empty\nKeep amount over 5", "Keep row over 1",
    'Choose x\n  "none" when paid is empty\n  "some" when paid over 50\n  "few" otherwise',
    'Choose x\n  "some" when paid over 50\n  "none" when paid is empty\n  "few" otherwise',
    'Choose x\n  "some" when paid is not empty and paid over 50\n  "few" otherwise'])
def test_e09_t04_c2_no_notice_when_the_task_says_what_happens(step):
    assert noticed(step)[1] == []


# C3

@pytest.mark.parametrize("cases, message", [
    ('"much" when paid over 50', "'x' was chosen for 2 rows although 'paid' is empty: a.mem rows 3, 6. To say what such rows get, "
     'write this line first: "..." when paid is empty'),
    ('"away" when city is not Van', "'x' was chosen for 1 row although 'city' is empty: a.mem row 4. To say what such rows get, "
     'write this line first: "..." when city is empty'),
    ('"short" when paid under amount\n  "van" when city is Van', "'x' was chosen for 4 rows although 'paid' or 'city' or 'amount' "
     'is empty: a.mem rows 3, 4, 5, 6. To say what such rows get, write this line first: '
     '"..." when paid is empty or city is empty or amount is empty')])
def test_e09_t04_c3_choose_names_the_rows_an_empty_cell_decided_about(cases, message):
    assert noticed(f'Choose x\n  {cases}\n  "rest" otherwise')[1] == [("B08", message)]


def test_e09_t04_c3_a_case_after_the_chosen_one_is_not_looked_at():
    assert noticed('Choose x\n  "all" when row over 0\n  "much" when paid over 50\n  "rest" otherwise')[1] == []


# C4

@pytest.mark.parametrize("step, message", [
    ("Add rest: amount - paid", "'rest' is empty in 3 rows because 'paid' or 'amount' is empty: a.mem rows 3, 5, 6."),
    ("Add twice: paid * 2", "'twice' is empty in 2 rows because 'paid' is empty: a.mem rows 3, 6."),
    ('Add text: "{row} in {city}"', "'text' is empty in 1 row because 'city' is empty: a.mem row 4."),
    ('Choose text\n  "{city}!" when row under 9\n  "-" otherwise', "'text' is empty in 1 row because 'city' is empty: a.mem row 4.")])
def test_e09_t04_c4_rows_that_could_not_be_calculated_are_named_with_the_column(step, message):
    assert noticed(step)[1] == [("B09", message)]


def test_e09_t04_c4_a_plain_copy_is_not_a_calculation():
    assert noticed("Add copy: paid")[1] == []


# C5

MANY = ["row|paid"] + [f"{n}|{'' if n % 2 else 'no'}" for n in range(1, 41)]


def test_e09_t04_c5_many_rows_are_shortened():
    (_, message), = noticed("Keep paid is no", MANY)[1]
    assert message.startswith("20 rows were left out because 'paid' is empty: a.mem rows 2, 4, 6, 8, 10 and 15 more.")


def test_e09_t04_c5_rows_that_were_put_together_are_shortened_too():
    table = ["city|amount|code"] + [f"{'Van' if n % 2 else ''}|1|{n}" for n in range(8)]
    compiled, _, _ = world(table).compute(task("Open a.mem\nCount by city as n\nKeep city is Van"))
    assert "a.mem row 2, a.mem row 4, a.mem row 6 and 1 more rows" in compiled.report.sorted()[0].message


def test_e09_t04_c5_prepare_keeps_the_notices_for_the_person_who_approves():
    found = world(MANY)
    waiting = found.prepare(task("Open a.mem\nKeep paid is no\nSave as out.mem", use="a.mem, out.mem"))
    assert any("20 rows were left out" in text and "[B08]" in text for text in waiting.notices)


def test_e09_t04_c5_try_and_run_show_the_notices(tmp_path, capsys, monkeypatch):
    from kostur import cli, env
    (tmp_path / "a.csv").write_text("\n".join(MANY).replace("|", ";"), "utf-8")
    (tmp_path / "t.task").write_text("T\n\nImport csv\nUse a.csv, b.csv\n\nDo\n  Open a.csv\n  Keep paid is no\n  Save as b.csv\n", "utf-8")
    monkeypatch.setattr(env.LocalEnvironment, "ask", lambda self, question: "y")
    for command in ("try", "run"):
        assert cli.main([command, str(tmp_path / "t.task")]) == 0
        assert "Line 8: 20 rows were left out because 'paid' is empty: a.csv rows 2, 4, 6, 8, 10 and 15 more." in capsys.readouterr().out
