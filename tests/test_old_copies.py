"""E10-T02: a result `as output` is written without a question and the old one is kept (spec 12.2, 12.3)."""
import errno
import json
import os
import shutil
import tempfile
from datetime import date, datetime

import pytest

from kostur import cli, env
from kostur.errors import Fault
from kostur.parser import parse_task
from tests.memory import World, task

OLD, NEW = [["old"]], [["k"], ["1"]]


def world(**kwargs):
    made = World({"a.mem": ["k", "1"], "özet.mem": OLD}, **kwargs)
    made.env.days["özet.mem"] = date(2026, 12, 28)
    return made


def saving(role, extra=""):
    return task("Open a.mem\nSave as özet.mem", use=f"a.mem, özet.mem{role}", extra=extra)


def files(made):
    return {name: json.loads(data) for name, data in made.env.files.items() if name.endswith(".mem") and name != "a.mem"}


# C1

def test_e10_t02_c1_an_output_is_written_without_a_question_in_run():
    made = world()
    good, codes, runner = made.run(saving(" as output"))
    assert good and codes == [] and made.env.asked == []
    assert files(made) == {"özet.mem": NEW, "old/özet 2026.12.28.mem": OLD}
    assert runner.done == ["özet.mem written (1 rows); the old file is now old/özet 2026.12.28.mem"]


def test_e10_t02_c1_an_output_is_written_without_a_question_in_prepare():
    made = world()
    waiting = made.prepare(saving(" as output"))
    assert waiting.effects == () and made.env.asked == []
    assert files(made) == {"özet.mem": NEW, "old/özet 2026.12.28.mem": OLD}


@pytest.mark.parametrize("role, note", [(" as output", "The old file moves to old/özet 2026.12.28.mem."),
                                        (" as output replacing old", "The old file is replaced; no copy is kept.")])
def test_e10_t02_c1_ask_me_before_save_still_asks(role, note):
    made = world(answers=["no"])
    assert made.run(saving(role, "Ask me before Save"))[:2] == (True, ["B06"])
    assert note in made.env.asked[0] and files(made) == {"özet.mem": OLD}


def test_e10_t02_c1_a_file_without_a_role_asks_as_before_and_keeps_no_copy():
    made = world(answers=["no", "yes"])
    made.run(saving(""))
    assert files(made) == {"özet.mem": OLD} and "will be overwritten" in made.env.asked[0]
    made.run(saving(""))
    assert files(made) == {"özet.mem": NEW}


def test_e10_t02_c1_an_output_that_waits_for_approval_keeps_its_role():
    made = world(answers=["y"])
    text = saving(" as output", "Ask me before Save")
    assert [e.old for e in made.prepare(text).effects] == ["keep"] and files(made) == {"özet.mem": OLD}
    runner, good = made.approve(text)
    assert good and files(made) == {"özet.mem": NEW, "old/özet 2026.12.28.mem": OLD}
    assert "The old file moves to old/özet 2026.12.28.mem." in "\n".join(made.env.shown)


# C2

def test_e10_t02_c2_a_second_copy_of_the_same_day_gets_a_number():
    made = world()
    for _ in range(3):
        made.run(saving(" as output"))
        made.env.days["özet.mem"] = date(2026, 12, 28)
    assert sorted(n for n in files(made) if n.startswith("old/")) == [
        "old/özet 2026.12.28 (2).mem", "old/özet 2026.12.28 (3).mem", "old/özet 2026.12.28.mem"]
    assert files(made)["old/özet 2026.12.28.mem"] == OLD


def test_e10_t02_c2_the_first_result_makes_no_copy():
    made = World({"a.mem": ["k", "1"]})
    made.run(saving(" as output"))
    assert files(made) == {"özet.mem": NEW}


