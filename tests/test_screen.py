"""The approval screen: what a person sees before each question (spec 12.5)."""
from datetime import date

import pytest

from kostur.history import PATH as HISTORY
from tests.memory import task
from tests.test_send_channel import ASK, USE, world

LETTER = 'Send letter once per who\n  to who\n  body "Hello, {n}"\n  if empty  skip and tell me'
SEND = f"Open a.mem\nKeep n is not empty\n{LETTER}"
PARTS = ("records will be sent", "Look at this first:", "Who is included:", "One of the ")
ALIKE = [f"p{i}@x|10{i}" for i in range(6)]


def table(*lines, answers=("y",), head="who|n"):
    w = world()
    w.env.files["a.mem"] = w.pack([head, *lines])
    w.env.answers = list(answers)
    return w


def sending(steps=SEND, use=USE, ask=ASK):
    return task(steps, "mem", use, ask)


def screen(w, text=None):
    """The first screen of a run."""
    start = len(w.env.shown)
    w.run(text or sending())
    return w.env.shown[start]


def warnings(shown):
    part = shown.partition("Look at this first:\n")[2].partition("\n\n")[0]
    return [line[2:] for line in part.splitlines()]


def known(*lines):
    """A world where everybody of ALIKE got a message before, and the rows are now these."""
    w = table(*ALIKE, answers=["y", "n"])
    assert w.run(sending(SEND.replace("once per who", "every time")))[0] and len(w.sent) == len(ALIKE)
    w.env.files["a.mem"] = w.pack(["who|n", *lines])
    return w


EVERY = sending(SEND.replace("once per who", "every time"))


# C1

def test_e11_t06_c1_the_parts_come_in_order_and_the_question_last():
    w = table(*ALIKE, "|1")
    shown = screen(w)
    places = [shown.index(part) for part in PARTS]
    assert places == sorted(places) and shown.startswith("Send letter: 6 records will be sent.")
    assert "Keep" not in shown and "Only these rows remain: n is not empty." in shown
    assert w.env.asked == ["Send letter: 6 records will be sent. Do you approve? [y/n/list] "]


def test_e11_t06_c1_without_warnings_that_part_is_missing():
    shown = screen(known(*ALIKE), EVERY)
    assert "Look at this first" not in shown and "Who is included:" in shown and "One of the 6" in shown


def test_e11_t06_c1_the_filters_are_those_of_the_table_that_is_sent():
    steps = ("Open a.mem\nKeep n over 100\nCall it big\nOpen a.mem\nRemove n is 103\nSave as d.mem\nOpen big\n"
             f"Keep 3 highest n\n{LETTER}")
    text = sending(steps, "a.mem, d.mem, Send letter", "Ask me before Save, Send letter")
    w = table(*ALIKE, answers="yy")
    w.run(text)
    of_file, of_letter = (shown.partition("is included:\n")[2].partition("\n\n")[0] for shown in w.env.shown[:2])
    assert "103" in of_file and "100" not in of_file and len(of_file.splitlines()) == 1
    assert "100" in of_letter and "103" not in of_letter and len(of_letter.splitlines()) == 2


def test_e11_t06_c1_a_filter_inside_a_library_step_is_shown():
    w = table(*ALIKE)
    w.env.files["lib/l.lib"] = b"Library l\n\nStep Big\n  size column\nDo\n  Keep size over 102\n"
    shown = screen(w, task(f"Open a.mem\nBig\n  size n\n{LETTER}", "mem, l", USE, ASK))
    assert "n is over 102" in shown or "n over 102" in shown


def test_e11_t06_c1_a_named_table_keeps_its_filters_across_a_library_step():
    w = table(*ALIKE)
    w.env.files["lib/l.lib"] = b"Library l\n\nStep Big\n  size column\nDo\n  Keep size over 102\n"
    steps = f"Open a.mem\nKeep n under 104\nCall it some\nBig\n  size n\nOpen some\n{LETTER}"
    shown = screen(w, task(steps, "mem, l", USE, ASK))
    assert "104" in shown.partition("is included:\n")[2].partition("\n\n")[0] and "over 102" not in shown


def test_e11_t06_c1_without_a_filter_it_says_so():
    assert "no condition leaves a row out" in screen(table(*ALIKE), sending(f"Open a.mem\n{LETTER}"))


# C2

def test_e11_t06_c2_rows_left_out_by_if_empty_are_warned_about():
    found = warnings(screen(known(*ALIKE, "|7"), EVERY))
    assert found == ["'who' is empty, skipped (a.mem row 8)"]


def test_e11_t06_c2_many_warnings_of_one_kind_are_counted():
    found = warnings(screen(known(*ALIKE, *["|7"] * 8), EVERY))
    assert len(found) == 6 and found[-1] == "... and 3 more like this"


def test_e11_t06_c2_addresses_never_sent_to_are_named_and_counted():
    assert warnings(screen(known(*ALIKE, "new@x|104", "NEW@x|104"), EVERY)) == [
        "1 of 7 addresses never got anything from this task before: new@x"]
    [found] = warnings(screen(table(*ALIKE)))
    assert found.startswith("6 of 6 addresses") and found.endswith("and 1 more")


def test_e11_t06_c2_a_lost_history_is_a_warning():
    w = table(*ALIKE, answers="yn")
    assert w.run(sending())[0]
    found = warnings(screen(w, EVERY.replace("every time", "once per n")))
    assert any("starts from zero" in text for text in found)


