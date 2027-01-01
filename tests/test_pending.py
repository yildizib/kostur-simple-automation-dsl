"""Preparing unattended and approving later (spec 12.4), on in-memory files."""
import json
from datetime import date
from decimal import Decimal

import pytest

from kostur import pending
from kostur.approval import NotReady
from kostur.drivers import Driver, DriverFault
from kostur.errors import Fault
from kostur.history import PATH as HISTORY
from tests.memory import World, task

PEOPLE = ["ad|adres|tutar", "Ali|ali@x|10", "Can|can@x|20", "Ece|ece@x|30"]
STEPS = "Open a.mem\nPost once per ad\n  to adres\n  body ad"
WAITING = ".kostur/pending/t.task.json"


def send(steps=STEPS, extra="Ask me before Post", imports="mem, post", use="a.mem, Post"):
    return task(steps, imports, use, extra)


def save(extra="", name="out.mem"):
    return send(f"Open a.mem\nSave as {name}", extra, "mem", f"a.mem, {name}")


def world(rows=PEOPLE, answers=("y",) * 9, **more):
    return World({"a.mem": rows}, answers=list(answers), **more)


def stored(w):
    return json.loads(w.env.files[WAITING])


def test_prepare_sends_nothing_asks_nothing_and_leaves_the_history():
    w = world()
    waiting = w.prepare(send())
    assert not w.sent and not w.env.asked and HISTORY not in w.env.files
    assert [len(e.messages) for e in waiting.effects] == [3] and not waiting.failure


def test_prepare_never_calls_the_driver_prepare():
    w, calls = world(), []
    w.drivers["post"] = Driver("post", params={"to": "text", "body": "text"}, send=w._send, prepare=lambda c: calls.append(c))
    w.prepare(send())
    assert not calls
    w.approve(send())
    assert len(calls) == 1 and len(w.sent) == 3


def test_a_new_save_is_written_and_an_overwriting_or_named_save_is_held():
    w = world()
    w.prepare(save())
    first = w.env.files["out.mem"]
    assert not stored(w)["effects"]
    w.env.files["out.mem"] = b'[["old"]]'
    held = w.prepare(save())
    assert w.env.files["out.mem"] == b'[["old"]]' and [type(e).__name__ for e in held.effects] == ["StoredSave"]
    w.env.files.pop("out.mem")
    held = w.prepare(save("Ask me before Save"))
    assert "out.mem" not in w.env.files and len(held.effects) == 1
    w.approve(save("Ask me before Save"))
    assert w.env.files["out.mem"] == first and not stored(w)["effects"]


def test_every_value_type_survives_the_file():
    fields = pending._encode_value
    for value in ("metin", Decimal("12.50"), date(2026, 1, 2), True, False):
        kind, raw = fields(value)
        assert pending._decode_value(kind, raw) == value and type(pending._decode_value(kind, raw)) is type(value)
    with pytest.raises(ValueError):
        pending._decode_value("number", 5)


def test_stored_values_are_applied_although_the_data_changed():
    w = world()
    w.prepare(send())
    w.env.files["a.mem"] = w.pack(["ad|adres|tutar", "Zed|z@x|1"])
    w.approve(send())
    assert sorted(a for a, _ in w.sent) == ["ali@x", "can@x", "ece@x"] and "a.mem" not in w.reads[w.reads.index("a.mem") + 1:]


@pytest.mark.parametrize("change", ["task", "lib", "libs of libs"])
def test_a_changed_task_or_library_is_k510_and_the_file_is_kept(change):
    w = world(libs={"mine": "Library mine\n\nStep Mark\n  from column\n  Keep from is not empty\n"})
    if change == "libs of libs":
        w.env.files["lib/mine.lib"] = b"Library mine\n\nImport inner\n\nStep Mark\n  from column\n  Keep from is not empty\n"
        w.env.files["lib/inner.lib"] = b"Library inner\n"
    text = send(imports="mem, post, mine")
    w.prepare(text)
    before = w.env.files[WAITING]
    if change == "task":
        text += "\n"
    else:
        w.env.files["lib/inner.lib" if change == "libs of libs" else "lib/mine.lib"] += b"\n"
    with pytest.raises(Fault) as caught:
        w.approve(text)
    assert caught.value.code == "K510" and w.env.files[WAITING] == before and not w.sent


