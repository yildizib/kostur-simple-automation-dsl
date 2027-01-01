"""`Send without asking`: what goes out without a question, and what never does (spec 12.6, E11-T08)."""
import json
import re
from dataclasses import replace
from datetime import date
from types import SimpleNamespace

import pytest

from kostur import cli, pending, scheduler
from kostur.compiler import Host
from kostur.drivers import DriverFault
from kostur.env import LocalEnvironment
from kostur.explain import explain
from kostur.history import PATH as HISTORY
from tests import patterns
from tests.memory import World, task
from tests.spec_tables import ROOT

HEAD = "ad|adres|tutar"
TEAM = [HEAD, "Ali|ali@x|10", "Can|can@x|20"]
GROWN = [*TEAM, "Ece|ece@x|30"]
WAITING, APPROVED = ".kostur/pending/t.task.json", ".kostur/approved/t.task.json"
ONCE = "once per ad every 1 days"


def send(last="Send without asking Post, at most 5", how=ONCE, body="ad", use="a.mem, Post", steps="", imports="mem, post"):
    return task(f"Open a.mem\n{steps}Post {how}\n  to adres\n  body {body}", imports, use, last)


TEXT = send()


def world(rows=TEAM, answers=("y",) * 9, **more):
    return World({"a.mem": rows}, answers=list(answers), **more)


def on(w, day, rows=None):
    w.env._today = date(2027, 1, day)
    if rows:
        w.env.files["a.mem"] = w.pack(rows)


def approved(rows=TEAM, text=TEXT):
    """A world in which a person approved the first run on 4 January."""
    w = world()
    on(w, 4, rows)
    good, _, _ = w.run(text)
    assert good and len(w.env.asked) == 1
    w.sent.clear(), w.env.asked.clear(), w.env.shown.clear()
    return w


def waits(w):
    return [[m.fields["to"] for m in effect.messages] for one in pending.read(w.env, "t.task", w.drivers) for effect in one.effects]


def to(w):
    return [address for address, _ in w.sent]


# --- the line ------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("last, codes", [
    ("Send without asking Post, at most 5", []),
    ("Send  without\tasking   Post ,at  most 5", []),
    ("Ask me before Post", []),
    ("", ["K311"]),
    ("Ask me before Post\nSend without asking Post, at most 5", ["K319"]),
    ("Ask me before Save\nSend without asking Post, at most 5", ["U01"]),
    ("Send without asking Post, at most 5\nAsk me before Save", ["K103"]),
    ("Send without asking Post", ["K104", "K311"]),
    ("Send without asking Post, at most", ["K104", "K311"]),
    ("Send without asking Post, at most 0", ["K104", "K311"]),
    ("Send without asking Post, at most many", ["K104", "K311"]),
    ("Send without asking Post at most 5", ["K104", "K311"]),
    ("Send without asking at most 5", ["K104", "K311"]),
    ("Send without asking", ["K104", "K311"]),
    ("Send without asking Save, at most 5", ["K107", "K311"]),
    ("Send without asking Send post, at most 5", ["K107", "K311"]),
    ("Send without asking Post, po-St, at most 5", ["K107", "K311"]),
    ("Send without asking Post, sms, at most 5", ["U01"]),
    ("Send without asking Post, at most 5\nSend without asking Post, at most 6", ["K103"]),
])
def test_e11_t08_c1_either_the_question_or_the_line_with_its_limit(last, codes):
    assert sorted(world().codes(send(last))) == codes


def test_e11_t08_c1_the_channel_is_written_without_send():
    w = world()
    w.standard.libs["mail"] = "Library mail\n\nChannel  mail\n  to    text\n  body  text\nNative   send with post\n"
    steps = f"Open a.mem\nSend mail {ONCE}\n  to adres\n  body ad"
    text = task(steps, "mem", "a.mem, Send mail", "Send without asking   mail, at most 5")
    assert w.codes(text) == []
    wrong = w.check(text.replace("mail, at most", "Send mail, at most")).report.errors
    assert any("Write only the channel: Send without asking mail, at most 5" in d.message for d in wrong)
    assert w.codes(text.replace("Send without asking   mail, at most 5", "")) == ["K311"]


