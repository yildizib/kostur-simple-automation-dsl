"""Preparations that wait beside each other (spec 12.4, E11-T07)."""
import json
import os
from datetime import date

import pytest

from kostur import approval, cli, pending
from kostur.compiler import Host
from kostur.env import LocalEnvironment
from kostur.errors import Fault
from tests.memory import World, task

WAITING = ".kostur/pending/t.task.json"
HEAD = "ad|adres|tutar"
OLD = [HEAD, "Ali|ali@x|10", "Can|can@x|20"]
NEW = [HEAD, "Ali|ali@y|11", "Ece|ece@x|30"]


def send(how="once per ad", extra="Ask me before Post", body="ad"):
    return task(f"Open a.mem\nPost {how}\n  to adres\n  body {body}", "mem, post", "a.mem, Post", extra)


def save(name="out.mem", ask="Ask me before Save"):
    return task(f"Open a.mem\nSave as {name}", "mem", "a.mem, out.mem, OUT.mem", ask)


def prepared(*days, answers=("y",) * 9):
    """A world in which the task was prepared on each day: (day of January, rows, task)."""
    w = World({"a.mem": OLD}, answers=list(answers))
    for day, rows, text in days:
        on(w, day, rows)
        w.prepare(text)
    return w


def on(w, day, rows=None):
    w.env._today = date(2027, 1, day)
    if rows:
        w.env.files["a.mem"] = w.pack(rows)


def waiting(w):
    """(day, what waits) of every preparation, the newest last."""
    return [(one.day.day, [[m.fields["to"] for m in e.messages] if hasattr(e, "messages") else e.file for e in one.effects])
            for one in pending.read(w.env, "t.task", w.drivers)]


def asked(w):
    return [question.split("\n")[0] for question in w.env.asked]


def screens(w):
    return [text for text in w.env.shown if "Prepared on" in text]


# --- once per -----------------------------------------------------------------------------------------------------------

def test_e11_t07_c1_a_new_record_takes_the_place_of_the_one_with_the_same_key():
    w = prepared((4, OLD, send()), (11, NEW, send()))
    assert waiting(w) == [(4, [["can@x"]]), (11, [["ali@y", "ece@x"]])]
    w.approve(send())
    assert [address for address, _ in w.sent] == ["ali@y", "ece@x", "can@x"]


def test_e11_t07_c1_the_key_is_compared_as_in_the_history():
    w = prepared((4, OLD, send()), (11, [HEAD, " ALI |ali@y|11"], send()))
    assert waiting(w) == [(4, [["can@x"]]), (11, [["ali@y"]])]


def test_e11_t07_c1_a_third_preparation_takes_from_both_and_an_empty_one_is_gone():
    w = prepared((4, OLD, send()), (11, NEW, send()), (18, [HEAD, "Can|can@z|1", "Ece|ece@z|1"], send()))
    assert waiting(w) == [(11, [["ali@y"]]), (18, [["can@z", "ece@z"]])]


def test_e11_t07_c1_another_step_with_the_same_key_keeps_waiting():
    two = task("Open a.mem\nPost once per ad\n  to adres\n  body ad\nPost once per adres\n  to adres\n  body ad",
               "mem, post", "a.mem, Post", "Ask me before Post")
    w = prepared((4, [HEAD, "a@x|a@x|1"], two), (11, [HEAD, "a@x|b@x|1"], two))
    assert waiting(w) == [(4, [["a@x"]]), (11, [["b@x"], ["b@x"]])]


def test_e11_t07_c1_nothing_new_keeps_what_waits():
    w = prepared((4, OLD, send()), (11, [HEAD], send()))
    assert waiting(w) == [(4, [["ali@x", "can@x"]]), (11, [])]
    w.approve(send())
    assert len(w.sent) == 2 and "Nothing is waiting for approval." not in w.env.shown


# --- asked about separately ----------------------------------------------------------------------------------------------

def test_e11_t07_c2_an_older_record_is_asked_about_separately_with_its_date_and_the_remark():
    w = prepared((4, OLD, send()), (11, NEW, send()))
    on(w, 12)
    w.approve(send())
    last, older = screens(w)
    assert "Prepared on 11.01.2027." in last and "older preparation" not in last
    assert "Prepared on 04.01.2027." in older
    assert "This is from an older preparation, of 04.01.2027. The situation may have changed since then" in older
    assert len(w.env.asked) == 2


