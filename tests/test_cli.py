"""The seven commands, on real files (spec 14, 17.4)."""
import shutil
import subprocess
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import openpyxl
import pytest

from kostur import cli, env, scheduler
from kostur.errors import Fault
from kostur.scheduler import common
from tests.mailbox import open_mailbox
from tests.spec_tables import ROOT
from tests.written import readable

SAMPLES = ROOT / "samples"


class Day(date):
    now = date(2026, 12, 31)

    @classmethod
    def today(cls):
        return cls.now


@pytest.fixture
def folder(tmp_path, monkeypatch):
    shutil.copytree(SAMPLES / "en/email", tmp_path / "is")
    monkeypatch.setattr(env, "date", Day)
    monkeypatch.setattr(Day, "now", date(2026, 12, 31))
    return tmp_path / "is"


@pytest.fixture
def letters(monkeypatch):
    return open_mailbox(monkeypatch)


def contents(folder):
    return {p.relative_to(folder): p.read_bytes() for p in sorted(folder.rglob("*")) if p.is_file() and p.name != "lock"}


def answer(monkeypatch, reply):
    monkeypatch.setattr(env.LocalEnvironment, "ask", lambda self, question: reply)


def test_weekly_collection_dry_run(folder, capsys):
    before = contents(folder)
    assert cli.main(["try", str(folder / "weekly-collection.task")]) == 0
    out = capsys.readouterr().out
    counts = [int(line.split("→ ")[1].split()[0]) for line in out.splitlines() if "→" in line]
    assert counts == [7, 6, 5, 5, 5, 5, 5, 5, 5, 5, 3, 3, 2]
    assert "12,500.50 USD" in out and "4,800 USD" in out and "M5 [B02]" in out and out.count("[B01]") == 1
    assert contents(folder) == before


def test_weekly_collection_run_twice_and_a_week_later(folder, capsys, monkeypatch, letters):
    answer(monkeypatch, "yes")
    job = str(folder / "weekly-collection.task")
    assert cli.main(["run", job]) == 0 and [m["to"] for m in letters] == ["harper@example.com", "alice@example.com"]
    assert (folder / "collection.xlsx").exists()
    capsys.readouterr()
    assert cli.main(["run", job]) == 0 and len(letters) == 2
    assert "2 records" in capsys.readouterr().out
    monkeypatch.setattr(Day, "now", date(2027, 1, 7))
    assert cli.main(["run", job]) == 0 and len(letters) == 4
    assert not list(folder.glob(".kostur-*"))


