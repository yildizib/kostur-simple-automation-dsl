"""E09-T06: `Keep highest`, `lowest`, `latest`, `earliest` and `first` (spec 11.16)."""
import random
from datetime import date, timedelta

import pytest

from kostur.explain import explain
from tests.memory import World, task

ROWS = ["row|who|amount|day|city|nothing", "1|A|10|01.01.2026|Van|", "2|A|30|05.01.2026|Van|", "3|B|20|02.01.2026|Bursa|",
        "4|A|20|03.01.2026|Van|", "5|B|50|01.01.2026|Van|", "6|C|5|09.01.2026|Van|"]
EMPTY = ["row|who|amount", "1|A|10", "2||99", "3|A|", "4|B|7"]
TIES = ["row|who|amount", "1|A|30", "2|A|10", "3|A|30", "4|B|5", "5|B|5", "6|B|5", "7|C|1"]


def kept(step, table=ROWS, libs=None, imports="mem"):
    """(the rows that stay, the notices)."""
    compiled, _, tables = World({"a.mem": table}, libs).compute(task(f"Open a.mem\n{step}", imports))
    return [int(row.values["row"]) for row in tables[-1].rows], [(d.code, d.message) for d in compiled.report.sorted()]


def refused(step, code, part):
    (fault,) = World({"a.mem": ROWS}).check(task(f"Open a.mem\n{step}", "mem")).report.sorted()
    assert fault.code == code and part in fault.message, fault.message


# C1

@pytest.mark.parametrize("step, rows", [
    ("Keep highest amount per who", [2, 5, 6]), ("Keep lowest amount per who", [1, 3, 6]), ("Keep latest day per who", [2, 3, 6]),
    ("Keep earliest day per who", [1, 5, 6]), ("Keep first per who", [1, 3, 6]), ("Keep first per who, city", [1, 3, 5, 6]),
    ("Keep highest amount", [5]), ("Keep highest [amount] per [who]", [2, 5, 6]),
    ("Sort by amount, highest first\nKeep first per who", [5, 2, 6])])
def test_e09_t06_c1_one_row_of_each_group_stays_in_the_order_of_the_table(step, rows):
    assert kept(step) == (rows, [])


def test_e09_t06_c1_the_rows_keep_all_their_columns():
    columns, rows = World({"a.mem": ROWS}).table(task("Open a.mem\nKeep highest amount per who", "mem"))
    assert list(columns) == ROWS[0].split("|") and rows[0] == (2, "A", 30, date(2026, 1, 5), "Van", None)


def test_e09_t06_c1_a_column_with_such_a_name_still_has_conditions():
    table = ["row|highest|first|3 highest", "1|5|yes|a", "2|9|no|b"]
    assert kept("Keep highest over 6", table)[0] == [2]
    assert kept("Keep first is yes", table)[0] == [1]
    assert kept("Keep 3 highest is b", table)[0] == [2]


def test_e09_t06_c1_a_library_chooses_with_its_parameters():
    libs = {"own": "Library own\n\nStep     Top\n  value   column\n  group   column\nDo\n  Keep   highest value per group\n"}
    step = "Top\n  value  amount\n  group  who"
    assert kept(step, libs=libs, imports="mem, own") == ([2, 5, 6], [])
    rows, ((code, message),) = kept(step, EMPTY, libs, "mem, own")
    assert rows == [1, 4] and code == "B08" and message.endswith("a.mem rows 3, 4.")


# C2

@pytest.mark.parametrize("step, rows", [
    ("Keep 2 highest amount", [2, 5]), ("Keep 2 highest amount per who", [2, 3, 4, 5, 6]),
    ("Keep 2 lowest amount per who", [1, 3, 4, 5, 6]),
    ("Keep 1 latest day per who", [2, 3, 6]), ("Keep 3 earliest day", [1, 3, 5]), ("Keep 100 highest amount", [1, 2, 3, 4, 5, 6])])
def test_e09_t06_c2_several_rows(step, rows):
    assert kept(step) == (rows, [])


def test_e09_t06_c2_random_tables_agree_with_a_plain_calculation():
    rng = random.Random(6)
    for _ in range(150):
        day = date(2026, 1, 1)
        data = [(i, rng.choice("ABC"), rng.randrange(8), day + timedelta(days=rng.randrange(8))) for i in range(1, rng.randrange(2, 20))]
        table = ["row|who|amount|day", *(f"{i}|{w}|{a}|{d:%d.%m.%Y}" for i, w, a, d in data)]
        word, per, count = rng.choice(["highest", "lowest", "latest", "earliest"]), rng.random() < 0.7, rng.randrange(1, 5)
        name, at = ("amount", 2) if word in ("highest", "lowest") else ("day", 3)
        beats = (lambda a, b: a > b) if word in ("highest", "latest") else (lambda a, b: a < b)
        expected, tie = [], False
        for row in data:
            rivals = [r for r in data if not per or r[1] == row[1]]
            better = sum(beats(r[at], row[at]) or (r[at] == row[at] and r[0] < row[0]) for r in rivals)
            if better < count:
                expected.append(row[0])
            else:
                tie = tie or sum(beats(r[at], row[at]) for r in rivals) < count
        rows, notices = kept(f"Keep {count} {word} {name}{' per who' if per else ''}", table)
        assert rows == expected and [code for code, _ in notices] == ["B10"] * tie