def test_e11_t07_c2_the_last_comes_first_then_the_newest_of_the_older_ones():
    w = prepared((4, OLD, send()), (11, [HEAD, "Ece|ece@x|1"], send()), (18, [HEAD, "Zed|zed@x|1"], send()))
    w.approve(send())
    assert [address for address, _ in w.sent] == ["zed@x", "ece@x", "ali@x", "can@x"]


def test_e11_t07_c2_a_no_to_the_older_one_leaves_it_and_sends_the_last():
    w = prepared((4, OLD, send()), (11, NEW, send()), answers=["y", "n", "n"])
    runner, good = w.approve(send())
    assert good and [address for address, _ in w.sent] == ["ali@y", "ece@x"]
    assert waiting(w) == [(4, [["can@x"]]), (11, [])] and "B06" in [d.code for d in runner.ctx.report.sorted()]


def test_e11_t07_c2_an_older_record_that_was_sent_since_is_not_asked_about():
    w = prepared((4, OLD, send()), (11, [HEAD, "Ece|ece@x|1"], send()))
    on(w, 11, OLD)
    w.run(send())
    w.env.asked.clear()
    runner, good = w.approve(send())
    assert good and len(w.sent) == 3 and len(w.env.asked) == 1
    assert "B05" in [d.code for d in runner.ctx.report.sorted()]
    assert waiting(w) == [(11, [])]


def test_e11_t07_c2_a_failure_stops_before_the_older_one():
    w = prepared((4, OLD, send()), (11, NEW, send()))
    w.fail_after = 1
    runner, good = w.approve(send())
    assert not good and len(w.env.asked) == 1 and "K503" in [d.code for d in runner.ctx.report.sorted()]
    assert waiting(w) == [(4, [["can@x"]]), (11, [["ece@x"]])]


def test_e11_t07_c2_notices_of_the_last_are_shown_also_when_only_an_older_one_waits():
    w = prepared((4, OLD, send()))
    w.env.files[WAITING + ".kept"] = w.env.files[WAITING]
    data = json.loads(w.env.files[WAITING])
    data["preparations"].append({**data["preparations"][0], "day": "2027-01-11", "effects": [], "notices": ["Look at this."]})
    w.env.files[WAITING] = json.dumps(data).encode()
    w.approve(send())
    assert any("Notices from the preparation of 11.01.2027:\nLook at this." in text for text in w.env.shown) and len(w.sent) == 2


# --- every time, and files -----------------------------------------------------------------------------------------------

def test_e11_t07_c3_with_every_time_both_wait_and_each_is_asked_about_with_its_date():
    text = send("every time")
    w = prepared((4, OLD, text), (11, OLD, text))
    assert waiting(w) == [(4, [["ali@x", "can@x"]]), (11, [["ali@x", "can@x"]])]
    w.approve(text)
    last, older = screens(w)
    assert "Prepared on 11.01.2027." in last and "Prepared on 04.01.2027." in older
    assert len(w.env.asked) == 2 and len(w.sent) == 4


def test_e11_t07_c3_of_a_file_only_the_newest_version_waits():
    w = prepared((4, OLD, save()), (11, NEW, save()))
    assert waiting(w) == [(11, ["out.mem"])]
    w.approve(save())
    assert w.rows("out.mem")[1:] == [row.split("|") for row in NEW[1:]]


def test_e11_t07_c3_a_file_that_the_new_preparation_writes_does_not_wait_any_more():
    w = prepared((4, OLD, save()), (11, NEW, save(ask="")))
    assert waiting(w) == [(11, [])] and w.rows("out.mem")[1:] == [row.split("|") for row in NEW[1:]]


def test_e11_t07_c3_another_file_keeps_waiting():
    w = prepared((4, OLD, save("OUT.mem")), (11, NEW, save()))
    assert waiting(w) == [(4, ["OUT.mem"]), (11, ["out.mem"])]


