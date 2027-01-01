"""`if empty` below `Send` and `Draft`: what happens to a row with an empty value (spec 11.12, 13.2)."""
from datetime import date

import pytest

from kostur.compiler import Host, compile_task, compute_task
from kostur.env import MemoryEnvironment
from kostur.explain import explain
from kostur.lines import SKIP_LINE
from kostur_libs import LIBRARIES
from tests.memory import task
from tests.test_send_channel import ASK, USE, messages, world
from tests.test_std import DRIVERS

STEP = 'Send letter once per code\n  to who\n  body "Hello {name}, {n}"'
SEND = f"Open a.mem\n{STEP}"
SKIP, STOP = "\n  if empty  skip and tell me", "\n  if empty  stop"
FULL = ["a@x|Ada|1|k1", "b@x|Bo|2|k2"]


def sending(steps=SEND, rule=SKIP, use=USE):
    return task(steps + rule, "mem", use, ASK)


def drafting(rule=SKIP, file=""):
    steps = SEND.replace("Send letter once per code", "Draft letter" + (f" as {file}" if file else ""))
    return task(steps + rule, "mem", "a.mem" + (f", {file}" if file else ""))


def rows(*lines, libs=None):
    w = world(libs)
    w.env.files["a.mem"] = w.pack(["who|name|n|code", *lines])
    return w


def computed(w, text):
    """The errors of preparing the task: code and message."""
    compiled, _, _ = w.compute(text)
    return [(d.code, d.message) for d in compiled.report.errors]


# C1

@pytest.mark.parametrize("row, column", [
    ("|Cem|3|k3", "who"), ("c@x||3|k3", "name"), ("c@x|Cem||k3", "n"), ("c@x|Cem|3|", "code")])
def test_e11_t05_c1_an_empty_value_in_any_used_column_leaves_the_row_out(row, column):
    w = rows(FULL[0], row, FULL[1])
    compiled, ctx, _ = w.compute(sending())
    found = [d.message for d in compiled.report.sorted() if d.code == "B01"]
    assert ctx and found == [f"'{column}' is empty, skipped (a.mem row 3)"]
    assert w.run(sending())[0] and [to for to, _ in w.sent] == ["a@x", "b@x"]


def test_e11_t05_c1_several_empty_columns_are_named_in_one_notice():
    w = rows(FULL[0], "||3|k3", "c@x|Cem|3|")
    compiled, _, _ = w.compute(sending())
    assert {d.message for d in compiled.report.sorted() if d.code == "B01"} == {
        "'who' and 'name' are empty, skipped (a.mem row 3)", "'code' is empty, skipped (a.mem row 4)"}


def test_e11_t05_c1_a_column_that_is_not_used_may_be_empty():
    w = rows(FULL[0], "b@x|Bo||k2")
    good, codes, _ = w.run(sending(SEND.replace(", {n}", "")))
    assert (good, codes) == (True, []) and len(w.sent) == 2


def test_e11_t05_c1_the_subject_of_an_email_counts_too():
    steps = 'Open a.csv\nSend email every time\n  to adres\n  subject "For {ad}"\n  body "x"'
    host = Host(MemoryEnvironment({"a.csv": b"ad;adres\nAda;a@x.com\n;b@x.com\n"}), DRIVERS, LIBRARIES)
    compiled = compile_task(task(steps + SKIP, "", "a.csv, Send email", "Ask me before Send email").encode(), host)
    ctx = compute_task(compiled, host, lambda *_: None)
    assert len(ctx.effects[0].messages) == 1
    assert [(d.code, d.message) for d in compiled.report.sorted()] == [("B01", "'ad' is empty, skipped (a.csv row 3)")]


def test_e11_t05_c1_the_line_may_stand_anywhere_among_the_fields():
    first = SEND.replace("once per code", "once per code" + SKIP)
    w = rows(FULL[0], "|Cem|3|k3")
    assert w.run(sending(first, ""))[:2] == (True, ["B01"]) and len(w.sent) == 1


# C2

@pytest.mark.parametrize("rule", [STOP, ""])
@pytest.mark.parametrize("row, column", [
    ("|Cem|3|k3", "who"), ("c@x||3|k3", "name"), ("c@x|Cem||k3", "n"), ("c@x|Cem|3|", "code")])