# C3

def test_e09_t06_c3_on_a_tie_the_upper_row_is_taken_and_told():
    said = "'amount' is the same in several rows, so the rows higher in the table were taken. "
    assert kept("Keep highest amount per who", TIES) == (
        [1, 4, 7], [("B10", said + "Taken: a.mem rows 2, 5. Not taken: a.mem rows 4, 6, 7.")])
    assert kept("Keep 2 highest amount per who", TIES) == (
        [1, 3, 4, 5, 7], [("B10", said + "Taken: a.mem rows 5, 6. Not taken: a.mem row 7.")])


def test_e09_t06_c3_rows_removed_by_first_are_no_tie():
    assert kept("Keep first per who", TIES) == ([1, 4, 7], [])


# C4

@pytest.mark.parametrize("step, rows, message", [
    ("Keep highest amount per who", [1, 4], "2 rows were left out because 'amount' or 'who' is empty: a.mem rows 3, 4. "
     "If that is right, write this line first: Keep amount is not empty and who is not empty"),
    ("Keep 9 lowest amount", [1, 2, 4],
     "1 row was left out because 'amount' is empty: a.mem row 4. If that is right, write this line first: Keep amount is not empty"),
    ("Keep first per who", [1, 4],
     "1 row was left out because 'who' is empty: a.mem row 3. If that is right, write this line first: Keep who is not empty")])
def test_e09_t06_c4_rows_without_a_value_or_a_group_are_named(step, rows, message):
    assert kept(step, EMPTY) == (rows, [("B08", message)])
    first = message.split("first: ")[1]
    assert kept(f"{first}\n{step}", EMPTY) == (rows, [])


def test_e09_t06_c4_a_column_without_any_value_leaves_no_row():
    rows, notices = kept("Keep highest nothing")
    assert rows == [] and [code for code, _ in notices] == ["B08"]


# C5

@pytest.mark.parametrize("step, code, part", [
    ("Keep highest day per who", "K303", "write 'latest' instead of 'highest'"),
    ("Keep lowest day", "K303", "write 'earliest' instead of 'lowest'"),
    ("Keep latest amount", "K303", "write 'highest' instead of 'latest'"), ("Keep 2 earliest amount", "K303", "write 'lowest' instead"),
    ("Keep highest city", "K303", "only on a number column"), ("Keep latest city", "K303", "only on a date column"),
    ("Keep newest day per who", "K203", "Keep latest day per who"), ("Keep top 3 amount", "K203", "Keep 3 highest amount"),
    ("Keep 3 largest amount", "K203", "Keep 3 highest amount"), ("Keep highest 3 amount per who", "K203", "Keep 3 highest amount per who"),
    ("Keep highest amount by who", "K203", "Keep highest amount per who"), ("Keep first by who", "K203", "Keep first per who"),
    ("Keep 3 first per who", "K203", "Keep first per <column>"), ("Keep first", "K203", "Keep first per <column>"),
    ("Keep highest per who", "K203", "Keep highest <column> per <column>"), ("Keep 0 highest amount", "K203", "1 or more"),
    ("Keep highest amount over 5 per who", "K203", "a Keep line of its own"), ("Remove lowest amount per who", "K203", "only after Keep"),
    ("Keep highest amount per amount", "K308", "'amount'"), ("Keep first per who, who", "K308", "'who'"),
    ("Keep highest amount per whom", "K301", "'who'"), ("Keep highest amout", "K301", "'amount'")])
def test_e09_t06_c5_a_wrong_line_is_refused_with_the_right_word(step, code, part):
    refused(step, code, part)


@pytest.mark.parametrize("step, sentence", [
    ("Keep highest amount per who", "Only the row with the highest 'amount' of each who remains."),
    ("Keep 3 latest day", "Only the 3 rows with the latest 'day' remain."),
    ("Keep first per who, city", "Only the first row of each who, city remains.")])
def test_e09_t06_every_form_is_explained(step, sentence):
    program = World({"a.mem": ROWS}).check(task(f"Open a.mem\n{step}", "mem")).program
    assert sentence in explain(program, date(2026, 12, 31))