def test_e11_t08_c1_the_messages_say_what_to_write():
    both, = world().check(send("Ask me before Post\nSend without asking Post, at most 5")).report.errors
    assert "Delete it from one of them." in both.message
    missing = world().check(send("Send without asking Post")).report.errors
    assert any("Send without asking <channel>, at most <number>" in d.message for d in missing)


def test_e11_t08_c1_a_library_cannot_give_the_permission():
    libs = {"wrap": "Library wrap\nImport post\nStep Notify\n  adres column\n  ad column\nDo\n"
                    "  Post once per ad\n    to adres\n    body ad\n"}
    call = "Open a.mem\nNotify\n  adres adres\n  ad ad"
    w = world(libs=libs)
    assert w.codes(task(call, "mem, wrap", "a.mem, Notify, Post")) == ["K311"]
    assert w.codes(task(call, "mem, wrap", "a.mem, Notify, Post", "Send without asking Post, at most 5")) == []


@pytest.mark.parametrize("place", ["docs/language/overview.md", patterns.GUIDE, "samples/en", "samples/tr"])
def test_e11_t08_c1_documents_guide_and_samples_show_the_line(place):
    path = ROOT / place
    text = patterns.files_in(place, "task") if path.is_dir() else path.read_text("utf-8")
    assert re.search(r"^Send without asking   email, at most [1-9]", text, re.M)


def test_e11_t08_c1_explain_says_it():
    text = explain(world().check(TEXT).program, date(2027, 1, 4))
    assert "Sent without a question: Post, at most 5 in one run." in text and "You are asked the first time" in text


# --- the first run -------------------------------------------------------------------------------------------------------

def test_e11_t08_c2_the_first_run_asks_and_the_next_does_not():
    w = world()
    on(w, 4)
    w.run(TEXT)
    assert len(w.env.asked) == 1 and len(w.sent) == 2
    assert any("Nobody has approved this step since the task was written or changed." in text for text in w.env.shown)
    on(w, 5)
    good, _, runner = w.run(TEXT)
    assert good and len(w.env.asked) == 1 and len(w.sent) == 4
    assert runner.done == ["Post: 2 records sent without a question, to ali@x, can@x"]


def test_e11_t08_c2_the_first_preparation_sends_nothing_and_its_approval_counts():
    w = world()
    on(w, 4)
    first = w.prepare(TEXT)
    assert not w.sent and not w.env.asked and len(first.effects) == 1 and first.unasked == pending.Unasked()
    w.approve(TEXT)
    on(w, 5)
    second = w.prepare(TEXT)
    assert len(w.sent) == 4 and len(w.env.asked) == 1 and not second.effects


def test_e11_t08_c2_a_no_approves_nothing():
    w = world(answers=["n", "n"])
    on(w, 4)
    w.run(TEXT)
    on(w, 5)
    w.prepare(TEXT)
    assert not w.sent and waits(w) == [["ali@x", "can@x"]] and APPROVED not in w.env.files


@pytest.mark.parametrize("text", [send(body="adres"), send("Send without asking Post, at most 6"), TEXT + "# a remark\n"])
def test_e11_t08_c2_after_a_change_of_the_task_it_asks_again(text):
    w = approved()
    on(w, 5)
    w.prepare(text)
    assert not w.sent and waits(w) == [["ali@x", "can@x"]]
    w.approve(text)
    on(w, 6)
    w.prepare(text)
    assert len(w.sent) == 4


def test_e11_t08_c2_after_a_change_of_a_library_it_asks_again():
    lib = "Library own\nStep Top\n  n column\nDo\n  Keep n is not empty\n"
    text = send(steps="Top\n  n ad\n", imports="mem, post, own", use="a.mem, Post, Top")
    w = world(libs={"own": lib})
    assert w.check(text).ok, w.check(text).report.errors
    on(w, 4)
    w.run(text)
    on(w, 5)
    w.prepare(text)
    assert len(w.sent) == 4
    w.env.files["lib/own.lib"] = (lib + "  Show\n").encode()
    on(w, 6)
    w.prepare(text)
    assert len(w.sent) == 4 and waits(w) == [["ali@x", "can@x"]]