@pytest.fixture
def folder(tmp_path):
    """A real folder with a result of 4 January 2027, in a subfolder and with Turkish names."""
    (tmp_path / "çıktı").mkdir()
    (tmp_path / "a.csv").write_text("k;v\n1;2\n", "utf-8")
    result = tmp_path / "çıktı/özet.v1.csv"
    result.write_text("old", "utf-8")
    os.utime(result, (datetime(2027, 1, 4, 23, 59).timestamp(),) * 2)
    (tmp_path / "t.task").write_text("T\nImport csv\nUse a.csv, çıktı/özet.v1.csv as output\n"
                                     "Do\n  Open a.csv\n  Save as çıktı/özet.v1.csv\n", "utf-8")
    return tmp_path


def texts(folder):
    return {p.relative_to(folder / "çıktı").as_posix(): p.read_text("utf-8-sig") for p in (folder / "çıktı").rglob("*") if p.is_file()}


WRITTEN = "k;v\n1;2\n"


def test_e10_t02_c2_on_a_real_disk_the_copy_has_the_day_it_was_written(folder, capsys):
    assert cli.main(["run", str(folder / "t.task")]) == 0
    assert texts(folder) == {"özet.v1.csv": WRITTEN, "old/özet.v1 2027.01.04.csv": "old"}
    assert "the old file is now çıktı/old/özet.v1 2027.01.04.csv" in capsys.readouterr().out
    assert date.fromtimestamp((folder / "çıktı/old/özet.v1 2027.01.04.csv").stat().st_mtime) == date(2027, 1, 4)


@pytest.mark.parametrize("links", [True, False])
def test_e10_t02_c2_an_existing_copy_is_never_written_over(folder, monkeypatch, links):
    if not links:  # such as a USB stick
        monkeypatch.setattr(os, "link", failing(OSError(errno.EPERM, "no links here")))
    (folder / "çıktı/old").mkdir()
    (folder / "çıktı/old/özet.v1 2027.01.04.csv").write_text("older", "utf-8")
    assert cli.main(["run", str(folder / "t.task")]) == 0
    assert texts(folder) == {"özet.v1.csv": WRITTEN, "old/özet.v1 2027.01.04.csv": "older", "old/özet.v1 2027.01.04 (2).csv": "old"}


# C3

@pytest.mark.parametrize("prepare", [False, True])
def test_e10_t02_c3_replacing_old_keeps_no_copy(prepare):
    made = world()
    (made.prepare if prepare else made.run)(saving(" as output replacing old"))
    assert files(made) == {"özet.mem": NEW} and made.env.asked == []


def test_e10_t02_c3_only_an_output_replaces_and_a_file_has_one_role():
    for role in ("input replacing old", "output replacing", "replacing old"):
        assert [d.code for d in parse_task(f"T\nUse a.csv as {role}\nDo\n  Show\n")[1]] == ["K203"], role
    text = task("Open a.mem\nSave as özet.mem", use="a.mem, özet.mem as output, özet.mem as output replacing old")
    assert world().codes(text) == ["K316"]


# C4

def failing(error):
    def fail(*args, **kwargs):
        raise error
    return fail


DISK = OSError(errno.ENOSPC, "no space left")


@pytest.mark.parametrize("module, name", [(os, "replace"), (os, "chmod"), (tempfile, "mkstemp"), (os, "fdopen")])
def test_e10_t02_c4_when_the_writing_fails_the_old_result_keeps_its_name(folder, monkeypatch, capsys, module, name):
    monkeypatch.setattr(module, name, failing(DISK))
    assert cli.main(["run", str(folder / "t.task")]) == 1
    assert {n: t for n, t in texts(folder).items() if ".kostur-" not in n} == {"özet.v1.csv": "old"}
    out = capsys.readouterr()
    assert "K503" in out.out + out.err and "The old result is still there: çıktı/özet.v1.csv." in out.out + out.err


def test_e10_t02_c4_when_the_copy_fails_nothing_is_written(folder, monkeypatch, capsys):
    (folder / "çıktı/old").write_text("a file, not a folder", "utf-8")
    assert cli.main(["run", str(folder / "t.task")]) == 1
    assert texts(folder)["özet.v1.csv"] == "old"
    out = capsys.readouterr()
    assert "could not be moved to the folder 'old', so nothing was written" in out.out + out.err


