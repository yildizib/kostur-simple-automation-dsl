"""E11-T09: a test for each criterion of epic E11; the separate calculation is in `tests/courses.py`."""
import re
from collections import Counter
from copy import deepcopy
from dataclasses import replace
from functools import cache

import pytest

from kostur import approval, history, pending, permission, runner
from kostur.errors import Fault
from tests import courses, patterns, test_docs, test_samples
from tests.memory import World, task
from tests.spec_tables import ROOT
from tests.test_history_corrections import Killed, Mortal

COURSES, CHUNK, STOPPED = 1000, 100, 120
HEAD = "ad|adres|no"
SITUATIONS = (
    "every time", "once per ad", "once per ad every n days", "sent again after its days", "skipped, sent before",
    "skipped, in other letters",
    "a late preparation", "a late approval", "an older preparation", "replaced by a newer record", "refused in a run",
    "refused, still waiting",
    "deleted", "list", "no terminal", "the task changed after the preparation", "an older form", "approval of another version",
    "without a question", "without a question, in other letters", "a new address", "above the limit")


def give(w, course, event):
    """The command of one event. (e-mails that arrived, number of questions, the code if the command did nothing)"""
    w.env._today = event.day
    w.env.files["a.mem"] = w.pack([HEAD, *("|".join(map(str, row)) for row in event.rows)])
    w.env.answers[:] = event.answers
    w.sent.clear(), w.env.asked.clear()
    refused = ""
    try:
        getattr(w, event.action)(course.text(event.version))
    except approval.NotReady:
        refused = "nothing"
    except Fault as fault:
        refused = fault.code
    return list(w.sent), len(w.env.asked), refused


def still_waits(w):
    return [(one.day, [[m.fields["to"] for m in effect.messages] for effect in one.effects])
            for one in pending.read(w.env, "t.task", w.drivers)]


def compare(seed):
    """Plays one course in both ways; the situations that the separate calculation met."""
    course = courses.generate(seed)
    w, calculation = World({"a.mem": [HEAD]}), courses.Calculation(course)
    for number, event in enumerate(course.events):
        want = calculation.play(event)
        found = (*give(w, course, event), still_waits(w))
        wanted = (want.sent, want.questions, want.refused, calculation.still_waits())
        assert found == wanted, f"seed {seed}, event {number}: {event}\n{course.text(event.version)}"
    return calculation.seen


@cache
def situations():
    return sum(map(compare, range(COURSES)), Counter())


# E11-C1, E11-T09-C1, E11-T09-C2: the comparison

@pytest.mark.parametrize("start", range(0, COURSES, CHUNK))
def test_e11_c1_who_gets_which_email_on_which_day_is_what_a_separate_calculation_says(start):
    for seed in range(start, start + CHUNK):
        compare(seed)


def test_e11_t09_c1_every_situation_is_there():
    seen = situations()
    assert {name: seen[name] for name in SITUATIONS if seen[name] < 50} == {}
    assert set(seen) == {*SITUATIONS, "run", "prepare", "approve"}


def test_e11_t09_c2_the_calculation_uses_nothing_of_kostur():
    assert not re.search(r"^\s*(from|import) .*(kostur|tests)", (ROOT / "tests/courses.py").read_text("utf-8"), re.M)
    assert COURSES >= 500 and all(len({event.day for event in courses.generate(seed).events}) > 1 for seed in range(COURSES))


@pytest.mark.parametrize("owner, name, wrong", [
    (history.History, "already_sent", lambda self, identity, key, planned, every_days: False),
    (history, "planned_day", lambda when, today: today),
    (pending, "without_replaced", lambda old, new, written, identity: old),
    (permission, "same", str),
    (permission.Permission, "_holds_for", lambda self, effect: False),
    (runner, "yes", lambda answer: answer is not None),
])
def test_e11_t09_c2_a_wrong_rule_is_found(monkeypatch, owner, name, wrong):
    monkeypatch.setattr(owner, name, wrong)
    if name in ("planned_day", "yes"):
        monkeypatch.setattr(approval, name, wrong)
    if name == "planned_day":
        monkeypatch.setattr("kostur.engine.planned_day", wrong)
    with pytest.raises(AssertionError, match="seed "):
        situations.__wrapped__()


# E11-C2: sending stopped at every point

def unsure(question):
    return "nobody knows whether it arrived" in question


