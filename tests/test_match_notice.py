"""The notice of `Match` about rows that found nothing (spec 11.3)."""
import pytest

from kostur import cli, env
from tests import test_samples
from tests.mailbox import open_mailbox
from tests.memory import World, task
from tests.spec_tables import ROOT


def notices(keys, known=("x",)):
    world = World({"a.mem": ["k|n", *(f"{key}|1" for key in keys)], "b.mem": ["k|v", *(f"{key}|2" for key in known)]})
    _, ctx, _ = world.compute(task("Open a.mem\nMatch with b.mem by k\nShow"))
    return [d.message for d in ctx.report.sorted() if d.code == "B02"]


@pytest.mark.parametrize("keys, message", [
    (["x", "p"], "No match in b.mem for 1 of 2 rows: p"),
    (["p"], "No match in b.mem for 1 of 1 row: p"),
    (["r", "x", "p", "q"], "No match in b.mem for 3 of 4 rows: r, p, q"),
])
def test_e14_t02_c1_up_to_three_are_all_named(keys, message):
    assert notices(keys) == [message]


def test_e14_t02_c1_nothing_is_said_when_every_row_is_found():
    assert notices(["x", "x"]) == []


def test_e14_t02_c2_of_more_the_first_three_and_the_number_of_the_others():
    assert notices(["s", "x", "r", "p", "q"]) == ["No match in b.mem for 4 of 5 rows: s, r, p and 1 more"]
    keys = [f"2026-{n:05}" for n in range(1400)]
    assert notices(keys, keys[346:]) == ["No match in b.mem for 346 of 1400 rows: 2026-00000, 2026-00001, 2026-00002 and 343 more"]


def test_e14_t02_c3_a_value_is_named_once_and_its_rows_all_count():
    assert notices(["p", "q", "p", "p", "x"]) == ["No match in b.mem for 4 of 5 rows: p, q"]
    assert notices(["p", "p", "q", "r", "s", "s"]) == ["No match in b.mem for 6 of 6 rows: p, q, r and 1 more"]


def test_e14_t02_c3_an_empty_cell_is_named_with_its_place():
    assert notices(["", "p", ""]) == ["No match in b.mem for 3 of 3 rows: empty (a.mem row 2), p, empty (a.mem row 4)"]


@pytest.mark.parametrize("lang, name, source", [
    ("en", "office/weekly-follow-up", "clients.xlsx"),
    ("tr", "ofis/haftalik-takip", "cariler.xlsx"),
])
def test_e14_t02_c4_try_run_and_the_approval_say_the_same(lang, name, source, tmp_path, capsys, monkeypatch):
    letters = open_mailbox(monkeypatch)
    monkeypatch.setattr(env, "date", test_samples.Day)
    monkeypatch.setattr(env.LocalEnvironment, "ask", lambda self, question: "n")  # the screen is shown, nothing is sent
    path = ROOT / "samples" / lang / f"{name}.task"
    test_samples.copy_sample(path.parent, tmp_path / "work")
    said = {}
    for command in ("try", "run", "prepare", "approve"):
        cli.main([command, str(tmp_path / "work" / path.name)])
        out = "".join(capsys.readouterr())
        said[command] = {line[line.index("No match in"):].split(" [")[0] for line in out.splitlines() if f"No match in {source}" in line}
    assert letters == [] and said["try"] == said["run"] == said["approve"] and len(said["try"]) == 1
