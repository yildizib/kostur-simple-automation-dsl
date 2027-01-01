"""`Draft <channel>`: what would be sent, shown or written, and never sent (spec 13.4)."""
import pytest

from kostur import ast
from kostur.explain import explain
from kostur.parser import parse_task
from tests.memory import task
from tests.test_send_channel import LETTER, SEND, messages, shipped, world

DRAFT = SEND.replace("Send letter once per who", "Draft letter")
TO_FILE = DRAFT.replace("Draft letter", "Draft letter as d.mem")
FILES = "a.mem, d.mem"
ROWS = [["to", "body", "last sent"], ["a@x", "Hello a@x", ""], ["b@x", "Hello b@x", ""]]


def no_post(w):
    """Sending, and even getting ready for it, fails the test."""
    def never(*_):
        raise AssertionError("a draft must not reach the driver")
    object.__setattr__(w.drivers["post"], "send", never)
    object.__setattr__(w.drivers["post"], "prepare", never)
    return w


# C1

def test_e11_t02_c1_drafts_are_shown_and_nothing_is_asked_or_sent():
    w = no_post(world())
    before = dict(w.env.files)
    good, codes, runner = w.run(task(DRAFT, "mem", "a.mem"))
    assert (good, codes, runner.done) == (True, [], []) and w.env.asked == [] and w.env.files == before
    assert w.env.shown == ["Draft letter: 2 drafts, nothing is sent\n"
                           "    to: a@x\n    body: Hello a@x\n\n    to: b@x\n    body: Hello b@x\n"]


def test_e11_t02_c1_a_draft_shows_what_sending_would_send():
    steps = "Open a.mem\nDraft letter\n  to who\n  body \"{n}\""
    w = world()
    w.env.files["a.mem"] = w.pack(["who|n", "a@x|1", "no address|2", "|3"])
    good, codes, _ = w.run(task(steps, "mem", "a.mem", "Problem who is empty: skip and tell me"))
    assert good and codes == ["B01", "B04"] and w.env.shown[0].startswith("Draft letter: 1 drafts") and w.sent == []
    assert "no address" not in w.env.shown[0]


def test_e11_t02_c1_a_draft_keeps_no_history():
    w = world()
    for _ in range(2):
        w.run(task(DRAFT, "mem", "a.mem"))
    assert w.env.shown[0] == w.env.shown[1]
    assert w.run(task(SEND, "mem", "a.mem, Send letter", "Ask me before Send letter"))[0] and len(w.sent) == 2
    history = dict(w.env.files)
    w.run(task(DRAFT, "mem", "a.mem"))
    assert w.env.files == history


@pytest.mark.parametrize("use, extra, line", [("a.mem, Draft letter", "", "Use"), ("a.mem", "Ask me before Draft letter", "Ask me")])
def test_e11_t02_c1_a_draft_in_use_or_ask_me_is_refused(use, extra, line):
    found = messages(world(), task(DRAFT, "mem", use, extra))
    assert [(code, text) for _, code, text in found] == [
        ("K203", f"'Draft letter' sends nothing, so it needs no permission. Delete it from the {line} line.")]


@pytest.mark.parametrize("line, says", [
    ("Draft letter once per who", "A draft counts as sent to nobody, so it has no 'once per'. Write only: Draft letter"),
    ("Draft letter who", "Draft letter as <file>"), ("Draft", "Draft <channel> as <file>"), ("Draft Letter", "Draft <channel> as <file>"),
    ("Draft pigeon", "The known ones: Draft letter"), ("Draft letter as d", "")])
def test_e11_t02_c1_a_wrong_line_is_refused(line, says):
    [(number, code, text)] = messages(world(), task(DRAFT.replace("Draft letter", line), "mem", "a.mem"))
    assert number == 6 and code in ("K203", "K201", "K107") and says in text


def test_e11_t02_c1_the_parser_keeps_the_file():
    found, errors = parse_task(task(TO_FILE, "mem", FILES).encode())
    assert not errors and isinstance(found.steps[1], ast.Word)
    assert (found.steps[1].name, found.steps[1].file, found.steps[1].once_per) == ("Draft letter", "d.mem", None)


def test_e11_t02_c1_explain_says_that_nothing_is_sent():
    w = world()
    for steps, use, place in ((DRAFT, "a.mem", "shown on the screen"), (TO_FILE, FILES, "written to the file d.mem")):
        text = explain(w.check(task(steps, "mem", use)).program, w.env.today())
        assert f"One draft letter is {place} for every row" in text and "Nothing is sent." in text and "may send" not in text
    assert "It may write: d.mem" in text


# C2

def test_e11_t02_c2_drafts_are_written_to_the_file():
    w = no_post(world())
    good, codes, runner = w.run(task(TO_FILE, "mem", FILES))
    assert (good, codes, runner.done) == (True, [], ["d.mem written (2 drafts)"])
    assert w.rows("d.mem") == ROWS and w.env.asked == []


@pytest.mark.parametrize("answer, written", [("y", True), ("n", False), (None, False)])
def test_e11_t02_c2_an_existing_file_is_asked_about(answer, written):
    w = world()
    w.env.files["d.mem"], w.env.answers = b"[]", [answer]
    _, codes, _ = w.run(task(TO_FILE, "mem", FILES))
    assert w.env.asked == ["2 drafts will be written to d.mem. The file exists and will be overwritten. Do you approve? [y/n] "]
    assert (w.rows("d.mem") == ROWS) == written and codes == ([] if written else ["B06"])


