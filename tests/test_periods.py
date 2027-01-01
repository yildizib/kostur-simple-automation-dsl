"""E09-T03: periods, `from` and `until` (spec 3.5, 8.1, 10.2)."""
from datetime import date, timedelta

import pytest

from kostur.explain import explain
from kostur.values import parse_period
from tests.memory import World, task


def table(*days):
    return ["row|day|city"] + [f"{number}|{day}|Van" for number, day in enumerate(days, 1)]


def kept(condition, *days, today=date(2026, 12, 31)):
    _, rows = World({"a.mem": table(*days)}, today=today).table(task(f"Open a.mem\nKeep {condition}"))
    return [int(row[0]) for row in rows]


def reported(text, *days):
    return [(d.code, d.message) for d in World({"a.mem": table(*(days or ["01.12.2026"]))}).check(text).report.sorted()]


# C1

@pytest.mark.parametrize("today, period, first, last", [
    ("2026-12-31", "last week", "2026-12-21", "2026-12-27"), ("2027-01-01", "last week", "2026-12-21", "2026-12-27"),
    ("2027-01-03", "last week", "2026-12-21", "2026-12-27"), ("2027-01-04", "last week", "2026-12-28", "2027-01-03"),
    ("2026-12-31", "last month", "2026-11-01", "2026-11-30"), ("2027-01-01", "last month", "2026-12-01", "2026-12-31"),
    ("2027-03-31", "last month", "2027-02-01", "2027-02-28"), ("2028-03-01", "last month", "2028-02-01", "2028-02-29"),
    ("2027-01-01", "last year", "2026-01-01", "2026-12-31"), ("2028-02-29", "last year", "2027-01-01", "2027-12-31"),
    ("2026-12-31", "this month", "2026-12-01", "2026-12-31"), ("2028-02-10", "this month", "2028-02-01", "2028-02-29"),
    ("2027-04-30", "this month", "2027-04-01", "2027-04-30"), ("2027-01-01", "last 7 days", "2026-12-26", "2027-01-01"),
    ("2028-03-01", "last 2 days", "2028-02-29", "2028-03-01"), ("2027-01-01", "last 1 days", "2027-01-01", "2027-01-01"),
    ("2027-01-01", "next 7 days", "2027-01-01", "2027-01-07"), ("2028-02-28", "next 3 days", "2028-02-28", "2028-03-01")])
def test_e09_t03_c1_a_period_has_the_days_of_the_spec(today, period, first, last):
    today, first, last = (date.fromisoformat(day) for day in (today, first, last))
    assert parse_period(period).resolve(today) == (first, last)
    around = [first - timedelta(days=1), first, last, last + timedelta(days=1)]
    assert kept(f"day in {period}", *around, today=today) == [2, 3]


def test_e09_t03_c1_the_last_months_of_a_year_leave_out_no_day_and_take_none_twice():
    found, today = [], date(2028, 2, 1)
    while today <= date(2029, 1, 1):
        first, last = parse_period("last month").resolve(today)
        found += [first + timedelta(days=n) for n in range((last - first).days + 1)]
        today = (today + timedelta(days=31)).replace(day=1)
    assert found == [date(2028, 1, 1) + timedelta(days=n) for n in range(366)]


def test_e09_t03_c1_an_empty_cell_is_in_no_period():
    assert kept("day in last month", "15.11.2026", "", "15.12.2026") == [1]


@pytest.mark.parametrize("condition, code, text", [
    ("day in December", "K203", "last month"), ("day in last 2 months", "K203", "last month"),
    ("day in last 0 days", "K203", "last 30 days"),
    ("day in", "K203", "nothing"), ("day in next 200000 days", "K110", "200000"), ("day is in last month", "K112", "day in last month"),
    ("day is not in last month", "K203", "Remove day in last month"), ("day in last month until today", "K112", "and"),
    ("Check in is x", "K107", "[Check in]"), ("Valid until is empty", "K107", "[Valid until]"),
    ("Days in stock over 5", "K107", "[Days in stock]"),
    ("day from 01.12.2026 until today", "K112", "and"), ("city is made in Van", "K112", '"made in Van"')])