def test_e11_t08_c2_the_approval_of_an_old_version_does_not_come_back():
    w = approved()
    on(w, 5)
    w.run(send(body="adres"))
    assert len(w.env.asked) == 1 and len(w.sent) == 2
    on(w, 6)
    w.prepare(TEXT)
    assert len(w.sent) == 2 and waits(w) == [["ali@x", "can@x"]]


@pytest.mark.parametrize("damage", [b"{", b"[]", b"\xff", b'{"version": 1}'])
def test_e11_t08_c2_a_damaged_permission_is_none(damage):
    w = approved()
    w.env.files[APPROVED] = damage
    on(w, 5)
    w.prepare(TEXT)
    assert not w.sent and waits(w) == [["ali@x", "can@x"]]


def test_e11_t08_c2_another_task_file_has_no_permission():
    w = approved()
    on(w, 5)
    w.prepare(TEXT, "copy.task")
    assert not w.sent


# --- addresses -----------------------------------------------------------------------------------------------------------

def test_e11_t08_c3_a_new_address_waits_and_the_others_go_out():
    w = approved()
    on(w, 5, GROWN)
    one = w.prepare(TEXT)
    assert to(w) == ["ali@x", "can@x"] and waits(w) == [["ece@x"]] and not w.env.asked
    assert "  Nobody has approved sending this to ece@x yet. After your yes it goes there without a question." in pending.summary(one)
    w.approve(TEXT)
    assert to(w)[2:] == ["ece@x"] and len(w.env.asked) == 1
    on(w, 6)
    assert not w.prepare(TEXT).effects and len(w.sent) == 6


def test_e11_t08_c3_in_a_run_with_a_person_the_new_address_is_asked_about():
    w = approved()
    on(w, 5, GROWN)
    w.env.answers[:] = ["n"]
    good, codes, _ = w.run(TEXT)
    assert good and to(w) == ["ali@x", "can@x"] and len(w.env.asked) == 1 and "B06" in codes
    assert "Nobody has approved sending this to ece@x yet" in w.env.shown[-1]


def test_e11_t08_c3_the_same_address_in_other_letters_is_approved():
    w = approved()
    on(w, 5, [HEAD, "Ali| ALI@X |10"])
    w.prepare(TEXT)
    assert len(w.sent) == 1 and not waits(w)


def test_e11_t08_c3_an_address_approved_for_one_step_is_new_for_another():
    text = task(f"Open a.mem\nPost {ONCE}\n  to adres\n  body ad\nPost once per adres every 1 days\n  to adres\n  body ad",
                "mem, post", "a.mem, Post", "Send without asking Post, at most 9")
    w = world(answers=["y", "n"])
    on(w, 4)
    w.run(text)
    on(w, 5)
    w.sent.clear()
    w.prepare(text)
    assert [body for _, body in w.sent] == ["Ali", "Can"] and waits(w) == [["ali@x", "can@x"]]


def test_e11_t08_c3_an_address_known_only_from_the_history_is_not_approved():
    w = world()
    on(w, 4)
    w.run(send("Ask me before Post"))
    on(w, 5)
    w.prepare(TEXT)
    assert len(w.sent) == 2 and HISTORY in w.env.files


def test_e11_t08_c3_a_record_that_may_have_arrived_is_asked_about():
    w = approved()
    on(w, 5)
    send_it, w.drivers["post"] = w.drivers["post"], None

    def breaks(fields, context):
        raise KeyboardInterrupt
    w.drivers["post"] = replace(send_it, send=breaks)
    with pytest.raises(KeyboardInterrupt):
        w.prepare(TEXT)
    w.drivers["post"] = send_it
    assert waits(w) == [["ali@x", "can@x"]]  # an interruption loses nothing
    w.prepare(TEXT)
    assert to(w) == ["can@x"] and waits(w) == [["ali@x"]]


def test_e11_t08_c3_many_new_addresses_are_counted():
    text = send("Send without asking Post, at most 9")
    w = approved(text=text)
    on(w, 5, [HEAD, *(f"N{n}|n{n}@x|1" for n in range(7))])
    w.run(text)
    assert "sending this to n0@x, n1@x, n2@x, n3@x, n4@x and 2 more yet" in w.env.shown[-1]