@pytest.mark.parametrize("damage", [lambda d: d[:20], lambda d: b"[]", lambda d: b"{}", lambda d: d.replace(b'"effects"', b'"efekts"'),
                                    lambda d: d.replace(b'"text"', b'"nope"'), lambda d: b"\xff\xfe"])
def test_a_damaged_waiting_file_is_k511(damage):
    w = world()
    w.prepare(send())
    w.env.files[WAITING] = damage(w.env.files[WAITING])
    with pytest.raises(Fault) as caught:
        w.approve(send())
    assert caught.value.code == "K511" and not w.sent
    with pytest.raises(Fault):
        pending.read(w.env, "t.task", w.drivers)


@pytest.mark.parametrize("every", ["", " every 7 days"])
def test_a_manual_run_in_between_is_b05(every):
    w = world()
    text = send(STEPS.replace("once per ad", "once per ad" + every), "Ask me before Post")
    w.prepare(text)
    w.run(text)
    assert len(w.sent) == 3
    runner, good = w.approve(text)
    assert good and len(w.sent) == 3 and "B05" in [d.code for d in runner.ctx.report.sorted()]
    assert stored(w)["effects"] == []  # they do not wait any more


def test_a_failing_driver_prepare_applies_nothing_and_keeps_everything():
    both = send("Open a.mem\nPost once per ad\n  to adres\n  body ad\nSave as dest.mem", "Ask me before Post, Save",
                use="a.mem, Post, dest.mem")
    w = world()
    w.prepare(both)
    w.drivers["post"] = Driver("post", params={"to": "text", "body": "text"}, send=w._send, prepare=lambda c: 1 / 0)
    before = w.env.files[WAITING]
    runner, good = w.approve(both)
    assert not good and not w.sent and "dest.mem" not in w.env.files and w.env.files[WAITING] == before
    assert HISTORY not in w.env.files


def test_k503_at_the_second_of_three_keeps_the_rest_and_a_second_run_sends_them():
    w = world()
    w.prepare(send())
    w.fail_after = 1
    runner, good = w.approve(send())
    assert not good and "K503" in [d.code for d in runner.ctx.report.sorted()]
    assert len(w.sent) == 1 and len(stored(w)["effects"][0]["messages"]) == 2
    assert len(json.loads(w.env.files[HISTORY])["steps"][0]["keys"]) == 1
    w.fail_after = None
    w.approve(send())
    assert sorted(a for a, _ in w.sent) == ["ali@x", "can@x", "ece@x"] and not stored(w)["effects"]


def test_a_b04_record_leaves_the_file_and_is_not_in_the_history():
    w = world()

    def fussy(fields, context):
        if fields["to"] == "can@x":
            raise DriverFault("B04", "adres reddedildi")
        w._send(fields, context)
    w.drivers["post"] = Driver("post", params={"to": "text", "body": "text"}, send=fussy)
    w.prepare(send())
    runner, good = w.approve(send())
    assert good and sorted(a for a, _ in w.sent) == ["ali@x", "ece@x"] and not stored(w)["effects"]
    assert "B04" in [d.code for d in runner.ctx.report.sorted()]
    (step,) = json.loads(w.env.files[HISTORY])["steps"]
    assert len(step["keys"]) == 2 and sorted(step["addresses"]) == ["ali@x", "ece@x"]


def test_every_value_type_survives_the_stored_effect():
    got = []
    w = world(["ad|adres|tutar|gun|ok", "Ali|a@x|1.234,50|5.1.2026|evet"])
    w.drivers["multi"] = Driver("multi", params={"n": "number", "d": "date", "b": "yes/no", "t": "text"},
                                send=lambda f, c: got.append(tuple(f[k] for k in "ndbt")))
    w.standard.libs["multi"] = "Library multi\n\nStep Multi\n  n  number\n  d  date\n  b  yes/no\n  t  text\nNative send with multi\n"
    text = task("Open a.mem\nAdd n: tutar\nMulti once per ad\n  n tutar\n  d gun\n  b ok\n  t ad",
                "mem, tr, multi", "a.mem, Multi", "Ask me before Multi")
    assert w.check(text).ok, w.check(text).report.errors
    w.prepare(text)
    w.approve(text)
    assert got == [(Decimal("1234.50"), date(2026, 1, 5), True, "Ali")]