@pytest.mark.parametrize("number, warned", [("1000", False), ("1001", True), ("-1001", True), ("5", False)])
def test_e11_t06_c2_more_than_ten_times_the_median_is_a_warning(number, warned):
    same = [f"p{i}@x|100" for i in range(6)]
    found = [text for text in warnings(screen(known(*same, f"p0@x|{number}"), EVERY)) if "usual" in text]
    assert bool(found) == warned
    if warned:
        assert "'n' is" in found[0] and "for p0@x, more than 10 times the usual 100" in found[0]


def test_e11_t06_c2_a_median_of_zero_and_an_unused_column_give_no_warning():
    assert warnings(screen(known(*[f"p{i}@x|0" for i in range(5)], "p5@x|9"), EVERY)) == []
    steps = EVERY.replace("Hello, {n}", "Hello")
    assert warnings(screen(known(*[f"p{i}@x|1" for i in range(5)], "p5@x|900"), steps)) == []


def test_e11_t06_c2_sent_before_is_a_notice_and_no_warning():
    w = table(*ALIKE[:5], answers="yy")
    w.run(sending())
    w.env.files["a.mem"] = w.pack(["who|n", *ALIKE])
    assert not any("Sent before" in text for text in warnings(screen(w)))


# C3

def example(shown):
    title, _, record = shown.partition("One of the ")[2].partition(":\n")
    return title, record


def test_e11_t06_c3_the_example_is_the_record_with_the_most_unusual_number():
    title, record = example(screen(known(*ALIKE, "p0@x|5000", "p1@x|90000", "new@x|101"), EVERY))
    assert "most unusual" in title and "'n' is 90.000" in title and "to: p1@x" in record and "Hello, 90.000" in record


def test_e11_t06_c3_without_one_it_is_a_new_address():
    title, record = example(screen(known(*ALIKE, "new@x|101"), EVERY))
    assert "never got anything from this task before" in title and "to: new@x" in record


def test_e11_t06_c3_then_the_furthest_number_the_longest_and_the_first():
    title, record = example(screen(known("p0@x|100", "p1@x|101", "p2@x|150"), EVERY))
    assert "'n' is 150, the usual is 101" in title and "p2@x" in record
    title, record = example(screen(known("p0@x|7", "p1@x|7", "long.name@x|7"), EVERY.replace("{n}", "{who}")))
    assert "long.name@x" in record
    title, record = example(screen(known("p1@x|7", "p2@x|7"), EVERY))
    assert "none of them stands out" in title and "p1@x" in record


def test_e11_t06_c3_a_single_record_needs_no_reason():
    shown = screen(table("a@x|1"))
    assert "The only one:\n    to: a@x\n    body: Hello, 1\n" in shown


# C4

def test_e11_t06_c4_list_shows_every_record_and_asks_again():
    w = table(*ALIKE, answers=["list", " LIST ", "y"])
    assert w.run(sending())[0] and len(w.sent) == 6 and len(w.env.asked) == 3
    assert w.env.shown[1] == w.env.shown[2] and all(f"to: p{i}@x\n    body: Hello, 10{i}" in w.env.shown[1] for i in range(6))


@pytest.mark.parametrize("answer", ["", " ", "n", "no", "ye", "ok", "e", "list all", None])
@pytest.mark.parametrize("before", [[], ["list"]])
def test_e11_t06_c4_anything_but_yes_does_not_approve(answer, before):
    w = table(*ALIKE, answers=[*before, answer])
    good, codes, _ = w.run(sending())
    assert good and "B06" in codes and w.sent == [] and HISTORY not in w.env.files


@pytest.mark.parametrize("answer", ["y", "Y", "yes", " YES "])
def test_e11_t06_c4_yes_approves(answer):
    w = table(*ALIKE, answers=[answer])
    assert w.run(sending())[0] and len(w.sent) == 6


# C5

BOTH = sending(f"Open a.mem\nKeep n over 1\nSave as d.mem\n{LETTER}", "a.mem, d.mem, Send letter", "Ask me before Save, Send letter")
ODD = ["p0@x|100", "p1@x|100", "p2@x|100", "p3@x|5000", "|100", "p4@x|"]


def test_e11_t06_c5_every_effect_has_its_own_question():
    w = table(*ODD, answers="ny")
    assert w.run(BOTH)[0] and "d.mem" not in w.env.files and len(w.sent) == 4
    assert [question.split(".")[0] for question in w.env.asked] == ["5 rows will be written to d", "Send letter: 4 records will be sent"]
    assert "What is included:" in w.env.shown[0] and "'n' is 5.000 in row 4, more than 10 times" in w.env.shown[0]


@pytest.mark.parametrize("answers", [["n", "n"], ["list", "n", "list", "n"]])
def test_e11_t06_c5_run_and_approve_show_the_same_screen(answers):
    now, later = table(*ODD, answers=answers), table(*ODD)
    now.run(BOTH)
    assert all("because 'n' is empty" in shown for shown in now.env.shown if "is included:" in shown)
    later.prepare(BOTH)
    del later.env.shown[:]
    later.env.answers = [a for answer in answers for a in ([answer] if answer == "list" else [answer, "n"])]
    later.env._today = date(2027, 1, 5)
    later.approve(BOTH)
    shown = [text for text in later.env.shown if not text.startswith("Notices")]
    assert sum("\nPrepared on 31.12.2026." in text for text in shown) == 2
    assert [text.replace("\nPrepared on 31.12.2026.", "") for text in shown] == now.env.shown
    assert [question for question in later.env.asked if "Delete this" not in question] == now.env.asked