def test_e11_t05_c2_an_empty_value_stops_before_anything_is_written_or_sent(rule, row, column):
    w = rows(FULL[0], row)
    steps = SEND.replace("Open a.mem\n", "Open a.mem\nSave as d.mem\n")
    text = sending(steps, rule, "a.mem, d.mem, Send letter")
    before = dict(w.env.files)
    assert w.run(text)[:2] == (False, ["K504"])
    assert w.env.files == before and w.sent == [] and w.env.asked == []
    [(_, message)] = computed(w, text)
    assert f"'{column}' is empty (a.mem row 3)" in message


def test_e11_t05_c2_the_message_shows_the_line_that_skips_only_if_no_line_is_there():
    w = rows("|Cem|3|k3")
    [(_, without)], [(_, stopped)] = computed(w, sending(rule="")), computed(w, sending(rule=STOP))
    assert SKIP_LINE in without and SKIP_LINE not in stopped


def test_e11_t05_c2_explain_says_what_happens():
    def told(rule):
        return explain(rows(*FULL).check(sending(rule=rule)).program, date(2026, 12, 31))
    assert "is left out, and you are told" in told(SKIP)
    assert "stops the task" in told(STOP) and told(STOP) == told("")


# C3

def test_e11_t05_c3_a_draft_leaves_out_the_same_rows():
    w = rows(FULL[0], "|Cem|3|k3", "c@x||3|k4")
    good, codes, _ = w.run(drafting())
    assert good and codes == ["B01", "B01"]
    assert "a@x" in w.env.shown[0] and "c@x" not in w.env.shown[0]


def test_e11_t05_c3_a_draft_written_to_a_file_leaves_out_the_same_rows():
    w = rows(FULL[0], "|Cem|3|k3", "c@x||3|k4")
    assert w.run(drafting(file="d.mem"))[:2] == (True, ["B01", "B01"])
    assert b"a@x" in w.env.files["d.mem"] and b"c@x" not in w.env.files["d.mem"]


@pytest.mark.parametrize("rule", [STOP, ""])
def test_e11_t05_c3_a_draft_stops_in_the_same_way(rule):
    w = rows(FULL[0], "|Cem|3|k3")
    assert w.run(drafting(rule, "d.mem"))[:2] == (False, ["K504"]) and "d.mem" not in w.env.files


@pytest.mark.parametrize("step", [
    "Show", "Keep n is 1", "Add x: n", 'Choose x\n  "a" when n is 1\n  "b" otherwise', "Summarize by code\n  x is count",
    "Unchanged"])
def test_e11_t05_c3_any_other_step_refuses_it(step):
    found = messages(world(), task(f"Open a.mem\n{step}{SKIP}", "mem", "a.mem"))
    assert [code for _, code, text in found if "if empty" in text] == ["K203"]
    assert "Remove <column> is empty" in next(text for _, _, text in found if "if empty" in text)


@pytest.mark.parametrize("line", ["if empty", "if empty skip", "if empty tell me", "if empty stop now", "if empty: stop"])
def test_e11_t05_c3_a_wrong_form_shows_the_two_right_ones(line):
    [(number, code, text)] = messages(rows(*FULL), sending(rule=f"\n  {line}"))
    assert (number, code) == (9, "K203") and "if empty  skip and tell me" in text and "if empty  stop" in text


def test_e11_t05_c3_it_is_written_once():
    assert [(line, code) for line, code, _ in messages(rows(*FULL), sending(rule=SKIP + STOP))] == [(10, "K207")]


def test_e11_t05_c3_it_belongs_to_the_sending_step_inside_a_library():
    body = ('Library l\n\nStep Notify\n  address column\nDo\n  Send letter every time\n    to address\n    body "x"\n'
            "    if empty  skip and tell me\n")
    call = "Open a.mem\nNotify\n  address who"
    text = task(call, "mem, l", USE, ASK)
    w = rows(FULL[0], "|Cem|3|k3", libs={"l": body})
    assert w.run(text)[:2] == (True, ["B01"]) and len(w.sent) == 1
    assert "K203" in [code for _, code, _ in messages(rows(libs={"l": body}), task(call + SKIP, "mem, l", USE, ASK))]


# C4

@pytest.mark.parametrize("line", [
    "Problem   who is empty: skip and tell me", "Problem", "  Problem who is empty: skip and tell me"])
def test_e11_t05_c4_problem_is_refused_and_the_new_line_is_shown(line):
    found = [(code, message) for _, code, message in messages(rows(*FULL), f"{sending(rule='')}\n{line}\n")]
    assert [code for code, _ in found] == ["K104"]
    assert SKIP_LINE in found[0][1] and "Send <channel>" in found[0][1]