def test_a_second_approval_does_not_send_again():
    w = world()
    w.prepare(send(STEPS.replace("once per ad", "once per ad every 7 days")))
    w.approve(send(STEPS.replace("once per ad", "once per ad every 7 days")))
    w.approve(send(STEPS.replace("once per ad", "once per ad every 7 days")))
    assert len(w.sent) == 3


def test_a_step_with_every_time_is_not_sent_twice():
    text = send("Open a.mem\nPost every time\n  to adres\n  body ad")
    w = world()
    w.prepare(text)
    w.approve(text)
    w.approve(text)
    assert len(w.sent) == 3


def test_refused_and_then_the_deletion_question():
    w = world(answers=["h", "h"])
    w.prepare(send())
    w.approve(send())
    assert not w.sent and len(stored(w)["effects"]) == 1 and "Delete this" in w.env.asked[-1]
    w.env.answers[:] = ["h", "y"]
    runner, good = w.approve(send())
    assert good and not stored(w)["effects"] and any(d.startswith("deleted") for d in runner.done)


def test_without_a_terminal_the_file_is_byte_identical():
    w = world(answers=[])
    w.prepare(send())
    before = w.env.files[WAITING]
    w.approve(send())
    assert w.env.files[WAITING] == before and not w.sent


def test_a_new_preparation_replaces_the_old_one_also_when_nothing_waits_or_it_fails():
    w = world()
    w.prepare(send())
    assert stored(w)["effects"]
    w.env.files["a.mem"] = w.pack(["ad|adres|tutar"])
    assert not w.prepare(send()).effects and not stored(w)["effects"]
    w.prepare(send())
    broken = send("Open yok.mem\nSave as out.mem", "")
    w.prepare(broken)
    assert stored(w)["failure"] and not stored(w)["effects"]


def test_a_failed_preparation_is_shown_and_gives_nothing_to_apply():
    w = world()
    w.prepare(send("Open yok.mem", ""))
    waiting = pending.read(w.env, "t.task", w.drivers)
    assert waiting.failure and pending.summary(waiting)[0].startswith("The preparation failed:")
    with pytest.raises(NotReady):
        w.approve(send("Open yok.mem", ""))
    with pytest.raises(NotReady):
        w.approve(send(), "hic.task")


def test_an_unexpected_exception_is_stored_as_a_failure(monkeypatch):
    def boom(*args):
        raise RuntimeError("kaboom")
    monkeypatch.setattr("kostur.approval.compute_task", boom)
    w = world()
    waiting = w.prepare(send())
    assert any("RuntimeError: kaboom" in text for text in waiting.failure) and not waiting.effects
    assert stored(w)["failure"]


def test_a_send_step_inside_a_library_step():
    libs = {"wrap": "Library wrap\nImport post\nStep Notify\n  adres column\n  ad column\nDo\n"
                    "  Post once per ad\n    to adres\n    body ad\n"}
    w = world(libs=libs)
    text = send("Open a.mem\nNotify\n  adres adres\n  ad ad", imports="mem, post, wrap", use="a.mem, Notify, Post")
    w.prepare(text)
    assert not w.sent
    w.approve(text)
    assert len(w.sent) == 3


def test_a_taken_lock_is_k512_and_nothing_changes():
    w = world()
    w.prepare(send())
    before = dict(w.env.files)
    w.env.taken = True
    with pytest.raises(Fault) as prepared:
        w.prepare(send("Open a.mem", ""))
    with pytest.raises(Fault) as approved:
        w.approve(send())
    assert (prepared.value.code, approved.value.code) == ("K512", "K512") and w.env.files == before and not w.sent
