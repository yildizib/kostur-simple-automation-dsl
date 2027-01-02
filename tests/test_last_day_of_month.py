"""`last day of last month` and `last day of this month` (E14-T03)."""
import calendar
import random
from datetime import date, timedelta

import pytest

from kostur.compiler import compute_task
from kostur.drivers import Driver
from kostur.explain import explain
from kostur.trace import Trace
from kostur.values import parse_literal
from tests.memory import World, task
from tests.patterns import GUIDE, code_in, steps_in
from tests.spec_tables import ROOT

LAST, THIS = "last day of last month", "last day of this month"
DAYS = ["day|note|paid", "30.11.2026|a|", "1.12.2026|b|", "31.12.2026|c|"]
LIB = {"late": "Library late\n\nStep     Delay\n  due      column\n  closing  date\n  days     new column\nDo\n  Add days: closing - due\n"}


def world(today=date(2026, 12, 31), rows=DAYS):
    return World({"a.mem": rows}, libs=LIB, today=today)


def notes(step, **options):
    return [row[1] for row in world(**options).table(task(f"Open a.mem\n{step}"))[1]]


def errors(step, rows=DAYS):
    return [(d.code, d.message) for d in world(rows=rows).check(task(f"Open a.mem\n{step}")).report.sorted()]


def tried(host, text):
    """The lines that `try` prints."""
    lines = []
    compute_task(host.check(text), host.host, Trace(lines.append, host.env.today()))
    return "\n".join(lines)


def month_end(today, months_before):
    """Counted without the code of Koştur."""
    year, month = (today.year, today.month) if not months_before else (today.year - (today.month == 1), (today.month - 2) % 12 + 1)
    return date(year, month, calendar.monthrange(year, month)[1])


@pytest.mark.parametrize("condition, kept", [
    (f"Keep day is {LAST}", ["a"]), (f"Keep day is not {THIS}", ["a", "b"]), (f"Keep day before {THIS}", ["a", "b"]),
    (f"Keep day after {LAST}", ["b", "c"]),
    (f"Keep day from {LAST}", ["a", "b", "c"]), (f"Keep day until {LAST}", ["a"]), (f"Keep day is any of {LAST}, {THIS}", ["a", "c"]),
    (f"Keep day is none of {LAST}, 31.12.2026", ["b"]), (f"Remove day after {LAST} and day before {THIS}", ["a", "c"])])
def test_e14_t03_c1_it_is_a_day_in_every_condition(condition, kept):
    assert notes(condition) == kept


@pytest.mark.parametrize("step, value", [
    (f"Add r: {THIS} - day", [31, 30, 0]), (f"Add r: {LAST} - 30 days", [date(2026, 10, 31)] * 3), (f"Add r: {THIS} - {LAST}", [31] * 3),
    (f"Add r: {LAST}", [date(2026, 11, 30)] * 3), (f"Fill paid with {THIS}", [date(2026, 12, 31)] * 3),
    (f'Choose r\n  "old" when day until {LAST}\n  "new" otherwise', ["old", "new", "new"])])
def test_e14_t03_c1_it_is_a_day_in_a_calculation_and_in_fill_and_choose(step, value):
    assert [row[-1] for row in world().table(task(f"Open a.mem\n{step}"))[1]] == value


def test_e14_t03_c1_it_is_a_value_for_a_library_step():
    steps = f"Open a.mem\nDelay\n  due day\n  closing {LAST}\n  days r"
    _, rows = world().table(task(steps, imports="mem, late"))
    assert [row[-1] for row in rows] == [0, -1, -31]


def test_e14_t03_c2_the_day_is_right_on_every_day_of_nine_years():
    day = date(2023, 12, 1)
    while day < date(2032, 3, 2):  # with the leap years 2024, 2028 and 2032
        assert parse_literal(THIS).resolve(day) == month_end(day, 0), day
        assert parse_literal(LAST).resolve(day) == month_end(day, 1), day
        day += timedelta(days=1)


@pytest.mark.parametrize("today, last, this", [
    ("2028-02-29", "2028-01-31", "2028-02-29"), ("2028-03-01", "2028-02-29", "2028-03-31"), ("2027-03-31", "2027-02-28", "2027-03-31"),
    ("2100-03-05", "2100-02-28", "2100-03-31"), ("2027-01-01", "2026-12-31", "2027-01-31"), ("2026-12-31", "2026-11-30", "2026-12-31")])
def test_e14_t03_c2_the_turn_of_the_year_and_february(today, last, this):
    today, last, this = map(date.fromisoformat, (today, last, this))
    assert (parse_literal(LAST).resolve(today), parse_literal(THIS).resolve(today)) == (last, this)


def test_e14_t03_c2_it_counts_from_the_fixed_day_of_the_run():
    rng = random.Random(14)
    for _ in range(60):
        today = date(2024, 1, 1) + timedelta(days=rng.randrange(1500))
        _, rows = world(today=today).table(task(f"Open a.mem\nAdd x: {LAST}\nAdd y: {THIS}"))
        assert {row[-2:] for row in map(tuple, rows)} == {(month_end(today, 1), month_end(today, 0))}


