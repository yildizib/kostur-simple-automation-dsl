"""Scheduling with launchd (spec 14.1). Nothing here starts a real process or touches the real home folder."""
import plistlib
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

from kostur.errors import Fault
from kostur.scheduler import common, launchd


def when(days, hour=9, minute=0, day=None):
    return SimpleNamespace(days=days, day=day, hour=hour, minute=minute)


@pytest.fixture
def calls(tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setattr(Path, "home", lambda: home)
    made = []
    monkeypatch.setattr(common, "run", lambda args: (made.append(args), (0, ""))[1])
    return made


def make_task(tmp_path, name="görev.task"):
    folder = tmp_path / "iş"
    folder.mkdir(exist_ok=True)
    task = folder / name
    task.write_text("x", encoding="utf-8")
    return task


def read(data):
    return plistlib.loads(data)


@pytest.mark.parametrize("form, expected, text", [
    (when("day"), [{"Hour": 9, "Minute": 0}], "every day 09:00"),
    (when("weekday", 8, 30), [{"Weekday": n, "Hour": 8, "Minute": 30} for n in range(1, 6)], "every weekday 08:30"),
    (when("monday"), [{"Weekday": 1, "Hour": 9, "Minute": 0}], "every Monday 09:00"),
    (when("sunday", 23, 5), [{"Weekday": 0, "Hour": 23, "Minute": 5}], "every Sunday 23:05"),
    (when("saturday"), [{"Weekday": 6, "Hour": 9, "Minute": 0}], "every Saturday 09:00"),
    (when("month", day=15), [{"Day": 15, "Hour": 9, "Minute": 0}], "day 15 of every month 09:00"),
])
def test_when_forms(tmp_path, form, expected, text):
    task = make_task(tmp_path)
    data = read(launchd.plist(task, "Başlık", form))
    assert data["StartCalendarInterval"] == expected
    assert data["EnvironmentVariables"]["KOSTUR_ZAMAN"] == text
    assert data["RunAtLoad"] is False


def test_plist_fields(tmp_path):
    task = make_task(tmp_path, 'a & "b" ç.task')
    data = read(launchd.plist(task, "Haftalık <rapor>", when("monday")))
    assert data["ProgramArguments"][1:] == ["-P", "-m", "kostur.cli", "hazirla", "--bildir", str(task)]
    assert data["WorkingDirectory"] == str(task.parent)
    log = str(task.parent / ".kostur" / "zamanlayici.log")
    assert data["StandardOutPath"] == data["StandardErrorPath"] == log
    assert "UTF-8" in data["EnvironmentVariables"]["LANG"]


@pytest.mark.skipif(not Path("/usr/bin/plutil").exists(), reason="plutil is not available")
def test_plutil_accepts_the_file(tmp_path):
    task = make_task(tmp_path, 'a & "b" ç.task')
    target = tmp_path / "x.plist"
    target.write_bytes(launchd.plist(task, "Başlık & \"tırnak\"", when("weekday")))
    done = subprocess.run(["/usr/bin/plutil", "-lint", str(target)], capture_output=True, text=True)
    assert done.returncode == 0, done.stdout + done.stderr


def test_label(tmp_path):
    a, b = make_task(tmp_path, "ö.task"), make_task(tmp_path, "b.task")
    assert common.label(a) == common.label(a)
    assert common.label(a) != common.label(b)
    assert common.label(a).isascii() and common.label(a).startswith("kostur.")


def test_schedule_writes_and_loads(tmp_path, calls):
    task = make_task(tmp_path)
    launchd.schedule(task, "Başlık", when("monday"))
    path = launchd._plist_path(task)
    assert read(path.read_bytes())["Label"] == common.label(task)
    assert (task.parent / ".kostur").is_dir()
    assert calls[-1][:2] == ["launchctl", "bootstrap"] and calls[-1][-1] == str(path)
    assert not list(path.parent.glob("*.tmp"))


def test_schedule_twice_replaces(tmp_path, calls):
    task = make_task(tmp_path)
    launchd.schedule(task, "Bir", when("monday"))
    launchd.schedule(task, "İki", when("day", 7, 15))
    assert [c[1] for c in calls] == ["bootout", "bootstrap", "bootout", "bootstrap"]
    assert launchd.scheduled() == [(task, "İki", "every day 07:15")]


def test_failing_bootstrap_leaves_nothing(tmp_path, calls, monkeypatch):
    task = make_task(tmp_path)
    monkeypatch.setattr(common, "run", lambda args: (5, "Input/output error") if args[1] == "bootstrap" else (0, ""))
    with pytest.raises(Fault) as caught:
        launchd.schedule(task, "Başlık", when("day"))
    assert caught.value.code == "K503" and "Input/output error" in caught.value.message
    assert not launchd._plist_path(task).exists()
    assert launchd.scheduled() == []


def test_failing_write_keeps_the_old_schedule(tmp_path, calls, monkeypatch):
    task = make_task(tmp_path)
    launchd.schedule(task, "Bir", when("monday"))
    calls.clear()

    def full(self, data):
        raise OSError("disk dolu")
    monkeypatch.setattr(Path, "write_bytes", full)
    with pytest.raises(Fault):
        launchd.schedule(task, "İki", when("day"))
    assert calls == [] and launchd.scheduled() == [(task, "Bir", "every Monday 09:00")]


def test_unschedule(tmp_path, calls):
    task = make_task(tmp_path)
    assert launchd.unschedule(task) is False
    launchd.schedule(task, "Başlık", when("day"))
    task.unlink()
    assert launchd.unschedule(task) is True
    assert launchd.scheduled() == []
    assert calls[-1][:2] == ["launchctl", "bootout"]


def test_scheduled_skips_foreign_and_corrupt(tmp_path, calls):
    task = make_task(tmp_path)
    launchd.schedule(task, "Başlık", when("friday", 17, 45))
    agents = launchd._plist_path(task).parent
    (agents / "com.example.other.plist").write_bytes(plistlib.dumps({"Label": "com.example.other"}))
    (agents / "kostur.bozuk.plist").write_bytes(b"not a plist")
    (agents / "kostur.yarim.plist").write_bytes(b'<?xml version="1.0"?><plist><dict><key>a')
    (agents / "kostur.eksik.plist").write_bytes(plistlib.dumps({"Label": "kostur.eksik"}))
    assert launchd.scheduled() == [(task, "Başlık", "every Friday 17:45")]


def test_warning(tmp_path, calls):
    home = Path.home()
    for folder in ("Desktop", "Documents", "Downloads", "Library/Mobile Documents/com~apple~CloudDocs"):
        (home / folder).mkdir(parents=True)
        assert launchd.warning(home / folder / "a.task")
    (home / "Projects").mkdir()
    assert launchd.warning(home / "Projects" / "a.task") is None
    (home / "Documents" / "k").symlink_to(home / "Projects")
    assert launchd.warning(home / "Documents" / "k" / "a.task") is None
    (home / "Projects" / "l").symlink_to(home / "Desktop")
    assert launchd.warning(home / "Projects" / "l" / "a.task")


def test_notify_passes_text_as_arguments(calls):
    title, text = 'Rapor "A" & \\ \'b\'', 'Satır 1\nSatır "2" 3 bekliyor'
    launchd.notify(title, text)
    args = calls[-1]
    assert args[0] == "osascript" and args[-3:] == ["--", title, text]  # "--": a title may start with "-"
    assert title not in "".join(args[:-2]) and "Satır" not in "".join(args[:-2])


def test_notification_survives_a_missing_program(monkeypatch):
    def broken(*args, **kwargs):
        raise FileNotFoundError("osascript")
    monkeypatch.setattr(subprocess, "run", broken)
    launchd.notify("a", "b")


def test_nothing_prevents_scheduling_and_missed_runs_are_described():
    assert launchd.problem() is None
    assert "is missed" in launchd.MISSED
