"""How often somebody gets the same message, and the history that remembers it (spec 11.12, 13)."""
import json
from datetime import date, timedelta

import pytest

from kostur.history import OLD_PATH
from kostur.history import PATH as HISTORY
from tests.memory import task
from tests.test_draft import DRAFT, FILES, TO_FILE
from tests.test_send_channel import ASK, SEND, USE, messages, shipped, world

FORMS = ("once per <column>", "once per <column> every <n> days", "every time")


def sending(rule="once per who"):
    return task(SEND.replace("once per who", rule), "mem", USE, ASK)


def rows(w, *lines):
    w.env.files["a.mem"] = w.pack(["who", *lines])
    return w


def steps(w):
    return json.loads(w.env.files[HISTORY])["steps"]


# C1

def test_e11_t03_c1_sending_without_a_rule_is_refused_and_the_forms_are_shown():
    [(line, code, text)] = messages(world(), sending(""))
    assert (line, code) == (6, "K203") and all(f"Send letter {form}" in text for form in FORMS)
    [(_, code, text)] = shipped(task('Open a.csv\nSend email\n  to adres\n  subject "x"\n  body "y"', "", "a.csv, Send email",
                                     "Ask me before Send email"))
    assert code == "K203" and all(f"Send email {form}" in text for form in FORMS)


@pytest.mark.parametrize("rule, often", [("once per who", 1), ("once per who every 2 days", 2), ("every time", 4)])
def test_e11_t03_c1_the_three_forms_send_as_often_as_they_say(rule, often):
    w = rows(world(), "a@x")
    w.env.answers = ["y"] * 4
    for _ in range(4):
        assert w.run(sending(rule))[0]
        w.env._today += timedelta(days=1)
    assert len(w.sent) == often


@pytest.mark.parametrize("rule", [
    "every", "every times", "every time who", "once who", "once per who every time", "once per who every 0 days"])
def test_e11_t03_c1_a_wrong_rule_is_refused(rule):
    assert [code for _, code, _ in messages(world(), sending(rule))] == ["K203"]


def test_e11_t03_c1_a_column_may_be_named_like_the_rule():
    w = world()
    w.env.files["a.mem"] = w.pack(["every time|who", "1|a@x"])
    assert w.run(sending("once per [every time]"))[:2] == (True, [])
    assert w.run(sending("once per [every time]"))[1] == ["B05"]


def test_e11_t03_c1_the_rule_holds_for_every_sending_step_and_only_there():
    own = {"remind": "Library remind\n\nStep     Remind\n  to       column\nDo\n  Send letter\n    to    to\n    body  \"x\"\n"}
    assert "K203" in world(own).codes(task("Open a.mem\nRemind\n  to who", "mem, remind", USE, ASK))
    found = messages(world(), task("Open a.mem\nDouble every time\n  from who\n  into x", "mem, calc", "a.mem"))
    assert [(code, text) for _, code, text in found] == [("K203", "'every time' is used only in sending steps; 'Double' sends nothing.")]


def test_e11_t03_c1_a_schedule_with_every_time_has_no_warning():
    assert world().codes(task(SEND.replace("once per who", "every time"), "mem", USE, ASK, "every Monday at 09:00")) == []


# C2

@pytest.mark.parametrize("rule, word", [
    ("once per who", "once per"), ("once per who every 2 days", "once per"), ("every time", "every time")])
def test_e11_t03_c2_a_draft_has_no_rule(rule, word):
    [(_, code, text)] = messages(world(), task(DRAFT.replace("Draft letter", f"Draft letter {rule}"), "mem", "a.mem"))
    assert (code, text) == ("K203", f"A draft counts as sent to nobody, so it has no '{word}'. Write only: Draft letter")


def test_e11_t03_c2_a_draft_writes_no_history_and_repeats_itself():
    w = world()
    for _ in range(2):
        assert w.run(task(DRAFT, "mem", "a.mem"))[0]
    assert w.env.shown[0] == w.env.shown[1] and HISTORY not in w.env.files


# C3

@pytest.mark.parametrize("one, other", [
    ("a@x.com", "A@X.com"), ("info@x.com", "INFO@X.COM"), ("info@x.com", "İnfo@x.com"), ("ınfo@x.com", "INFO@x.com")])
def test_e11_t03_c3_capital_letters_make_no_other_person(one, other):
    w = rows(world(), one, other)
    compiled, ctx, _ = w.compute(sending())
    [error] = compiled.report.errors
    assert ctx is None and error.code == "K505" and w.sent == []
    assert f"'{one}' and '{other}' of 'who' count as the same" in error.message and "in the same way" in error.message
    for written in (one, other):
        rows(w, written)
        assert w.run(sending())[0]
    assert [to for to, _ in w.sent] == [one]


def test_e11_t03_c3_it_also_holds_when_a_preparation_is_approved():
    w = rows(world(), "INFO@x")
    w.prepare(sending())
    w.run(rows(w, "info@x") and sending())
    runner, good = w.approve(sending())
    assert good and [d.code for d in runner.ctx.report.sorted()] == ["B05"] and len(w.sent) == 1