def careful(w, asked):
    """Yes to everything, but nothing that may have arrived is sent again."""
    def ask(question):
        asked.append(question)
        return "n" if unsure(question) or question.startswith("Did they arrive?") or "Delete this?" in question else "y"
    w.env.ask = ask


def places_to_stop():
    """(seed, course, event, files before it, the e-mails it sends if everybody says yes) for courses with an event that sends several."""
    seed = found = 0
    while found < STOPPED:
        course, seed = courses.generate(seed), seed + 1
        w, calculation, last = World({"a.mem": [HEAD]}), courses.Calculation(course), None
        for event in course.events:
            agreed, trial = replace(event, answers=("y",) * 40), deepcopy(calculation)
            sent = trial.play(agreed).sent
            if event.action == "prepare":
                sent = sent + trial.play(replace(agreed, action="approve")).sent
            if len(sent) > 1:
                last = agreed, dict(w.env.files), sent
            calculation.play(event)
            give(w, course, event)
        if last:
            found += 1
            yield seed - 1, course, *last


def stopped(course, event, files, moment, after):
    """(world, True if the program ended there, what had arrived)"""
    w = World()
    w.env.files.update(files)
    careful(w, [])
    mortal = Mortal(w, moment, after)
    try:
        give(w, course, event)
        ended = False
    except Killed:
        ended = True
    mortal.left = 0  # from now on it lives
    return w, ended, list(w.sent)


def once_per(course, sent):
    return [one for one in sent if course.steps[int(one[1][-1])].key]


def forgotten(course, wanted, arrived, before):
    """Who should have got an e-mail and did not. With `once per` another record of the same person, which waited from before, is enough.

    `before` arrived before the command was given again. Then a step with `once per` leaves those people out, and the step after it does not
    see their rows (spec 13.2), so what the second step had for them is not counted here.
    """
    def known(one):
        _, name, _, step = one[1].split()
        return (name.lower(), step) if course.steps[int(step)].key else one
    served = {known(one) for one in arrived}
    left_out = {(known(one)[0], int(one[1][-1])) for one in once_per(course, before)}
    return {address for address, text in wanted if known((address, text)) not in served
            and not any((text.split()[1].lower(), step) in left_out for step in range(int(text[-1])))}


def test_e11_c2_sending_stopped_at_every_point_sends_nothing_twice_without_a_question():
    stops, questions, actions = 0, 0, Counter()
    for seed, course, event, files, wanted in places_to_stop():
        for after in (False, True):
            moment = 1
            while True:
                w, ended, arrived = stopped(course, event, files, moment, after)
                if not ended:
                    break
                asked, about = [], f"seed {seed}, {event}, stopped at {moment}, {after}\n{course.text(event.version)}"
                careful(w, asked)
                if event.action != "run":  # what waits goes out once, with every way of repeating
                    arrived += give(w, course, replace(event, action="approve"))[0]
                    assert len(set(arrived)) == len(arrived), about
                before = list(arrived) if event.action != "approve" else []
                if event.action != "approve":  # the command again: a new run, so only `once per` counts
                    arrived += give(w, course, event)[0]
                    if event.action == "prepare":
                        arrived += give(w, course, replace(event, action="approve"))[0]
                    repeated = once_per(course, arrived)
                    assert len(set(repeated)) == len(repeated), about
                doubt = [question for question in asked if unsure(question)]
                assert all(any(address in question for question in doubt) for address in forgotten(course, wanted, arrived, before)), about
                stops, questions, moment = stops + 1, questions + bool(doubt), moment + 1
                actions[event.action] += 1
    assert stops > 2000 and questions > 300, (stops, questions)
    assert min(actions[name] for name in ("run", "prepare", "approve")) > 100, actions


# E11-C3, E11-T09-C3: what no longer works

LETTER = '\n  to who\n  subject "x"\n  body "y"'
SEND = ("mem", "a.mem, Send email", "Ask me before Send email")


