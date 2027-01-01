"""Which day counts, a history that was lost, and a record that may have arrived (spec 13.3)."""
import json
from dataclasses import replace
from datetime import date, timedelta

import pytest

from kostur.ast import When
from kostur.drivers import DriverFault, Unclear
from kostur.history import PATH as HISTORY
from kostur.history import planned_day
from tests.memory import task
from tests.test_send_channel import ASK, SEND, USE, world

WEEKLY = "once per who every 7 days"
MONDAY = "every Monday at 09:00"
RULES = ("once per who", "every time")


def sending(rule="once per who", when="", title="Test", to="who"):
    text = task(SEND.replace("once per who", rule).replace("to who", f"to {to}"), "mem", USE, ASK, when)
    return text.replace("Test\n", f"{title}\n", 1)


def rows(w, *lines, head="who"):
    w.env.files["a.mem"] = w.pack([head, *lines])
    return w


def step(w):
    [found] = json.loads(w.env.files[HISTORY])["steps"]
    return found


def warnings(w, text):
    return [(d.code, d.message) for d in w.check(text).report.sorted() if d.code == "U05"]


# C1

def test_e11_t04_c1_a_late_preparation_and_a_late_approval_keep_the_rhythm():
    w, text = rows(world(), "a@x"), sending(WEEKLY, MONDAY)
    w.env.answers = ["y"] * 60
    monday = date(2027, 1, 4)
    for week in range(20):
        w.env._today = monday + timedelta(days=7 * week + week % 4)
        w.prepare(text)
        w.env._today += timedelta(days=week % 3)
        assert w.approve(text)[1]
        assert len(w.sent) == week + 1


def test_e11_t04_c1_without_a_when_the_day_of_the_preparation_counts():
    w, text = rows(world(), "a@x"), sending(WEEKLY)
    for prepared, approved, sent in ((5, 7, 1), (11, 11, 1), (12, 12, 2)):
        w.env._today = date(2027, 1, prepared)
        w.prepare(text)
        w.env._today = date(2027, 1, approved)
        w.approve(text)
        assert len(w.sent) == sent
    assert step(w)["keys"] == {"a@x": "2027-01-12"}


def test_e11_t04_c1_an_older_preparation_does_not_send_after_a_newer_run():
    w, text = rows(world(), "a@x"), sending(WEEKLY, MONDAY)
    w.env._today = date(2027, 1, 4)
    w.prepare(text)
    w.env._today = date(2027, 1, 18)
    assert w.run(text)[0]
    runner, good = w.approve(text)
    assert good and [d.code for d in runner.ctx.report.sorted()] == ["B05"] and len(w.sent) == 1


def test_e11_t04_c1_the_draft_still_tells_the_real_day():
    w = rows(world(), "a@x")
    w.env._today = date(2027, 1, 6)
    assert w.run(sending(WEEKLY, MONDAY))[0]
    assert (step(w)["keys"], step(w)["addresses"]) == ({"a@x": "2027-01-04"}, {"a@x": "2027-01-06"})


@pytest.mark.parametrize("days, day, today, planned", [
    ("day", None, (2027, 1, 6), (2027, 1, 6)),
    ("weekday", None, (2027, 1, 8), (2027, 1, 8)),
    ("weekday", None, (2027, 1, 10), (2027, 1, 8)),
    ("monday", None, (2027, 1, 4), (2027, 1, 4)),
    ("monday", None, (2027, 1, 10), (2027, 1, 4)),
    ("sunday", None, (2027, 1, 9), (2027, 1, 3)),
    ("month", 1, (2027, 1, 1), (2027, 1, 1)),
    ("month", 1, (2027, 1, 31), (2027, 1, 1)),
    ("month", 28, (2027, 3, 27), (2027, 2, 28)),
    ("month", 28, (2027, 1, 27), (2026, 12, 28))])
def test_e11_t04_c1_the_planned_day_of_every_form(days, day, today, planned):
    assert planned_day(When(days, day, 9, 0, 2), date(*today)) == date(*planned)


def test_e11_t04_c1_without_a_when_it_is_today():
    assert planned_day(None, date(2027, 1, 6)) == date(2027, 1, 6)


# C2

def test_e11_t04_c2_a_new_task_name_is_told_with_the_old_one():
    w = world()
    w.run(sending(title="Reminder"))
    [(code, text)] = warnings(w, sending(title="Reminders"))
    assert "'Send letter' starts from zero" in text and "the task was called 'Reminder'" in text and "2026-12-31" in text
    assert warnings(w, sending(title="Reminder")) == []