def test_e11_t08_c3_a_step_on_the_ask_me_line_always_asks():
    w = world()
    w.standard.libs["mail"] = "Library mail\n\nStep  Mail\n  to    text\n  body  text\nNative   send with post\n"
    steps = f"Open a.mem\nPost {ONCE}\n  to adres\n  body ad\nMail {ONCE}\n  to adres\n  body ad"
    text = task(steps, "mem, post, mail", "a.mem, Post, Mail", "Ask me before Mail\nSend without asking Post, at most 2")
    on(w, 4)
    w.run(text)
    assert len(w.env.asked) == 2
    assert [one["step"]["step"] for one in json.loads(w.env.files[APPROVED])["steps"]] == ["Post"]
    on(w, 5)
    w.sent.clear()
    one = w.prepare(text)
    assert len(w.sent) == 2 and waits(w) == [["ali@x", "can@x"]]
    assert pending.waits(one) == ["- Mail: 2 records will be sent"]  # no reason: this step asks by its own line


def test_e11_t08_c3_without_a_place_for_the_approval_nothing_is_sent():
    w = world()
    write = w.env.write_bytes

    def full(path, data):
        if path == APPROVED:
            raise OSError("disk full")
        write(path, data)
    w.env.write_bytes = full
    good, codes, _ = w.run(TEXT)
    assert not good and "K503" in codes and not w.sent


# --- the limit -----------------------------------------------------------------------------------------------------------

def test_e11_t08_c4_above_the_limit_nothing_is_sent_and_everything_waits():
    text = send("Send without asking Post, at most 2")
    w = approved(text=text)
    on(w, 5, GROWN)
    one = w.prepare(text)
    assert not w.sent and waits(w) == [["ali@x", "can@x", "ece@x"]]
    assert "This run has 3 records to send, and the task allows at most 2 without a question." in "\n".join(pending.summary(one))
    w.approve(text)
    assert len(w.sent) == 3 and len(w.env.asked) == 1


def test_e11_t08_c4_exactly_the_limit_goes_out():
    text = send("Send without asking Post, at most 2")
    w = approved(text=text)
    on(w, 5)
    w.prepare(text)
    assert len(w.sent) == 2


def test_e11_t08_c4_the_limit_counts_all_steps_together():
    text = task(f"Open a.mem\nPost {ONCE}\n  to adres\n  body ad\nPost once per adres every 1 days\n  to adres\n  body ad",
                "mem, post", "a.mem, Post", "Send without asking Post, at most 3")
    w = world()
    on(w, 4)
    w.run(text)
    on(w, 5)
    w.sent.clear()
    w.prepare(text)
    assert not w.sent and waits(w) == [["ali@x", "can@x"]] * 2


def test_e11_t08_c4_in_a_run_above_the_limit_everything_is_asked_about():
    text = send("Send without asking Post, at most 2")
    w = approved(text=text)
    on(w, 5, GROWN)
    w.env.answers.clear()
    w.run(text)
    assert not w.sent and len(w.env.asked) == 1


# --- older preparations --------------------------------------------------------------------------------------------------

def test_e11_t08_c5_a_record_of_an_older_preparation_is_never_sent_without_a_question():
    w = approved()
    on(w, 5, GROWN)
    w.prepare(TEXT)
    on(w, 6, TEAM)
    w.prepare(TEXT)
    assert to(w) == ["ali@x", "can@x"] * 2 and waits(w) == [["ece@x"]]
    w.env.answers.clear()
    w.approve(TEXT)
    assert len(w.sent) == 4 and len(w.env.asked) >= 1 and waits(w) == [["ece@x"]]


def test_e11_t08_c5_also_not_when_its_addresses_were_approved_since():
    text = send(how="every time")
    w = world()
    on(w, 4)
    w.prepare(text)
    on(w, 5)
    w.run(text)
    assert len(w.sent) == 2
    on(w, 6)
    w.prepare(text)
    assert len(w.sent) == 4 and waits(w) == [["ali@x", "can@x"]]