@pytest.mark.parametrize("step, said", [
    (f"Keep day before {LAST}", f"day is before {LAST} (today that is 30.11.2026)"),
    (f"Keep day until {THIS}", f"day is on or before {THIS} (today that is 31.12.2026)"),
    (f"Keep day is {LAST}", f"day is {LAST} (today that is 30.11.2026)"),
    (f"Keep day is any of today, {LAST}", f"day is any of today, {LAST} (today that is 30.11.2026)"),
    (f"Add r: {LAST}", f"is added: {LAST} (today that is 30.11.2026)."),
    (f"Add r: {LAST} - day", f"is added: {LAST} - day (today {LAST} is 30.11.2026)."),
    (f"Add r: ({THIS} - {LAST}) * 2", f"* 2 (today {THIS} is 31.12.2026 and {LAST} is 30.11.2026)."),
    (f"Fill paid with {THIS}", f"become {THIS} (today that is 31.12.2026)."),
    (f'Choose r\n  "x" when day from {THIS}\n  "y" otherwise', f"day is on or after {THIS} (today that is 31.12.2026) then")])
def test_e14_t03_c3_explain_and_try_show_the_real_day(step, said):
    host = world()
    text = task(f"Open a.mem\n{step}")
    assert said in explain(host.check(text).program, host.env.today())
    assert said in tried(host, text)


WRONG = ["last day of next month", "first day of last month", "end of last month", "last day of the month", "Last day of last month",
         "the last day of last month", "start of this month", "last day of last year", "last day of this week",
         "last working day of this month", "end of the quarter", "End of Last Month"]


@pytest.mark.parametrize("words", WRONG)
@pytest.mark.parametrize("step", [
    "Keep day before {}", "Keep day is {}", "Keep note is {}", "Keep day is any of today, {}", "Add r: {} - day", "Fill paid with {}"])
def test_e14_t03_c4_another_form_is_refused_with_the_forms_that_exist(step, words):
    (code, message), = errors(step.format(words))
    assert code == "K203" and message.startswith(f"'{words}' is not a day that can be written.")
    assert all(form in message for form in ("today", "30 days ago", LAST, THIS, "31.12.2026", f'"{words}"', f"[{words}]"))


def test_e14_t03_c4_another_form_is_refused_for_a_library_step():
    steps = "Open a.mem\nDelay\n  due day\n  closing end of last month\n  days r"
    found = [(d.code, d.message) for d in world().check(task(steps, imports="mem, late")).report.sorted()]
    assert len(found) == 1 and found[0][0] == "K203" and LAST in found[0][1]


def test_e14_t03_c4_in_quotes_it_is_a_text_and_in_brackets_a_column():
    rows = ["day|end of last month", "1.12.2026|2.12.2026", "3.12.2026|end of last month"]
    assert len(world(rows=rows[:2]).table(task("Open a.mem\nKeep day before [end of last month]"))[1]) == 1
    assert len(world(rows=[rows[0], rows[2]]).table(task('Open a.mem\nKeep [end of last month] is "end of last month"'))[1]) == 1


def test_e14_t03_c3_explain_shows_the_real_day_that_a_driver_gets():
    host = world()
    host.env.files["lib/wait.lib"] = (b"Library wait\n\nStep     Wait\n  closing  date\n  into     new column\n"
                                      b"Native   calculate with wait, gives date\n")
    host.drivers["wait"] = Driver("wait", params={"closing": "date"}, calculate=lambda fields: fields["closing"])
    text = task(f"Open a.mem\nWait\n  closing {LAST}\n  into r", imports="mem, wait")
    assert f"closing: {LAST} (today that is 30.11.2026)" in explain(host.check(text).program, host.env.today())
    assert {row[-1] for row in host.table(text)[1]} == {date(2026, 11, 30)}


@pytest.mark.parametrize("words", ["end of month", "day of birth", "first day of work", "end of contract", "last day", "month of last day"])
def test_e14_t03_c4_other_names_and_texts_stay_as_they_were(words):
    assert parse_literal(words) == words
    assert errors(f"Keep note is {words}") == []


@pytest.mark.parametrize("form", [LAST, THIS])
def test_e14_t03_c5_a_column_with_the_same_name_needs_brackets(form):
    rows = [f"day|{form}", "1.12.2026|2.12.2026", "3.12.2026|2.12.2026"]
    for step in (f"Keep day before {form}", f"Add r: {form} - day", f"Keep day is any of today, {form}"):
        (code, message), = errors(step, rows)
        assert code == "K315" and message.startswith(f"'{form}' is a value and also the name of a column.")
        assert "give the column another name" in message and ("any of" in step or f"[{form}]" in message)
    assert len(world(rows=rows).table(task(f"Open a.mem\nKeep day before [{form}]"))[1]) == 1


def test_e14_t03_c1_the_documents_and_both_sample_sets_show_the_two_forms():
    paths = ("docs/language/spec.md", "docs/language/verbs.md", "docs/language/overview.md", GUIDE)
    shown = {path: code_in((ROOT / path).read_text("utf-8")) for path in paths}
    shown.update({lang: steps_in(lang) for lang in ("en", "tr")})
    assert [(name, form) for name, text in shown.items() for form in (LAST, THIS) if form not in text] == []