def test_e11_t02_c2_as_output_keeps_the_old_file():
    w = world()
    w.env.files["d.mem"] = b"[]"
    good, _, runner = w.run(task(TO_FILE, "mem", "a.mem, d.mem as output"))
    copies = [name for name in w.env.files if name.startswith("old/")]
    assert good and w.env.asked == [] and len(copies) == 1 and w.env.files[copies[0]] == b"[]" and w.rows("d.mem") == ROWS
    assert w.run(task(TO_FILE, "mem", "a.mem, d.mem as output replacing old"))[0]
    assert [name for name in w.env.files if name.startswith("old/")] == copies


@pytest.mark.parametrize("steps, use, code", [
    (TO_FILE, "a.mem", "K310"), (TO_FILE, "a.mem, d.mem as input", "K316"), (TO_FILE.replace("d.mem", "a.mem"), "a.mem", "K312"),
    (TO_FILE + "\nSave as d.mem", FILES, "K313"), (TO_FILE.replace("d.mem", "d.pdf"), "a.mem, d.pdf", "K401"),
    (TO_FILE.replace("d.mem", "../d.mem"), "a.mem", "K402")])
def test_e11_t02_c2_the_rules_of_save_hold(steps, use, code):
    assert world().codes(task(steps, "mem", use)) == [code]


def test_e11_t02_c2_ask_me_before_save_covers_the_file():
    w = world()
    assert w.run(task(TO_FILE, "mem", FILES, "Ask me before Save"))[:2] == (True, []) and len(w.env.asked) == 1


def test_e11_t02_c2_a_prepared_draft_waits_and_is_written_after_the_answer():
    text, w = task(TO_FILE, "mem", FILES, when="every day at 09:00"), no_post(world())
    assert w.prepare(text).effects == () and w.rows("d.mem") == ROWS  # a new file needs no answer
    w.env.files["d.mem"] = b"[]"
    [waiting] = w.prepare(text).effects
    assert waiting.title() == "2 drafts will be written to d.mem" and w.env.files["d.mem"] == b"[]"
    runner, good = w.approve(text)
    assert good and runner.done == ["d.mem written (2 drafts)"] and w.rows("d.mem") == ROWS


# C3

def test_e11_t02_c3_a_scheduled_draft_needs_a_file():
    when = "every day at 09:00"
    [(line, code, text)] = messages(world(), task(DRAFT, "mem", "a.mem", when=when))
    assert (line, code) == (7, "K318") and "Draft letter as <file>" in text and "Use line" in text
    assert world().codes(task(TO_FILE, "mem", FILES, when=when)) == []


# C4

def test_e11_t02_c4_import_email_and_the_step_email_are_refused():
    old = 'Open a.csv\nEmail once per ad\n  to adres\n  subject "x"\n  body "y"'
    for imports, first in (("email", "Delete the Import line; "), ("email, tr", "Write: Import tr; ")):
        found = shipped(task(old, imports, "a.csv, Email", "Ask me before Email"))
        assert found[0] == (2, "K610", f"'Draft email' is known without an import. {first}where 'Email' stood in Do, write: Draft email, "
                            "or Draft email as <file>. It sends nothing, so delete 'Email' from Use and Ask me. "
                            "To really send, write Send email in all three places")
        assert found[1] == (6, "K201", "'Email' is not a known step. To see what would be sent, write: Draft email; "
                            "to really send: Send email")
        assert len(found) == 2


def test_e11_t02_c4_what_the_message_says_works():
    draft = 'Open a.csv\nDraft email{}\n  to adres\n  subject "x"\n  body "y"'
    assert shipped(task(draft.format(""), "tr", "a.csv")) == []
    assert shipped(task(draft.format(" as d.xlsx"), "tr", "a.csv, d.xlsx")) == []


def test_e11_t02_c4_an_own_library_may_have_the_name_of_a_channel():
    own = {"letter": "Library letter\n\nStep Hello\nDo\n  Show\n"}
    w = world(own)
    w.standard.libs["posts"] = w.standard.libs.pop("letter").replace("Library letter", "Library posts")
    assert w.codes(task("Open a.mem\nHello", "mem, letter", "a.mem")) == []
    assert w.codes(task(DRAFT, "mem", "a.mem")) == []


# C5

INSIDE = ("Library remind\n\nStep Remind\n  who column\nDo\n  Draft letter{}\n    to who\n    body \"Hello {{who}}\"\n")
CALL = "Open a.mem\nRemind\n  who who"


def test_e11_t02_c5_a_step_of_a_library_drafts():
    w = no_post(world({"remind": INSIDE.format("")}))
    assert w.run(task(CALL, "mem, remind", "a.mem"))[:2] == (True, [])
    assert w.env.shown[0].startswith("Draft letter: 2 drafts") and w.env.asked == []


def test_e11_t02_c5_a_library_names_no_file():
    w = world({"remind": INSIDE.format(" as d.mem")})
    found = messages(w, task(CALL, "mem, remind", FILES))
    assert [(code, text) for _, code, text in found if code[0] == "K"] == [
        ("K612", "A library writes no file. Write here only 'Draft letter', or draft in the task, after the step of the library.")]


def test_e11_t02_c5_a_scheduled_task_refuses_the_draft_of_a_library():
    w = world({"remind": INSIDE.format("")})
    assert w.codes(task(CALL, "mem, remind", "a.mem", when="every day at 09:00")) == ["K318"]


def test_e11_t02_c5_a_library_cannot_define_draft():
    assert world({"l": "Library l\n\nStep Draft\nDo\n  Show\n"}).codes(task("Open a.mem", "mem, l", "a.mem")) == ["K604"]


def test_e11_t02_c5_an_own_channel_can_be_drafted():
    w = world({"mine": LETTER.replace("Library letter", "Library mine").replace("letter", "fax")})
    assert w.run(task(DRAFT.replace("letter", "fax"), "mem, mine", "a.mem"))[:2] == (True, [])
    assert w.env.shown[0].startswith("Draft fax: 2 drafts")