# --- every time ----------------------------------------------------------------------------------------------------------

def test_e11_t08_c6_every_time_is_warned_about_with_the_line_to_write():
    warning, = world().check(send(how="every time")).report.found
    assert warning.code == "U02" and not warning.is_error and warning.line == 6
    assert "Write instead: Post once per adres every 1 days" in warning.message


def test_e11_t08_c6_without_a_column_the_suggestion_has_a_placeholder():
    text = send(how="every time").replace("to adres", 'to "ali@x"')
    warning, = world().check(text).report.found
    assert "Post once per <column> every 1 days" in warning.message


def test_e11_t08_c6_no_warning_for_a_step_that_asks():
    assert world().codes(send("Ask me before Post", how="every time")) == []


# --- telling the person --------------------------------------------------------------------------------------------------

def test_e11_t08_c7_what_was_sent_to_whom_and_what_waits_is_stored():
    w = approved()
    on(w, 5, GROWN)
    one = w.prepare(TEXT)
    assert one == pending.read(w.env, "t.task", w.drivers)[-1]
    assert pending.summary(one)[:2] == ["- Post: 2 records sent without a question, to ali@x, can@x", "- Post: 1 records will be sent"]


def test_e11_t08_c7_a_failure_is_told_and_the_rest_waits():
    w = approved()
    on(w, 5, GROWN)
    w.fail_after = 1
    one = w.prepare(TEXT)
    assert to(w) == ["ali@x"] and sorted(waits(w)[0]) == ["can@x", "ece@x"] and len(waits(w)) == 1
    assert one == pending.read(w.env, "t.task", w.drivers)[-1]
    assert one.unasked.sent == (("Post", "ali@x"),)
    assert "Post stopped" in one.unasked.stopped and "1 of 2 records are done" in one.unasked.stopped
    assert any(line.startswith("The sending stopped: ") for line in pending.summary(one))
    w.fail_after = None
    w.env.shown.clear()
    w.approve(TEXT)
    assert sorted(to(w)) == ["ali@x", "can@x", "ece@x"] and "Post stopped" in w.env.shown[0]


def test_e11_t08_c7_only_the_reason_is_listed_not_the_other_warnings():
    w = world(rows=[*TEAM, "Ece||30"])
    one = w.prepare(send(body="ad\n  if empty skip and tell me"))
    assert [code for code, _ in one.effects[0].warnings] == ["B14", "B01"]
    assert len(pending.waits(one)) == 2 and "Nobody has approved this step" in pending.waits(one)[1]


def test_e11_t08_c7_missing_settings_are_told_and_nothing_is_sent():
    w = approved()
    on(w, 5)

    def missing(context):
        raise OSError("no settings")
    w.drivers["post"] = replace(w.drivers["post"], prepare=missing)
    one = w.prepare(TEXT)
    assert "no settings" in one.unasked.stopped and not w.sent and waits(w) == [["ali@x", "can@x"]]


def test_e11_t08_c7_a_refused_address_is_told():
    w = approved()
    on(w, 5)
    send_it = w.drivers["post"].send

    def picky(fields, context):
        if fields["to"] == "ali@x":
            raise DriverFault("B04", "the server did not accept ali@x")
        send_it(fields, context)
    w.drivers["post"] = replace(w.drivers["post"], send=picky)
    one = w.prepare(TEXT)
    assert to(w) == ["can@x"] and any("did not accept ali@x" in text for text in one.notices) and not one.effects


@pytest.mark.parametrize("last, told", [
    ("Ask me before Post", "the task is only prepared; nothing is sent"),
    ("Send without asking Post, at most 5", "to the addresses you approved, at most 5 in one run; everything else waits"),
])
def test_e11_t08_c7_schedule_says_what_will_go_out(last, told, tmp_path, monkeypatch, capsys):
    w, calls = world(), []
    system = SimpleNamespace(problem=lambda: None, schedule=lambda *call: calls.append(call), MISSED="", warning=lambda path: None)
    monkeypatch.setattr(scheduler, "current", lambda: system)
    monkeypatch.setattr(cli, "installed_host", lambda folder: Host(LocalEnvironment(folder), w.drivers, w.standard))
    (tmp_path / "a.mem").write_bytes(w.pack(TEAM))
    job = tmp_path / "t.task"
    job.write_text(send(last).replace("Use ", "When every day at 08:00\nUse "), "utf-8")
    assert cli.main(["schedule", str(job)]) == 0 and len(calls) == 1
    assert told in capsys.readouterr().out