def test_e10_t02_c4_a_copy_without_links_that_fails_leaves_nothing_half(folder, monkeypatch):
    monkeypatch.setattr(os, "link", failing(OSError(errno.EPERM, "no links here")))
    monkeypatch.setattr(shutil, "copy2", failing(DISK))
    assert cli.main(["run", str(folder / "t.task")]) == 1
    assert texts(folder) == {"özet.v1.csv": "old"}


def test_e10_t02_c4_a_driver_that_fails_makes_no_copy():
    made = world()
    made.drivers["mem"] = made.drivers["mem"].__class__("mem", read=made._read, write=failing(ValueError("too long")))
    good, codes, _ = made.run(saving(" as output"))
    assert not good and codes == ["K503"] and files(made) == {"özet.mem": OLD}


def test_e10_t02_c4_an_interruption_leaves_the_old_result(folder, monkeypatch):
    monkeypatch.setattr(os, "replace", failing(KeyboardInterrupt()))
    assert cli.main(["run", str(folder / "t.task")]) != 0
    assert texts(folder) == {"özet.v1.csv": "old"}


def test_e10_t02_c4_an_approved_result_that_cannot_be_written_keeps_waiting(monkeypatch):
    made = world(answers=["y", "y"])
    text = saving(" as output", "Ask me before Save")
    made.prepare(text)
    write = made.env.write_bytes
    monkeypatch.setattr(made.env, "write_bytes", lambda path, data: failing(DISK)() if path == "özet.mem" else write(path, data))
    runner, good = made.approve(text)
    assert not good and files(made) == {"özet.mem": OLD}
    assert [d.code for d in runner.ctx.report.errors] == ["K503"]
    monkeypatch.undo()
    assert made.approve(text)[1] and files(made)["özet.mem"] == NEW


def test_e10_t02_c4_a_waiting_file_with_an_unknown_role_is_refused():
    made = world()
    text = saving(" as output", "Ask me before Save")
    made.prepare(text)
    name = ".kostur/pending/t.task.json"
    made.env.files[name] = made.env.files[name].replace(b'"old": "keep"', b'"old": "lose"')
    with pytest.raises(Fault) as fault:
        made.approve(text)
    assert fault.value.code == "K511"


# C5

@pytest.mark.parametrize("role, line", [
    (" as output", "1 rows will be written to çıktı/özet.v1.csv. The old file moves to çıktı/old/özet.v1 2027.01.04.csv."),
    (" as output replacing old", "The old file is replaced; no copy is kept."), ("", "The file exists and will be overwritten.")])
def test_e10_t02_c5_try_tells_what_becomes_of_the_old_file_and_changes_nothing(folder, capsys, role, line):
    path = folder / "t.task"
    path.write_text(path.read_text("utf-8").replace(" as output", role), "utf-8")
    before = texts(folder)
    assert cli.main(["try", str(path)]) == 0
    assert line in capsys.readouterr().out and texts(folder) == before


def test_e10_t02_c5_without_an_old_file_try_says_nothing_about_it(folder, capsys):
    (folder / "çıktı/özet.v1.csv").unlink()
    cli.main(["try", str(folder / "t.task")])
    assert "old" not in capsys.readouterr().out.split("If it had run:")[1]


@pytest.mark.parametrize("role, line", [(" as output", "An old file moves to the folder 'old': çıktı/özet.v1.csv"),
                                        (" as output replacing old", "An old file is replaced, no copy is kept: çıktı/özet.v1.csv")])
def test_e10_t02_c5_explain_tells_it_without_the_file(folder, capsys, role, line):
    path = folder / "t.task"
    path.write_text(path.read_text("utf-8").replace(" as output", role), "utf-8")
    (folder / "çıktı/özet.v1.csv").unlink()
    assert cli.main(["explain", str(path)]) == 0
    assert line in capsys.readouterr().out.splitlines()


def test_e10_t02_c5_the_day_comes_from_the_file(tmp_path):
    (tmp_path / "x.csv").write_text("x", "utf-8")
    os.utime(tmp_path / "x.csv", (datetime(2024, 2, 29).timestamp(),) * 2)
    assert env.LocalEnvironment(tmp_path).written_on("x.csv") == date(2024, 2, 29)