def test_e11_t04_c2_a_changed_column_or_to_is_told_with_the_old_one():
    w = rows(world(), "a@x|7|c@x", head="who|nr|boss")
    w.run(sending())
    [(_, column)] = warnings(w, sending("once per nr"))
    [(_, to)] = warnings(w, sending(to="boss"))
    assert "the step said once per who" in column and "first field" not in column and "called" not in column
    assert "its first field was who" in to and "the step said" not in to


def test_e11_t04_c2_the_approval_says_it_before_the_question():
    w = world()
    w.run(sending(title="Reminder"))
    text = sending(title="Reminders")
    assert w.run(text)[1] == ["U05"]  # `run` prints what the check found before it asks
    del w.env.files[HISTORY]
    w.run(sending(title="Reminder"))
    assert any("[U05]" in notice and "'Reminder'" in notice for notice in w.prepare(text).notices)
    events = []
    w.env.show = events.append
    w.env.ask = lambda question: events.append(question) or "n"
    w.approve(text)
    told = next(i for i, e in enumerate(events) if "the task was called 'Reminder'" in e)
    assert told < next(i for i, e in enumerate(events) if "approve" in e)


@pytest.mark.parametrize("case", ["the other task is still there", "another step", "the rule of days", "every time", "nothing sent yet"])
def test_e11_t04_c2_no_warning_without_a_loss(case):
    w, text = world(), sending(title="Reminders")
    if case != "nothing sent yet":
        w.run(sending(title="Reminder"))
    if case == "the other task is still there":
        w.env.files["reminder.task"] = sending(title="Reminder").encode()
    if case == "another step":
        w.standard.libs["note"] = w.standard.libs["letter"].replace("letter", "note")
        text = text.replace("Send letter", "Send note")
    if case == "the rule of days":
        text = sending(WEEKLY, title="Reminder")
    if case == "every time":
        text = sending("every time", title="Reminders")
    assert warnings(w, text) == []


def test_e11_t04_c2_the_warning_ends_with_the_first_sending():
    w, text = world(), sending(title="Reminders")
    w.env.answers = ["y"] * 9
    w.run(sending(title="Reminder"))
    assert warnings(w, text) and w.run(text)[0] and warnings(w, text) == []


# C3

class Killed(BaseException):
    """The program ends here, as with a power cut."""


class Mortal:
    """Ends the program at the n-th write or sending, before or after it happened."""

    def __init__(self, w, moment, after):
        self.w, self.left, self.after = w, moment, after
        self.write, self.send = w.env.write_bytes, w._send
        w.env.write_bytes = lambda path, data: self.at(lambda: self.write(path, data))
        w.drivers["post"] = replace(w.drivers["post"], send=lambda *given: self.at(lambda: self.send(*given)))

    def at(self, act):
        self.left -= 1
        if self.left == 0 and not self.after:
            raise Killed
        act()
        if self.left == 0:
            raise Killed


def courses():
    for rule in RULES:
        for way in ("run", "approve"):
            for after in (False, True):
                for moment in range(1, 16):
                    yield rule, way, after, moment


@pytest.mark.parametrize("rule, way, after, moment", list(courses()))
def test_e11_t04_c3_an_interruption_at_any_point_sends_nothing_twice_without_the_question(rule, way, after, moment):
    w, text = rows(world(), "a@x", "b@x", "c@x"), sending(rule)
    events = []
    w.env.ask = lambda question: events.append(question) or "y"
    if way == "approve":
        w.prepare(text)
    mortal = Mortal(w, moment, after)
    go = w.run if way == "run" else w.approve
    try:
        go(text)
    except Killed:
        pass
    first, mortal.left = [to for to, _ in w.sent], 0
    events.clear()
    go(text)
    warned = {to for to in ("a@x", "b@x", "c@x") for question in events if "nobody knows whether it arrived" in question and to in question}
    got = [to for to, _ in w.sent]
    assert set(got) == {"a@x", "b@x", "c@x"}  # nobody is forgotten
    twice = {to for to in got if got.count(to) > 1}
    if (rule, way) == ("every time", "run"):  # every run sends again, and the last record is the only unclear one
        assert len(warned) <= 1
    else:
        assert twice <= warned and len(warned) <= 1, (first, events)
    left = set(step(w)["unclear"])
    assert left <= set(first) and (not left or way == "approve")  # it left the waiting file, but the note was not taken away yet
    if left:
        events.clear()
        w.run(text)
        assert any("nobody knows whether it arrived" in question and next(iter(left)) in question for question in events)


@pytest.mark.parametrize("rule", RULES)
def test_e11_t04_c3_the_note_is_there_while_the_driver_has_the_message(rule):
    w, seen = rows(world(), "A@x"), []
    w._send = lambda fields, context: seen.append(step(w)["unclear"])
    w.drivers["post"] = replace(w.drivers["post"], send=w._send)
    assert w.run(sending(rule))[0]
    assert seen == [{"a@x": ["2026-12-31", "2026-12-31"]}] and step(w)["unclear"] == {}