@pytest.fixture
def scheduled(tmp_path, monkeypatch, capsys):
    """(run `prepare --notify`, the notifications) for a task file in a real folder, with a sender that only notes."""
    w, shown = world(), []
    monkeypatch.setattr(scheduler, "current", lambda: SimpleNamespace(notify=lambda title, text: shown.append(text)))
    job = tmp_path / "t.task"
    job.write_text(TEXT, "utf-8")
    monkeypatch.setattr(cli, "installed_host", lambda folder: Host(LocalEnvironment(folder), w.drivers, w.standard))

    def prepare(rows):
        (tmp_path / "a.mem").write_bytes(w.pack(rows))
        code = cli.main(["prepare", str(job), "--notify"])
        return code, shown[-1], capsys.readouterr().out
    return w, job, prepare


def test_e11_t08_c7_the_notification_counts_and_the_commands_name_the_addresses(scheduled, monkeypatch, capsys):
    w, job, prepare = scheduled
    assert prepare(TEAM)[1] == "Actions waiting for your approval: 1." and not w.sent
    monkeypatch.setattr("kostur.env.LocalEnvironment.ask", lambda self, question: "y")
    assert cli.main(["approve", str(job)]) == 0 and len(w.sent) == 2
    monkeypatch.setattr("kostur.env.LocalEnvironment.ask", lambda self, question: pytest.fail("nobody is there"))
    monkeypatch.setattr("kostur.env.LocalEnvironment.today", lambda self: date(2999, 1, 1))
    code, notification, out = prepare(GROWN)
    assert code == 0 and len(w.sent) == 4
    assert notification == ("Sent without a question: 2. To see to whom: kostur pending. Actions waiting for your approval: 1.")
    assert "- Post: 2 records sent without a question, to ali@x, can@x" in out and "- Post: 1 records will be sent" in out
    capsys.readouterr()
    assert cli.main(["pending", str(job.parent)]) == 0
    assert "sent without a question, to ali@x, can@x" in capsys.readouterr().out
    monkeypatch.setattr("kostur.env.LocalEnvironment.today", lambda self: date(2999, 1, 3))
    w.fail_after = 5
    code, notification, out = prepare(TEAM)
    assert code == 1 and notification.startswith("The sending stopped. Sent without a question: 1. ")
    assert "The sending stopped: " in out and "bağlantı yok" in out


def test_e11_t08_c7_the_waiting_file_is_true_after_every_record():
    w = approved()
    on(w, 5)
    seen = []
    write = w.env.write_bytes

    def note(path, data):
        write(path, data)
        if path == WAITING:
            last = json.loads(data)["preparations"][-1]
            seen.append((len(last["unasked"]["sent"]), sum(len(e["messages"]) for e in last["effects"])))
    w.env.write_bytes = note
    w.prepare(TEXT)
    assert list(dict.fromkeys(seen)) == [(0, 2), (1, 1), (2, 0)]


def test_e11_t08_c7_pending_names_the_addresses_also_if_only_older_records_wait(scheduled, monkeypatch, capsys):
    w, job, prepare = scheduled
    monkeypatch.setattr("kostur.env.LocalEnvironment.ask", lambda self, question: "y")
    for day, rows in ((1, TEAM), (3, GROWN), (5, TEAM)):
        monkeypatch.setattr("kostur.env.LocalEnvironment.today", lambda self, day=day: date(2999, 1, day))
        prepare(rows)
        if day == 1:
            assert cli.main(["approve", str(job)]) == 0
    capsys.readouterr()
    assert cli.main(["pending", str(job.parent)]) == 0
    out = capsys.readouterr().out
    assert "- Post: 2 records sent without a question, to ali@x, can@x" in out and "1 records will be sent (prepared on 03.01.2999)" in out
