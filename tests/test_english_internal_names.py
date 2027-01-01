"""The files Koştur keeps inside .kostur/ have English names (E08-T10)."""
import json
from pathlib import Path

from kostur import cli, history, pending
from kostur.env import LocalEnvironment
from kostur.scheduler import launchd
from tests.test_cli import answer, folder  # noqa: F401

OLD_NAMES = ["kilit", "bekleyen", "gonderilen", "zamanlayici"]
TASK = "haftalik-tahsilat.task"


def test_e08_t10_c1_the_names_of_the_files_are_english():
    assert pending.FOLDER == ".kostur/pending"
    assert history.PATH == ".kostur/sent.json"


def test_e08_t10_c1_the_lock_is_a_file_named_lock(tmp_path):
    env = LocalEnvironment(tmp_path)
    env.lock()
    try:
        assert (tmp_path / ".kostur" / "lock").exists()
        assert not (tmp_path / ".kostur" / "kilit").exists()
    finally:
        env.unlock()


def test_e08_t10_c1_an_old_file_is_not_read(folder):  # noqa: F811
    (folder / ".kostur").mkdir()
    (folder / ".kostur" / "gonderilen.json").write_text(json.dumps({"x": 1}), "utf-8")
    assert not Path(folder / ".kostur" / "sent.json").exists()
    assert cli.main(["prepare", str(folder / TASK)]) == 0
    assert (folder / ".kostur" / "gonderilen.json").read_text("utf-8") == json.dumps({"x": 1})


def test_e08_t10_c2_no_old_name_or_turkish_letter_appears_inside_kostur(folder, monkeypatch):  # noqa: F811
    answer(monkeypatch, "yes")
    job = str(folder / TASK)
    assert cli.main(["prepare", job]) == 0
    assert cli.main(["approve", job]) == 0
    assert cli.main(["run", job]) == 0
    names = [p.relative_to(folder / ".kostur").as_posix() for p in (folder / ".kostur").rglob("*")]
    assert names, "the run left nothing in .kostur/"
    assert {"lock", "sent.json"} <= {n.split("/")[0] for n in names} | set(names)
    for name in names:
        assert name.isascii() and not any(old in name for old in OLD_NAMES), name


def test_e08_t10_c1_the_scheduler_log_is_scheduler_log(tmp_path):
    from tests.test_launchd import make_task, read, when
    task = make_task(tmp_path)
    data = read(launchd.plist(task, "Weekly report", when("monday")))
    log = str(task.parent / ".kostur" / "scheduler.log")
    assert data["StandardOutPath"] == data["StandardErrorPath"] == log