def dropped(answers, rule="once per who"):
    """a@x was sent; the connection dropped at b@x. Then the next day, with these answers."""
    w = world()
    w.fail_after = 1
    good, codes, _ = w.run(sending(rule))
    assert not good and codes == ["K503"] and list(step(w)["unclear"]) == ["b@x"]
    w.fail_after, w.env.answers, w.env.asked[:] = None, list(answers), []
    w.env._today += timedelta(days=1)
    return w


def test_e11_t04_c3_the_others_are_asked_about_first_and_separately():
    w = dropped("yy")
    rows(w, "a@x", "b@x", "c@x")
    assert w.run(sending())[0]
    others, unclear = w.env.asked
    assert others == "Send letter: 1 records will be sent. Do you approve? [y/n/list] "
    assert unclear == ("Send letter: 1 records may have arrived already. Sending to b@x was interrupted on 31.12.2026, "
                       "and nobody knows whether it arrived. Send again? [y/n/list] ")
    assert [to for to, _ in w.sent] == ["a@x", "c@x", "b@x"] and step(w)["unclear"] == {}


def test_e11_t04_c3_a_no_sends_nothing_and_the_question_comes_back():
    w = dropped("nn")
    for _ in range(2):
        w.env.answers = ["n", "n"]
        assert w.run(sending())[1] == ["B05", "B06"]
    assert [to for to, _ in w.sent] == ["a@x"] and len(w.env.asked) == 4


def test_e11_t04_c3_it_arrived_counts_as_sent_on_the_first_day():
    w = dropped("ny")
    runner = w.run(sending())[2]
    assert runner.done == ["Send letter: 1 records counted as sent"] and "Did they arrive?" in w.env.asked[1]
    assert step(w)["keys"] == {"a@x": "2026-12-31", "b@x": "2026-12-31"} and step(w)["unclear"] == {}
    assert w.run(sending())[1] == ["B05"] and len(w.sent) == 1


def test_e11_t04_c3_the_same_holds_for_an_approval():
    w = world()
    w.fail_after = 1
    w.prepare(sending("every time"))
    assert not w.approve(sending("every time"))[1]
    w.fail_after, w.env.answers = None, ["n", "y"]
    assert w.approve(sending("every time"))[0].done == ["Send letter: 1 records counted as sent"]
    w.approve(sending("every time"))
    assert w.env.shown[-1] == "Nothing is waiting for approval." and len(w.sent) == 1


def test_e11_t04_c3_without_a_terminal_nothing_changes():
    w = dropped("")
    before = dict(w.env.files)
    w.run(sending())
    assert w.env.files == before and len(w.sent) == 1


def test_e11_t04_c3_two_records_with_one_address_are_settled_together():
    w, text = rows(world(), "a@x", "a@x"), sending("every time")
    w.fail_after = 0
    assert not w.run(text)[0]
    w.fail_after, w.env.answers = None, ["n", "y"]
    assert w.run(text)[0] and w.sent == [] and step(w)["unclear"] == {}


# C4

def failing(w, *faults):
    """The driver raises these one after the other, then sends."""
    left = list(faults)

    def send(fields, context):
        if left and (fault := left.pop(0)):
            raise fault
        w._send(fields, context)
    w.drivers["post"] = replace(w.drivers["post"], send=send)
    w.env.answers = ["y"] * 9
    return w


@pytest.mark.parametrize("rule", RULES)
@pytest.mark.parametrize("code, good", [("K503", False), ("B04", True)])
def test_e11_t04_c4_a_refused_message_is_not_noted_and_goes_out_later(rule, code, good):
    w = failing(rows(world(), "a@x"), DriverFault(code, "refused"))
    assert w.run(sending(rule))[:2] == (good, [code])
    assert json.loads(w.env.files[HISTORY])["steps"] == []
    w.env.asked.clear()
    assert w.run(sending(rule))[:2] == (True, []) and [to for to, _ in w.sent] == ["a@x"]
    assert w.env.asked == ["Send letter: 1 records will be sent. Do you approve? [y/n/list] "]


def test_e11_t04_c4_a_refusal_says_nothing_about_an_older_attempt():
    w = failing(rows(world(), "a@x"), Unclear("K503", "dropped"), DriverFault("B04", "refused"))
    w.run(sending())
    w.env._today += timedelta(days=1)
    w.run(sending())
    assert step(w)["unclear"] == {"a@x": ["2026-12-31", "2026-12-31"]}