@pytest.mark.parametrize("text, code, advice", [
    (task("Open a.mem", "mem, email"), "K610", "Write: Import mem; where 'Email' stood in Do, write: Draft email"),
    (task("Open a.mem", "mem, smtp"), "K610",
     "Write: Import mem; where 'Email' stood, in Use, in Do and after 'Ask me before', write: Send email"),
    (task(f"Open a.mem\nEmail once per who{LETTER}", "mem", "a.mem, Email", "Ask me before Email"), "K201",
     "To see what would be sent, write: Draft email; to really send: Send email"),
    (task(f"Open a.mem\nSend email once per who{LETTER}", *SEND[:2], SEND[2] + "\nProblem\n  empty who skip and tell me"), "K104",
     "Write this as a line under 'Send <channel>' or 'Draft <channel>' instead, next to its fields:  if empty  skip and tell me"),
    (task(f"Open a.mem\nSend email{LETTER}", *SEND), "K203",
     "Send email once per <column>  or  Send email once per <column> every <n> days  or  Send email every time"),
])
def test_e11_c3_e11_t09_c3_an_old_form_is_refused_with_what_to_write(text, code, advice):
    w = World({"a.mem": ["who", "a@x"]})
    w.standard.libs["smtp"] = (ROOT / "libs/smtp/smtp.lib").read_text("utf-8")
    found = [d.message for d in w.check(text).report.errors if d.code == code]
    assert any(advice in message for message in found), [str(d) for d in w.check(text).report.sorted()]


# E11-C4, E11-T09-C3: the documents and the samples show every form

def test_e11_c4_e11_t09_c3_every_form_of_sending_is_in_the_documents_the_guide_and_the_samples():
    sending = {form.text for rule in ("send", "draft") for form in patterns.forms(start=rule)}
    assert {"Send <channel> <repeat>", "once per <column>"} <= sending and any("skip and tell me" in text for text in sending), sending
    assert sending <= {form.text for form in patterns.forms()}
    assert patterns.missing(patterns.texts()) == []
    for last in ("ask-me", "unasked"):
        assert patterns.forms(start=last) and patterns.missing(patterns.head_texts(), last) == []


def test_e11_c4_every_example_parses():
    for example in test_docs.FOUND:
        test_docs.test_e02_t03_c2_example_parses(*example.values)


SENDING = [p for p in test_samples.TASKS if re.search(r"^ +(Send|Draft) ", p.read_text("utf-8"), re.M)]


@pytest.mark.parametrize("path", SENDING, ids=lambda p: p.stem)
def test_e11_c4_every_sample_that_sends_or_drafts_gives_its_kept_result(path, tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(test_samples.env, "date", test_samples.Day)
    monkeypatch.setattr(test_samples, "UPDATE", False)
    test_samples.test_sample(path, tmp_path, capsys, monkeypatch)


# E11-T09-C4: no document describes the old rules

CURRENT = [p for p in [ROOT / "README.md", ROOT / "libs/README.md", ROOT / "samples/README.md", *sorted((ROOT / "docs").rglob("*.md"))]
           if not re.search(r"/docs/(plan|superpowers|release-notes|architecture/adr)/|/(SESSIONS|MEMORY|session)\.md$", p.as_posix())]
OLD_RULES = {
    "an import for e-mail": r"(?m)^(?!.*(K610|known without an import|no `Import smtp`)).*\bImport\b[^|`\n]*\b(email|smtp)\b",
    "the step Email": r"(?m)^ +Email\b|\bAsk me +before +Email\b|^Use .*[ ,]Email\b",
    "the section Problem": r"(?m)^Problem\b",
    "sending without saying how often": r"(?m)^ +Send email *$",
    "a preparation that replaces the one before":
        r"(?i)new preparation (replaces|deletes|overwrites)|replaces the (waiting|last|previous|old) preparation",
    "a question before every e-mail":
        r"(?i)never sends without|`Send email` does not run without approval|always asks before (it sends|sending)",
}


@pytest.mark.parametrize("rule", OLD_RULES)
def test_e11_t09_c4_no_document_describes_the_old_rules(rule):
    found = [f"{path.relative_to(ROOT)}: {m[0].strip()}" for path in CURRENT for m in re.finditer(OLD_RULES[rule], path.read_text("utf-8"))]
    assert found == []


def test_e11_t09_c3_every_epic_criterion_has_a_test():
    """Each criterion that the plan names has a test that carries its ID; C5 is read by the developer."""
    plan = (ROOT / "docs/plan/E11-sending-and-approval/epic.md").read_text("utf-8")
    assert set(re.findall(r"\bE11-C(\d+)\b(?! \[manual\])", re.sub(r"(?m)^- Proof.*$", "", plan))) >= {"1", "2", "3", "4"}
    for number in "1234":
        assert any(name.startswith(f"test_e11_c{number}_") for name in globals()), number