def test_e11_t07_c3_two_names_of_one_real_file_are_one_file(tmp_path):
    (tmp_path / "real").mkdir()
    os.symlink(tmp_path / "real", tmp_path / "link")
    world = World()
    env = LocalEnvironment(tmp_path)
    host = Host(env, world.drivers, world.standard)
    (tmp_path / "a.mem").write_bytes(World.pack(OLD))
    try:
        for name in ("real/out.mem", "link/out.mem"):
            text = task(f"Open a.mem\nSave as {name}", "mem", f"a.mem, {name}", "Ask me before Save")
            assert not approval.prepare("t.task", text.encode(), host).failure
        (only,) = pending.read(env, "t.task", world.drivers)
    finally:
        env.unlock()
    assert [effect.file for effect in only.effects] == ["link/out.mem"]


# --- the task changed ----------------------------------------------------------------------------------------------------

def changed(answers):
    return prepared((4, OLD, send()), (11, [HEAD, "Ece|ece@x|30"], send(body="adres")), answers=answers)


def test_e11_t07_c4_records_of_a_changed_task_cannot_be_approved_and_a_yes_deletes_them():
    w = changed(["y", "y"])
    runner, good = w.approve(send(body="adres"))
    assert good and w.sent == [("ece@x", "ece@x")]
    (shown,) = [text for text in w.env.shown if "old form" in text]
    assert shown.startswith("2 records from 04.01.2027 wait in their old form.") and "can no longer be approved" in shown
    assert asked(w)[-1] == "Delete them? [y/n/list] "
    assert waiting(w) == [(11, [])] and "deleted: 2 records from 04.01.2027" in runner.done


@pytest.mark.parametrize("answer", ["n", "", "maybe", None])
def test_e11_t07_c4_nothing_is_deleted_without_a_yes(answer):
    w = changed(["y"] + ([] if answer is None else [answer]))
    runner, good = w.approve(send(body="adres"))
    assert good and len(w.sent) == 1 and waiting(w) == [(4, [["ali@x", "can@x"]]), (11, [])]
    assert not any(text.startswith("deleted") for text in runner.done)


def test_e11_t07_c4_the_list_shows_every_old_record():
    w = changed(["y", "list", "n"])
    w.approve(send(body="adres"))
    assert "ali@x" in w.env.shown[-1] and "can@x" in w.env.shown[-1] and asked(w)[-2:] == ["Delete them? [y/n/list] "] * 2


def test_e11_t07_c4_without_a_terminal_the_file_is_byte_identical():
    w = changed([])
    before = w.env.files[WAITING]
    w.approve(send(body="adres"))
    assert w.env.files[WAITING] == before and not w.sent


def test_e11_t07_c4_a_change_after_the_last_preparation_is_k510_for_all():
    w = prepared((4, OLD, send()), (11, NEW, send()))
    before = w.env.files[WAITING]
    with pytest.raises(Fault) as caught:
        w.approve(send(body="adres"))
    assert caught.value.code == "K510" and w.env.files[WAITING] == before and not w.env.asked


# --- failures and interruptions ------------------------------------------------------------------------------------------

def test_e11_t07_c5_a_failed_preparation_is_told_and_what_waits_can_still_be_approved():
    w = prepared((4, OLD, send()), (11, ["ad|tutar", "Ali|1"], send()))
    assert waiting(w) == [(4, [["ali@x", "can@x"]]), (11, [])]
    _, good = w.approve(send())
    assert good and len(w.sent) == 2
    assert w.env.shown[0].startswith("The last preparation failed, but something waits from before:\n  ")


def test_e11_t07_c5_a_second_failure_and_a_later_success_keep_what_waits():
    w = prepared((4, OLD, send()), (11, ["ad|tutar"], send()), (12, ["ad|tutar"], send()), (13, NEW, send()))
    assert waiting(w) == [(4, [["can@x"]]), (13, [["ali@y", "ece@x"]])]


def test_e11_t07_c5_a_preparation_that_fails_after_a_written_file_deletes_nothing(monkeypatch):
    both = task("Open a.mem\nSave as out.mem\nSave as two.mem", "mem", "a.mem, out.mem, two.mem")
    w = prepared((4, OLD, save()))
    write = w.env.write_bytes

    def full(path, data):
        if path == "two.mem":
            raise OSError("disk full")
        write(path, data)
    monkeypatch.setattr(w.env, "write_bytes", full)
    assert w.prepare(both).failure and "out.mem" in w.env.files
    assert waiting(w) == [(4, ["out.mem"]), (4, [])]