def test_e11_t03_c3_the_same_spelling_twice_asks_for_total():
    compiled, _, _ = rows(world(), "a@x", "a@x").compute(sending())
    assert compiled.report.errors[0].message.startswith("The value a@x of 'who' is in two rows")


# C4

@pytest.mark.parametrize("rule, keys", [("once per who", {"a@x": "2026-12-31"}), ("every time", {})])
def test_e11_t03_c4_the_history_holds_the_address(rule, keys):
    w = rows(world(), "A@x")
    assert w.run(sending(rule))[0]
    [step] = steps(w)
    assert (step["keys"], step["addresses"]) == (keys, {"a@x": "2026-12-31"})
    assert (step["task"], step["step"], step["to"]) == ("Test", "Send letter", "who")


def test_e11_t03_c4_a_message_that_did_not_go_is_not_in_it():
    w = world()
    w.fail_after = 1
    assert not w.run(sending("every time"))[0]
    assert list(steps(w)[0]["addresses"]) == ["a@x"]


@pytest.mark.parametrize("rule", ["once per who", "every time"])
def test_e11_t03_c4_a_draft_names_the_day_of_the_last_sending(rule):
    w = rows(world(), "a@x")
    for day in (date(2027, 1, 4), date(2027, 2, 5)):
        w.env._today = day
        w.run(sending(rule))
    last = "05.02.2027" if rule == "every time" else "04.01.2027"
    w.env._today = date(2027, 3, 1)
    rows(w, "A@X", "b@x")
    assert w.run(task(DRAFT, "mem", "a.mem"))[0]
    assert w.env.shown[-1] == ("Draft letter: 2 drafts, nothing is sent\n    to: A@X\n    body: Hello A@X\n"
                               f"    (this task really sent to this address on {last})\n\n    to: b@x\n    body: Hello b@x\n")


def test_e11_t03_c4_a_file_of_drafts_has_the_day_in_a_column():
    w = rows(world(), "a@x")
    w.run(sending())
    rows(w, "a@x", "b@x")
    assert w.run(task(TO_FILE, "mem", FILES))[0]
    assert w.rows("d.mem") == [["to", "body", "last sent"], ["a@x", "Hello a@x", "31.12.2026"], ["b@x", "Hello b@x", ""]]


def test_e11_t03_c4_another_task_does_not_count():
    w = rows(world(), "a@x")
    w.run(sending().replace("Test", "Other", 1))
    w.run(task(DRAFT, "mem", "a.mem"))
    assert "really sent" not in w.env.shown[-1]


# C5

OLD = json.dumps({"Test | Post | who | who | gerçek": {"a@x": "2026-12-01"}}, ensure_ascii=False).encode()


@pytest.mark.parametrize("text", [sending(), sending("every time"), task(DRAFT, "mem", "a.mem"),
                                  task(SEND + "\nSave as d.mem", "mem", USE + ", d.mem", ASK)])
def test_e11_t03_c5_a_history_of_0_1_0_stops_the_task(text):
    w = world()
    w.env.files[OLD_PATH] = OLD
    before = dict(w.env.files)
    compiled, ctx, _ = w.compute(text)
    [error] = compiled.report.errors
    assert ctx is None and error.code == "K506" and w.sent == [] and w.env.files == before and w.env.asked == []
    for part in (OLD_PATH, "version 0.1.0", "who was sent to", "delete the file"):
        assert part in error.message
    del w.env.files[OLD_PATH]
    assert w.run(text)[0]


def test_e11_t03_c5_an_approval_stops_before_the_first_message():
    w = world()
    w.prepare(sending("every time"))
    w.env.files[OLD_PATH] = OLD
    runner, good = w.approve(sending("every time"))
    assert not good and [d.code for d in runner.ctx.report.sorted()] == ["K506"] and w.sent == [] and w.env.asked == []


def test_e11_t03_c5_a_task_that_sends_nothing_is_not_stopped():
    w = world()
    w.env.files[OLD_PATH] = OLD
    assert w.run(task("Open a.mem\nSave as d.mem", "mem", "a.mem, d.mem"))[:2] == (True, [])


@pytest.mark.parametrize("content", [
    {"version": 1, "steps": []}, {"version": 2}, {"version": 2, "steps": [{"task": "Test"}]},
    {"Test | Send letter | who | who": {"a@x": "2026-12-01"}},
    {"version": 2, "steps": [{"task": "T", "step": 1, "to": "", "once_per": "", "keys": {}, "addresses": {}}]},
    {"version": 2, "steps": [{"task": "T", "step": "s", "to": "", "once_per": "", "keys": {"a": "soon"}, "addresses": {}}]}])
def test_e11_t03_c5_a_file_that_is_not_understood_is_not_taken_as_empty(content):
    w = world()
    w.env.files[HISTORY] = json.dumps(content).encode()
    assert w.run(sending())[:2] == (False, ["K506"]) and w.sent == []
