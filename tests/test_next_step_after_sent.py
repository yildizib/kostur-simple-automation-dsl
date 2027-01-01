"""E13-T01: who already got the e-mail of one step still gets the e-mail of the next step (spec 13.2)."""
import json
import re

import pytest

from tests.memory import World, task
from tests.spec_tables import ROOT
from tests.test_history_corrections import Killed, Mortal

USE, ASK = "a.mem, b.mem, Post", "Ask me before Post"


def post(rule, body, empty="skip and tell me"):
    return f'Post {rule}\n  to who\n  body "{body} {{name}}"\n  if empty {empty}'


def two(first="once per who", second="once per name"):
    return task(f"Open a.mem\n{post(first, 'one')}\n{post(second, 'two')}", "mem, post", "a.mem, Post", ASK)


def world(*lines):
    w = World({"a.mem": ["who|name", *(lines or ("a@x|Ada", "b@x|Ben", "c@x|Cem"))]})
    w.env.ask = lambda question: "y"
    return w


def mail(w):
    return [tuple(one) for one in w.sent]


def both(*people):
    return {(f"{name[0].lower()}@x", f"{text} {name}") for name in people for text in ("one", "two")}


def saved(w):
    return [row[0] for row in json.loads(w.env.files["b.mem"])[1:]]


def test_e13_t01_c1_who_was_sent_before_is_in_the_table_of_the_next_step():
    w = world("a@x|Ada")
    only_first = task(f"Open a.mem\n{post('once per who', 'one')}\nSave as b.mem", "mem, post", USE, ASK)
    w.run(only_first)
    w.env.files["a.mem"] = w.pack(["who|name", "b@x|Ben", "a@x|Ada"])
    w.sent.clear()
    good, codes = w.run(only_first)[:2]
    assert good and "B05" in codes
    assert mail(w) == [("b@x", "one Ben")] and saved(w) == ["b@x", "a@x"]  # not sent again, still there, in the order of the file


def test_e13_t01_c1_the_second_step_sends_what_the_first_one_sent_before():
    w = world()
    w.run(task(f"Open a.mem\n{post('once per who', 'one')}", "mem, post", "a.mem, Post", ASK))
    w.sent.clear()
    w.run(two())
    assert set(mail(w)) == {one for one in both("Ada", "Ben", "Cem") if one[1].startswith("two")} | {
        one for one in both() if one[1].startswith("one")}


@pytest.mark.parametrize("rule", ["once per who", "every time"])
def test_e13_t01_c2_incomplete_rows_and_wrong_addresses_do_not_go_on(rule):
    w = world("a@x|Ada", "b@x|", "|Cem", "nowhere|Dan")
    text = task(f"Open a.mem\n{post(rule, 'one')}\nSave as b.mem", "mem, post", USE, ASK)
    for _ in range(2):  # also when the good row was sent before
        assert w.run(text)[0] and saved(w) == ["a@x"]


@pytest.mark.parametrize("way", ["run", "approve"])
@pytest.mark.parametrize("after", [False, True])
def test_e13_t01_c3_an_interruption_at_any_point_costs_nobody_an_email(way, after):
    for moment in range(1, 60):
        w, asked = world(), []
        mortal = Mortal(w, moment, after)
        w.env.ask = lambda question: asked.append(question) or "y"
        give = (lambda: w.run(two())) if way == "run" else (lambda: (w.prepare(two()), w.approve(two())))
        try:
            give()
            break
        except Killed:
            mortal.left = 0
        asked.clear()
        give()
        twice = {one for one in mail(w) if mail(w).count(one) > 1}
        assert set(mail(w)) == both("Ada", "Ben", "Cem"), (way, after, moment)
        doubt = [question for question in asked if "nobody knows whether it arrived" in question]
        assert all(any(to in question for question in doubt) for to, _ in twice), (way, after, moment)
    assert 12 < moment < 59


@pytest.mark.parametrize("name", ["docs/language/spec.md", "docs/language/overview.md", "docs/language/verbs.md",
                                  "docs/language/libraries.md", "docs/skills/writing-kostur-tasks/SKILL.md"])
def test_e13_t01_c4_the_documents_say_what_a_save_after_a_send_holds(name):
    text = re.sub(r"\s+", " ", (ROOT / name).read_text("utf-8"))
    if name.endswith("spec.md"):
        assert "it also holds the rows of B05" in text
    else:
        assert re.search(r"`Save` after (a `Send email`|it) (therefore )?(also )?(holds|writes)[^.]*\b(them|those|rows)\b", text)