def test_e11_t07_c5_an_unexpected_exception_deletes_nothing(monkeypatch):
    w = prepared((4, OLD, send()))
    monkeypatch.setattr("kostur.approval.compute_task", lambda *args: 1 / 0)
    assert w.prepare(send()).failure and waiting(w)[0] == (4, [["ali@x", "can@x"]])


def test_e11_t07_c5_an_interrupted_write_leaves_the_old_content(tmp_path, monkeypatch):
    world = World()
    env = LocalEnvironment(tmp_path)
    host = Host(env, world.drivers, world.standard)
    (tmp_path / "a.mem").write_bytes(World.pack(OLD))
    try:
        approval.prepare("t.task", send().encode(), host)
        before = (tmp_path / WAITING).read_bytes()

        def interrupted(*args):
            raise KeyboardInterrupt
        (tmp_path / "a.mem").write_bytes(World.pack(NEW))
        with monkeypatch.context() as patch:
            patch.setattr("kostur.env.os.replace", interrupted)
            with pytest.raises(KeyboardInterrupt):
                approval.prepare("t.task", send().encode(), host)
        assert (tmp_path / WAITING).read_bytes() == before
        approval.prepare("t.task", send().encode(), host)
        assert sum(len(e.messages) for one in pending.read(env, "t.task", world.drivers) for e in one.effects) == 3
    finally:
        env.unlock()


def test_e11_t07_c5_a_disk_that_cannot_be_written_is_k503_and_loses_nothing(monkeypatch):
    w = prepared((4, OLD, send()))
    before = w.env.files[WAITING]

    def full(path, data):
        raise OSError("disk full")
    monkeypatch.setattr(w.env, "write_bytes", full)
    with pytest.raises(Fault) as caught:
        w.prepare(send())
    assert caught.value.code == "K503" and w.env.files[WAITING] == before


@pytest.mark.parametrize("damage", [b"{", b"[]", b'{"preparations": []}', b'{"effects": []}', b"\xff"])
def test_e11_t07_c5_a_damaged_file_is_kept_and_told(damage):
    w = prepared((4, OLD, send()))
    for number, name in enumerate([WAITING + ".damaged", WAITING + ".damaged-2"], 1):
        w.env.files[WAITING] = damage
        one = w.prepare(send())
        assert w.env.files[name] == damage and any(name in text for text in one.notices), number
    assert pending.names(w.env) == ["t.task"]
    w.approve(send())
    assert len(w.sent) == 2 and any(".damaged-2" in text for text in w.env.shown)


def test_e11_t07_c5_a_damaged_file_is_told_also_when_the_preparation_fails():
    w = prepared((4, OLD, send()))
    w.env.files[WAITING] = b"{"
    on(w, 11, ["ad|tutar"])
    w.prepare(send())
    with pytest.raises(approval.NotReady) as caught:
        w.approve(send())
    assert WAITING + ".damaged" in str(caught.value)


# --- the command line ----------------------------------------------------------------------------------------------------

def test_e11_t07_c5_prepare_and_pending_tell_the_failure_and_what_waits(tmp_path, capsys):
    (tmp_path / "a.csv").write_text("ad,tutar\nAli,1\n", encoding="utf-8")
    job = tmp_path / "t.task"
    job.write_text("Test\nUse a.csv, out.csv\nDo\n  Open a.csv\n  Save as out.csv\nAsk me before Save\n", encoding="utf-8")
    assert cli.main(["prepare", str(job)]) == 0
    capsys.readouterr()
    (tmp_path / "a.csv").unlink()
    assert cli.main(["prepare", str(job)]) == 1
    out, err = capsys.readouterr()
    assert "The preparation failed" in err and "Still waiting from before:\n- " in out and "out.csv" in out and "(prepared on " in out
    assert cli.main(["pending", str(tmp_path)]) == 0
    out = capsys.readouterr().out
    assert "The preparation failed:" in out and "out.csv" in out and out.count("(prepared on ") == 2
