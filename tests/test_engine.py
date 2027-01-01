"""Execution, effects, approval and history (spec 12, 13, 17.4)."""
from datetime import date, timedelta

import pytest

from tests.memory import World, task

PEOPLE = ["ad|adres|tutar", "Ali|ali@x|10", "Can|can@x|20"]
ASK = "Ask me before Post"
STEPS = 'Open a.mem\nPost once per ad every 7 days\n  to adres\n  body "Sayın {ad}: {tutar}"'
HISTORY = ".kostur/sent.json"


def send(steps=STEPS, extra=ASK, imports="mem, post"):
    return task(steps, imports, "a.mem, Post", extra)


def world(rows=PEOPLE, answers=("y",) * 9, **more):
    return World({"a.mem": rows}, answers=list(answers), **more)


def test_send_once_then_again_after_seven_days():
    w = world()
    assert w.run(send())[:2] == (True, [])
    assert w.sent == [("ali@x", "Sayın Ali: 10"), ("can@x", "Sayın Can: 20")]
    assert w.run(send())[1] == ["B05"] and len(w.sent) == 2 and len(w.env.asked) == 1
    w.env._today += timedelta(days=6)
    w.run(send())
    assert len(w.sent) == 2
    w.env._today += timedelta(days=1)
    w.run(send())
    assert len(w.sent) == 4


def test_once_per_without_days_is_forever():
    w, text = world(), send(STEPS.replace(" every 7 days", ""))
    w.run(text)
    w.env._today = date(2040, 1, 1)
    assert w.run(text)[1] == ["B05"]


def test_changing_the_format_sends_nothing_again():
    w = world(["no|adres", "1.5|a@x"])
    steps = "Open a.mem\nPost once per no\n  to adres\n  body adres"
    w.run(send(steps))
    assert w.run(send(steps, imports="mem, post, us"))[1] == ["B05"] and len(w.sent) == 1


def test_changing_the_field_order_sends_nothing_again():
    w = world()
    w.run(send())
    w.run(send('Open a.mem\nPost once per ad every 7 days\n  body "Sayın {ad}: {tutar}"\n  to adres'))
    assert len(w.sent) == 2


@pytest.mark.parametrize("answer", ["n", "", None, "e", "evet"])
def test_only_y_or_yes_approves(answer):
    w = world(answers=[answer])
    assert w.run(send())[:2] == (True, ["B06"])
    assert not w.sent and HISTORY not in w.env.files


def test_same_key_twice_sends_nothing():
    w = world(PEOPLE + ["Ali|ali2@x|5"])
    assert w.run(send())[:2] == (False, ["K505"]) and not w.sent


def test_empty_field_needs_a_problem_line():
    w = world(PEOPLE + ["Ece||5"])
    assert w.run(send())[:2] == (False, ["K504"]) and not w.sent
    good, codes, _ = w.run(send(extra=ASK + "\nProblem adres is empty: skip and tell me"))
    assert good and codes == ["B01"] and len(w.sent) == 2


def test_empty_field_message_names_the_column():
    w = world(PEOPLE + ["|ece@x|5"])
    compiled, ctx, _ = w.compute(send("Open a.mem\nPost every time\n  to adres\n  body \"Sayın {ad}\""))
    assert ctx is None
    assert "'ad' is empty" in compiled.report.errors[0].message and "row 4" in compiled.report.errors[0].message


def test_empty_key_and_invalid_address_are_skipped():
    w = world(PEOPLE + ["|x@x|5", "Ece|bozuk|5"])
    steps = "Open a.mem\nPost once per ad\n  to adres\n  body adres"
    assert w.run(send(steps))[:2] == (True, ["B01", "B04"]) and len(w.sent) == 2


def test_problem_column_must_exist():
    assert "K301" in world().codes(send(extra=ASK + "\nProblem yok is empty: skip and tell me"))


def test_corrupt_history_stops():
    for content in (b"{", b"[]", b'{"a": 1}', b'{"a": {"b": "x"}}', b"\xff"):
        w = world()
        w.env.files[HISTORY] = content
        assert w.run(send())[:2] == (False, ["K506"]) and not w.sent


def test_failure_halfway_remembers_what_was_sent():
    w = world()
    w.fail_after = 1
    good, codes, runner = w.run(send())
    assert not good and codes == ["K503"] and runner.done == ["Post: 1 records sent"]
    w.fail_after = None
    w.run(send())
    assert [to for to, _ in w.sent] == ["ali@x", "can@x"]


def test_failed_effect_stops_the_rest():
    w = world()
    w.fail_after = 0
    text = task(STEPS + "\nSave as b.mem", "mem, post", "a.mem, b.mem, Post", ASK)
    assert not w.run(text)[0] and "b.mem" not in w.env.files


def test_refused_effect_does_not_stop_the_rest():
    w = world(answers=["h"])
    text = task(STEPS + "\nSave as b.mem", "mem, post", "a.mem, b.mem, Post", ASK)
    assert w.run(text)[:2] == (True, ["B06"]) and "b.mem" in w.env.files


def test_save_asks_only_when_needed():
    w = world(answers=["h", "y"])
    text = task("Open a.mem\nOnly ad\nSave as b.mem", use="a.mem, b.mem")
    w.run(text)
    assert not w.env.asked and w.rows("b.mem") == [["ad"], ["Ali"], ["Can"]]
    w.env.files["b.mem"] = b"eski"
    assert w.run(text)[1] == ["B06"] and w.env.files["b.mem"] == b"eski"
    w.run(text)
    assert w.rows("b.mem")[1] == ["Ali"]
    w.run(text + "Ask me before Save\n")
    assert len(w.env.asked) == 3


def test_save_writes_the_table_at_that_point():
    w = world()
    w.run(task("Open a.mem\nSave as b.mem\nKeep ad is Ali", use="a.mem, b.mem"))
    assert len(w.rows("b.mem")) == 3


def test_division_by_zero_after_save_writes_nothing():
    w = world(["a|b", "1|0"])
    assert w.run(task("Open a.mem\nSave as b.mem\nAdd x: a / b", use="a.mem, b.mem"))[:2] == (False, ["K501"])
    assert "b.mem" not in w.env.files


def test_computing_changes_nothing():
    w = world()
    before = dict(w.env.files)
    w.compute(task(STEPS + "\nSave as b.mem", "mem, post", "a.mem, b.mem, Post", ASK))
    assert w.env.files == before and not w.sent and not w.env.asked


def test_failing_reader_is_a_diagnostic():
    w = world()
    w.env.files["a.mem"] = b"{"
    assert w.codes(send()) == ["K404"]
    del w.env.files["a.mem"]
    assert w.codes(send()) == ["K403"]


def test_effect_error_inside_a_library_names_both_places():
    lib = "Library l\nImport post\nStep N\n  adres column\n  ad column\nDo\n  Post every time\n    to adres\n    body ad\n"
    w = world(libs={"l": lib})
    w.fail_after = 0
    compiled, ctx, _ = w.compute(task("Open a.mem\nN\n  adres adres\n  ad ad", "mem, l", "a.mem, Post", ASK))
    from kostur.runner import EffectRunner
    EffectRunner(compiled.program, ctx, w.env).apply(ctx.effects)
    assert (compiled.report.errors[0].line, compiled.report.errors[0].where) == (6, "l.lib, line 7")