def test_without_a_terminal_nothing_is_sent(folder):
    (folder / "email.toml").write_text('server = "localhost"\nsender = "Accounting <report@example.com>"\n', "utf-8")
    done = subprocess.run([sys.executable, "-m", "kostur.cli", "run", "weekly-collection.task"], cwd=folder,
                          stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8")
    assert done.returncode == 0 and "[B06]" in done.stdout and "sent." not in done.stdout.split("Done:")[1]


def test_errors_go_to_standard_error(folder, capsys):
    job = folder / "weekly-collection.task"
    job.write_text(job.read_text("utf-8").replace("Save   as collection.xlsx", "Save   as invoices.xlsx"), "utf-8")
    before = contents(folder)
    for command in ("check", "try", "debug", "run"):
        assert cli.main([command, str(job)]) == 1
        found = capsys.readouterr()
        assert "[K312]" in found.err and "→" not in found.out
    assert contents(folder) == before


def test_check_a_task_and_a_library(capsys):
    assert cli.main(["check", str(SAMPLES / "en/library/very-late.task")]) == 0
    assert cli.main(["check", str(SAMPLES / "en/library/lib/report.lib")]) == 0
    assert capsys.readouterr().out == "No errors.\nNo errors.\n"


def test_explain_needs_no_data(folder, capsys):
    for file in folder.glob("*.xlsx"):
        file.unlink()
    assert cli.main(["explain", str(folder / "weekly-collection.task")]) == 0
    assert "You are asked first: Send email" in capsys.readouterr().out


def test_debug_follows_a_row(folder, capsys):
    assert cli.main(["debug", str(folder / "weekly-collection.task"), "--watch", "f-204"]) == 0
    out = capsys.readouterr().out
    assert "Followed invoices.xlsx row 7: still there" in out and "row 7: dropped" in out
    cli.main(["debug", str(folder / "weekly-collection.task"), "--watch", "F-201"])
    assert "still there" in capsys.readouterr().out
    cli.main(["debug", str(folder / "weekly-collection.task"), "--watch", "F-999"])
    assert "was found in no row" in capsys.readouterr().out


def test_columns(capsys):
    assert cli.main(["columns", str(SAMPLES / "en/email/customers.xlsx")]) == 0
    assert "empty cells: 1" in capsys.readouterr().out
    orders = str(SAMPLES / "en/region/orders.csv")
    cli.main(["columns", orders, "--format", "en-us"])
    assert "Date    date" in capsys.readouterr().out
    assert cli.main(["columns", orders, "--format", "yok"]) == 1
    assert cli.main(["columns", str(SAMPLES / "README.md")]) == 1


def test_wrong_usage(folder, capsys):
    assert cli.main(["try", "yok.task"]) == 2
    assert cli.main(["try", str(folder / "invoices.xlsx")]) == 2
    for argv in ([], ["bilinmeyen", "x"]):
        with pytest.raises(SystemExit) as stop:
            cli.main(argv)
        assert stop.value.code == 2


def test_file_identity_follows_links(tmp_path):
    (tmp_path / "a.csv").write_text("x")
    (tmp_path / "b.csv").symlink_to("a.csv")
    here = env.LocalEnvironment(tmp_path)
    assert here.identity("a.csv") == here.identity("b.csv") != here.identity("c.csv")


def test_failed_write_leaves_nothing_behind(tmp_path):
    (tmp_path / "a.csv").mkdir()
    with pytest.raises(OSError):
        env.LocalEnvironment(tmp_path).write_bytes("a.csv", b"x")
    assert [p.name for p in tmp_path.iterdir()] == ["a.csv"]


def write_excel_files_later(monkeypatch):
    """From now on an Excel file says that it was written three hours later."""
    class Later(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime.now(tz) + timedelta(hours=3)
    monkeypatch.setattr("openpyxl.writer.excel.datetime", SimpleNamespace(datetime=Later, timezone=timezone))


def test_e02_t01_c1_prepare_then_approve_equals_a_normal_run(folder, tmp_path, monkeypatch, capsys, letters):
    other = tmp_path / "other"
    shutil.copytree(folder, other)
    job = "weekly-collection.task"
    answer(monkeypatch, "y")
    assert cli.main(["run", str(other / job)]) == 0
    normal = letters[:]
    letters.clear()
    write_excel_files_later(monkeypatch)
    assert cli.main(["prepare", str(folder / job)]) == 0
    assert not letters and "2 records" in capsys.readouterr().out.split("Prepared:")[1]
    assert cli.main(["pending", str(folder)]) == 0
    assert job in capsys.readouterr().out
    assert cli.main(["approve", str(folder / job)]) == 0
    assert letters == normal and len(letters) == 2
    ours, theirs = folder / "collection.xlsx", other / "collection.xlsx"
    assert ours.read_bytes() != theirs.read_bytes()  # the time in the file
    assert readable(ours) == readable(theirs)
    assert cli.main(["pending", str(folder)]) == 0
    assert "Nothing is waiting for approval." in capsys.readouterr().out


def test_e02_t01_c2_one_different_cell_is_found(folder, tmp_path):
    ours, theirs = folder / "invoices.xlsx", tmp_path / "other.xlsx"
    book = openpyxl.load_workbook(ours)
    book.save(theirs)
    assert readable(ours) == readable(theirs)
    cell = book.active["A2"]
    cell.value = f"{cell.value}x"
    book.save(theirs)
    assert readable(ours) != readable(theirs)


def test_approving_without_preparation_or_after_a_change(folder, capsys):
    job = folder / "weekly-collection.task"
    assert cli.main(["approve", str(job)]) == 1 and "Nothing is prepared for this task" in capsys.readouterr().err
    assert cli.main(["prepare", str(job)]) == 0
    job.write_text(job.read_text("utf-8") + "\n", "utf-8")
    kept = contents(folder)
    assert cli.main(["approve", str(job)]) == 1 and "[K510]" in capsys.readouterr().err
    assert contents(folder) == kept


def test_prepare_notifies_only_when_asked(folder, monkeypatch, capsys):
    shown = []
    monkeypatch.setattr(scheduler, "current", lambda: SimpleNamespace(notify=lambda title, text: shown.append((title, text))))
    job = folder / "weekly-collection.task"
    assert cli.main(["prepare", str(job)]) == 0 and not shown
    assert "collection.xlsx written" in capsys.readouterr().out
    assert cli.main(["prepare", str(job), "--notify"]) == 0
    assert len(shown) == 1 and "waiting for your approval" in shown[0][1] and "Ayşe" not in shown[0][1]
    (folder / "invoices.xlsx").unlink()
    assert cli.main(["prepare", str(job), "--notify"]) == 1
    assert shown[-1][1] == "The preparation failed. From before: 1." and "The preparation failed" in capsys.readouterr().err
    assert cli.main(["pending", str(folder)]) == 0 and "The preparation failed:" in capsys.readouterr().out


def test_a_scheduled_preparation_that_cannot_start_is_notified(folder, monkeypatch):
    import fcntl
    shown = []
    monkeypatch.setattr(scheduler, "current", lambda: SimpleNamespace(notify=lambda title, text: shown.append((title, text))))
    job = folder / "weekly-collection.task"
    (folder / ".kostur").mkdir()
    with open(folder / ".kostur/lock", "a") as held:
        fcntl.flock(held, fcntl.LOCK_EX)
        assert cli.main(["prepare", str(job), "--notify"]) == 1
    assert shown == [(job.name, "The preparation failed.")]
    job.unlink()
    assert cli.main(["prepare", str(job), "--notify"]) == 2
    assert shown[1:] == [(job.name, "The task file was not found; nothing was prepared.")]


def test_a_read_only_folder_still_runs_a_task_without_files(folder):
    from kostur.env import LocalEnvironment
    folder.chmod(0o500)
    try:
        env = LocalEnvironment(folder)
        env.lock()
        env.unlock()
    finally:
        folder.chmod(0o700)


def test_a_failing_notification_is_only_a_warning(folder, monkeypatch, capsys):

    def broken(title, text):
        raise OSError("yok")
    monkeypatch.setattr(scheduler, "current", lambda: SimpleNamespace(notify=broken))
    assert cli.main(["prepare", str(folder / "weekly-collection.task"), "--notify"]) == 0
    assert "the notification could not be shown" in capsys.readouterr().err


def test_a_system_without_a_scheduler_cannot_notify(folder, monkeypatch, capsys):
    monkeypatch.setattr(scheduler, "current", lambda: None)
    assert cli.main(["prepare", str(folder / "weekly-collection.task"), "--notify"]) == 0
    assert "the notification could not be shown" in capsys.readouterr().err


def test_a_damaged_waiting_file_is_listed_as_an_error(folder, capsys):
    job = folder / "weekly-collection.task"
    cli.main(["prepare", str(job)])
    (folder / ".kostur/pending" / f"{job.name}.json").write_bytes(b"{")
    capsys.readouterr()
    assert cli.main(["pending", str(folder)]) == 1 and "[K511]" in capsys.readouterr().err
    assert cli.main(["approve", str(job)]) == 1
    assert cli.main(["pending", str(folder / "yok")]) == 2


def test_two_real_processes_cannot_run_together(folder):
    import fcntl
    (folder / ".kostur").mkdir()
    with open(folder / ".kostur/lock", "a") as held:
        fcntl.flock(held, fcntl.LOCK_EX)
        before = contents(folder)
        for command in ("run", "prepare", "approve"):
            done = subprocess.run([sys.executable, "-m", "kostur.cli", command, "weekly-collection.task"], cwd=folder,
                                  stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8")
            assert done.returncode == 1 and "[K512]" in done.stderr
        assert contents(folder) == before
    done = subprocess.run([sys.executable, "-m", "kostur.cli", "prepare", "weekly-collection.task"], cwd=folder,
                          stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8")
    assert done.returncode == 0


class FakeScheduler:
    """Stands in for a kostur.scheduler module and records what the command asks of it."""

    MISSED = "The missed run is handled like this (a test sentence)."

    def __init__(self):
        self.calls = []
        self.available = True
        self.reason = None
        self.removed = True
        self.schedules = []
        self.note = None
        self.fault = None

    def problem(self):
        return self.reason

    def schedule(self, task, title, when):
        self.calls.append(("schedule", task, title, when))
        if self.fault:
            raise self.fault

    def unschedule(self, task):
        self.calls.append(("unschedule", task))
        return self.removed

    def scheduled(self):
        self.calls.append(("scheduled",))
        return self.schedules

    def warning(self, task):
        return self.note


@pytest.fixture
def launch(monkeypatch):
    """The scheduler is replaced; nothing reaches launchctl, systemctl, osascript, notify-send or a real unit folder."""
    fake = FakeScheduler()

    def forbidden(args):
        raise AssertionError(f"gerçek komut çalıştırıldı: {args}")
    monkeypatch.setattr(common, "run", forbidden)
    monkeypatch.setattr(scheduler, "current", lambda: fake if fake.available else None)
    return fake


def test_schedule_schedules_a_task(folder, launch, capsys):
    job = folder / "weekly-collection.task"
    assert cli.main(["schedule", str(job)]) == 0
    assert len(launch.calls) == 1
    kind, path, title, when = launch.calls[0]
    assert (kind, path, title) == ("schedule", job, "Weekly collection follow-up")
    assert when.days == "monday" and when.hour == 9 and when.minute == 0
    out = capsys.readouterr().out
    assert "every Monday 09:00" in out and "nothing is sent" in out
    assert f"kostur approve {job}" in out and FakeScheduler.MISSED in out
    assert "Uyarı" not in out


def test_relative_path_becomes_absolute(folder, launch, monkeypatch):
    monkeypatch.chdir(folder)
    assert cli.main(["schedule", "weekly-collection.task"]) == 0
    scheduled_path = launch.calls[0][1]
    assert scheduled_path.is_absolute() and scheduled_path == Path.cwd() / "weekly-collection.task"


def test_rescheduling_is_passed_on(folder, launch):
    job = str(folder / "weekly-collection.task")
    assert cli.main(["schedule", job]) == 0 and cli.main(["schedule", job]) == 0
    assert [call[0] for call in launch.calls] == ["schedule", "schedule"]


def test_warning_is_printed(folder, launch, capsys):
    launch.note = "Uyarı: Görev Masaüstü içinde."
    assert cli.main(["schedule", str(folder / "weekly-collection.task")]) == 0
    assert "Uyarı: Görev Masaüstü içinde." in capsys.readouterr().out


def test_errors_schedule_nothing(folder, launch, capsys):
    job = folder / "weekly-collection.task"
    job.write_text(job.read_text("utf-8").replace("Save   as collection.xlsx", "Save   as invoices.xlsx"), "utf-8")
    assert cli.main(["schedule", str(job)]) == 1
    assert "[K312]" in capsys.readouterr().err and launch.calls == []


def test_a_task_without_when_is_refused(folder, launch, capsys):
    job = folder / "weekly-collection.task"
    job.write_text("\n".join(line for line in job.read_text("utf-8").splitlines() if not line.startswith("When")), "utf-8")
    assert cli.main(["schedule", str(job)]) == 1
    err = capsys.readouterr().err
    assert "When every Monday at 09:00" in err and launch.calls == []


def test_a_file_that_is_not_a_task_is_wrong_usage(folder, launch, capsys):
    assert cli.main(["schedule", str(folder / "invoices.xlsx")]) == 2
    assert "Expected a .task file" in capsys.readouterr().err
    assert cli.main(["schedule", str(folder / "yok.task")]) == 2
    assert launch.calls == [] and "File not found" in capsys.readouterr().err


def test_schedule_fault_is_reported(folder, launch, capsys):
    launch.fault = Fault("K503", "The task could not be scheduled, the system said: error")
    assert cli.main(["schedule", str(folder / "weekly-collection.task")]) == 1
    assert capsys.readouterr().err.strip().endswith("[K503]")


def test_remove_removes_a_schedule(folder, launch, capsys):
    job = folder / "weekly-collection.task"
    assert cli.main(["schedule", "--remove", str(job)]) == 0
    assert launch.calls == [("unschedule", job)] and "removed" in capsys.readouterr().out


def test_remove_without_a_schedule_says_so(folder, launch, capsys):
    launch.removed = False
    assert cli.main(["schedule", "--remove", str(folder / "weekly-collection.task")]) == 1
    assert "no schedule" in capsys.readouterr().err


def test_remove_works_after_the_task_is_deleted(folder, launch, monkeypatch):
    job = folder / "weekly-collection.task"
    job.unlink()
    monkeypatch.chdir(folder)
    assert cli.main(["schedule", "--remove", "weekly-collection.task"]) == 0
    assert launch.calls == [("unschedule", Path.cwd() / "weekly-collection.task")]


def test_list_marks_deleted_tasks(folder, launch, capsys):
    gone = folder / "silinmis.task"
    launch.schedules = [(folder / "weekly-collection.task", "Weekly", "every Monday 09:00"), (gone, "Old", "every day 07:15")]
    assert cli.main(["schedule", "--list"]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 2
    assert "Weekly" in lines[0] and "every Monday 09:00" in lines[0] and "(file missing)" not in lines[0]
    assert "Old" in lines[1] and "every day 07:15" in lines[1] and str(gone) in lines[1] and "(file missing)" in lines[1]


def test_list_when_empty(launch, capsys):
    assert cli.main(["schedule", "--list"]) == 0
    assert "No task is scheduled." in capsys.readouterr().out


@pytest.mark.parametrize("argv", [
    ["schedule"], ["schedule", "--list", "x.task"], ["schedule", "--remove"],
    ["schedule", "--remove", "--list"], ["schedule", "--remove", "--list", "x.task"],
])
def test_schedule_wrong_usage(launch, capsys, argv):
    assert cli.main(argv) == 2
    assert "Usage" in capsys.readouterr().err and launch.calls == []


@pytest.mark.parametrize("argv", [
    ["schedule", "x.task"], ["schedule", "--remove", "x.task"], ["schedule", "--list"],
])
def test_a_system_without_a_scheduler(folder, launch, capsys, argv):
    launch.available = False
    assert cli.main(argv) == 1
    assert "only on macOS and Linux" in capsys.readouterr().err and launch.calls == []


@pytest.mark.parametrize("argv", [
    ["schedule", "x.task"], ["schedule", "--remove", "x.task"], ["schedule", "--list"],
])
def test_a_scheduler_that_cannot_work_here(folder, launch, capsys, argv):
    launch.reason = "This Linux has no systemd user session."
    assert cli.main(argv) == 1
    assert "no systemd user session" in capsys.readouterr().err and launch.calls == []