def test_e09_t03_c1_what_is_not_a_period_gets_the_line_to_write(condition, code, text):
    (found, message), = reported(task(f"Open a.mem\nKeep {condition}"))
    assert found == code and text in message


# C2

@pytest.mark.parametrize("condition, rows", [
    ("day from 15.12.2026", [2, 3]), ("day after 15.12.2026", [3]), ("day until 15.12.2026", [1, 2]), ("day before 15.12.2026", [1]),
    ("day from 15.12.2026 and day until 15.12.2026", [2]), ("day from 16 days ago", [2, 3]), ("day until today", [1, 2, 3]),
    ("day from [day]", [1, 2, 3])])
def test_e09_t03_c2_from_and_until_include_the_day(condition, rows):
    assert kept(condition, "14.12.2026", "15.12.2026", "16.12.2026", "") == rows


# C3

@pytest.mark.parametrize("period, days", [
    ("last month", "01.11.2026 to 30.11.2026"), ("last week", "21.12.2026 to 27.12.2026"), ("last year", "01.01.2025 to 31.12.2025"),
    ("this month", "01.12.2026 to 31.12.2026"), ("last 30 days", "02.12.2026 to 31.12.2026"), ("next 7 days", "31.12.2026 to 06.01.2027")])
@pytest.mark.parametrize("step", ["Keep day in {}", "Remove city is Van and (day in {} or day is empty)",
                                  'Choose x\n  "a" when day in {}\n  "b" otherwise'])
def test_e09_t03_c3_explain_shows_the_real_days(step, period, days):
    world = World({"a.mem": table("01.12.2026")})
    found = explain(world.check(task(f"Open a.mem\n{step.format(period)}")).program, world.env.today())
    assert f"day is in {period} (today that is {days})" in found


def test_e09_t03_c3_explain_says_that_from_and_until_include_the_day():
    world = World({"a.mem": table("01.12.2026")})
    found = explain(world.check(task("Open a.mem\nKeep day from 01.12.2026 and day until today")).program, world.env.today())
    assert "day is on or after 01.12.2026 and day is on or before today" in found


# C4

def scheduled(when, step):
    return reported(f"T\nImport mem\nWhen every {when} at 09:00\nUse a.mem\nDo\n  Open a.mem\n  {step}")


@pytest.mark.parametrize("when, step, line", [
    ("month on day 1", "Keep day in last 30 days", "day in last month"),
    ("month on day 1", "Keep city is Van and day in last 31 days", "day in last month"),
    ("weekday", "Keep day is today", "day in last 3 days")])
def test_e09_t03_c4_check_warns_about_days_no_run_looks_at(when, step, line):
    (code, message), = scheduled(when, step)
    assert code == "U04" and line in message


@pytest.mark.parametrize("when, step", [
    ("month on day 1", "Keep day in last month"), ("month on day 1", "Keep day in last 7 days"),
    ("month on day 1", "Keep day in next 30 days"),
    ("day", "Keep day is today"), ("weekday", "Keep day in last 3 days"), ("weekday", "Remove day is today"),
    ("Monday", "Keep day in last 30 days")])
def test_e09_t03_c4_other_lines_get_no_warning(when, step):
    assert scheduled(when, step) == []


def test_e09_t03_c4_without_a_schedule_there_is_no_warning():
    assert reported(task("Open a.mem\nKeep day in last 30 days\nKeep day is today")) == []


# C5

@pytest.mark.parametrize("step", [
    "Keep city in last month", "Keep row in next 7 days", "Keep city from today", "Remove row until 01.12.2026"])
def test_e09_t03_c5_a_period_on_another_type_is_k303(step):
    (code, message), = reported(task(f"Open a.mem\n{step}"))
    assert code == "K303" and "date" in message
