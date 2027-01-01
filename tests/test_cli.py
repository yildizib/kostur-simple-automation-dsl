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
    shutil.copytree(SAMPLES / "eposta", tmp_path / "is")
    monkeypatch.setattr(env, "date", Day)
    monkeypatch.setattr(Day, "now", date(2026, 12, 31))
    return tmp_path / "is"


def contents(folder):
    return {p.relative_to(folder): p.read_bytes() for p in sorted(folder.rglob("*")) if p.is_file() and p.name != "kilit"}


def answer(monkeypatch, reply):
    monkeypatch.setattr(env.LocalEnvironment, "ask", lambda self, question: reply)


def test_weekly_collection_dry_run(folder, capsys):
    before = contents(folder)
    assert cli.main(["dene", str(folder / "haftalik-tahsilat.task")]) == 0
    out = capsys.readouterr().out
    counts = [int(line.split("→ ")[1].split()[0]) for line in out.splitlines() if "→" in line]
    assert counts == [7, 6, 5, 5, 5, 5, 5, 5, 5, 5, 3, 3, 2]
    assert "12.500,50 TL" in out and "4.800 TL" in out and "M5 [B02]" in out and out.count("[B01]") == 1
    assert contents(folder) == before


def test_weekly_collection_run_twice_and_a_week_later(folder, capsys, monkeypatch):
    answer(monkeypatch, "yes")
    job = str(folder / "haftalik-tahsilat.task")

    def sent():
        return len((folder / "giden.csv").read_text("utf-8-sig").splitlines()) - 1
    assert cli.main(["calistir", job]) == 0 and sent() == 2
    assert (folder / "tahsilat.xlsx").exists()
    capsys.readouterr()
    assert cli.main(["calistir", job]) == 0 and sent() == 2
    assert "2 records" in capsys.readouterr().out
    monkeypatch.setattr(Day, "now", date(2027, 1, 7))
    assert cli.main(["calistir", job]) == 0 and sent() == 4
    assert not list(folder.glob(".kostur-*"))


def test_without_a_terminal_nothing_is_sent(folder):
    done = subprocess.run([sys.executable, "-m", "kostur.cli", "calistir", "haftalik-tahsilat.task"], cwd=folder,
                          stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8")
    assert done.returncode == 0 and "[B06]" in done.stdout and not (folder / "giden.csv").exists()


def test_errors_go_to_standard_error(folder, capsys):
    job = folder / "haftalik-tahsilat.task"
    job.write_text(job.read_text("utf-8").replace("Save   as tahsilat.xlsx", "Save   as faturalar.xlsx"), "utf-8")
    before = contents(folder)
    for command in ("kontrol", "dene", "debug", "calistir"):
        assert cli.main([command, str(job)]) == 1
        found = capsys.readouterr()
        assert "[K312]" in found.err and "→" not in found.out
    assert contents(folder) == before


def test_check_a_task_and_a_library(capsys):
    assert cli.main(["kontrol", str(SAMPLES / "kutuphane/cok-gecikenler.task")]) == 0
    assert cli.main(["kontrol", str(SAMPLES / "kutuphane/lib/rapor.lib")]) == 0
    assert capsys.readouterr().out == "Hata yok.\nHata yok.\n"


def test_explain_needs_no_data(folder, capsys):
    for file in folder.glob("*.xlsx"):
        file.unlink()
    assert cli.main(["acikla", str(folder / "haftalik-tahsilat.task")]) == 0
    assert "You are asked first: Email" in capsys.readouterr().out


def test_debug_follows_a_row(folder, capsys):
    assert cli.main(["debug", str(folder / "haftalik-tahsilat.task"), "--izle", "f-204"]) == 0
    out = capsys.readouterr().out
    assert "Followed faturalar.xlsx row 7: still there" in out and "row 7: dropped" in out
    cli.main(["debug", str(folder / "haftalik-tahsilat.task"), "--izle", "F-201"])
    assert "still there" in capsys.readouterr().out
    cli.main(["debug", str(folder / "haftalik-tahsilat.task"), "--izle", "F-999"])
    assert "was found in no row" in capsys.readouterr().out


def test_columns(capsys):
    assert cli.main(["sutunlar", str(SAMPLES / "eposta/musteriler.xlsx")]) == 0
    assert "1 boş hücre" in capsys.readouterr().out
    orders = str(SAMPLES / "bolge/orders.csv")
    cli.main(["sutunlar", orders, "--format", "en-us"])
    assert "Date    date" in capsys.readouterr().out
    assert cli.main(["sutunlar", orders, "--format", "yok"]) == 1
    assert cli.main(["sutunlar", str(SAMPLES / "README.md")]) == 1


def test_wrong_usage(folder, capsys):
    assert cli.main(["dene", "yok.task"]) == 2
    assert cli.main(["dene", str(folder / "faturalar.xlsx")]) == 2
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


def test_e02_t01_c1_prepare_then_approve_equals_a_normal_run(folder, tmp_path, monkeypatch, capsys):
    other = tmp_path / "other"
    shutil.copytree(folder, other)
    job = "haftalik-tahsilat.task"
    answer(monkeypatch, "y")
    assert cli.main(["calistir", str(other / job)]) == 0
    write_excel_files_later(monkeypatch)
    assert cli.main(["hazirla", str(folder / job)]) == 0
    assert not (folder / "giden.csv").exists() and "2 drafts" in capsys.readouterr().out.split("Hazırlandı:")[1]
    assert cli.main(["bekleyenler", str(folder)]) == 0
    assert job in capsys.readouterr().out
    assert cli.main(["onayla", str(folder / job)]) == 0
    assert (folder / "giden.csv").read_bytes() == (other / "giden.csv").read_bytes()
    ours, theirs = folder / "tahsilat.xlsx", other / "tahsilat.xlsx"
    assert ours.read_bytes() != theirs.read_bytes()  # the time in the file
    assert readable(ours) == readable(theirs)
    assert cli.main(["bekleyenler", str(folder)]) == 0
    assert "Nothing is waiting for approval." in capsys.readouterr().out


def test_e02_t01_c2_one_different_cell_is_found(folder, tmp_path):
    ours, theirs = folder / "faturalar.xlsx", tmp_path / "other.xlsx"
    book = openpyxl.load_workbook(ours)
    book.save(theirs)
    assert readable(ours) == readable(theirs)
    cell = book.active["A2"]
    cell.value = f"{cell.value}x"
    book.save(theirs)
    assert readable(ours) != readable(theirs)


def test_approving_without_preparation_or_after_a_change(folder, capsys):
    job = folder / "haftalik-tahsilat.task"
    assert cli.main(["onayla", str(job)]) == 1 and "Nothing is prepared for this task" in capsys.readouterr().err
    assert cli.main(["hazirla", str(job)]) == 0
    job.write_text(job.read_text("utf-8") + "\n", "utf-8")
    kept = contents(folder)
    assert cli.main(["onayla", str(job)]) == 1 and "[K510]" in capsys.readouterr().err
    assert contents(folder) == kept


def test_prepare_notifies_only_when_asked(folder, monkeypatch, capsys):
    shown = []
    monkeypatch.setattr(scheduler, "current", lambda: SimpleNamespace(notify=lambda title, text: shown.append((title, text))))
    job = folder / "haftalik-tahsilat.task"
    assert cli.main(["hazirla", str(job)]) == 0 and not shown
    assert "tahsilat.xlsx written" in capsys.readouterr().out
    assert cli.main(["hazirla", str(job), "--bildir"]) == 0
    assert len(shown) == 1 and "işlem onayınızı bekliyor" in shown[0][1] and "Ayşe" not in shown[0][1]
    (folder / "faturalar.xlsx").unlink()
    assert cli.main(["hazirla", str(job), "--bildir"]) == 1
    assert shown[-1][1] == "Hazırlık başarısız oldu." and "Hazırlık başarısız" in capsys.readouterr().err
    assert cli.main(["bekleyenler", str(folder)]) == 0 and "The preparation failed:" in capsys.readouterr().out


def test_a_scheduled_preparation_that_cannot_start_is_notified(folder, monkeypatch):
    import fcntl
    shown = []
    monkeypatch.setattr(scheduler, "current", lambda: SimpleNamespace(notify=lambda title, text: shown.append((title, text))))
    job = folder / "haftalik-tahsilat.task"
    (folder / ".kostur").mkdir()
    with open(folder / ".kostur/kilit", "a") as held:
        fcntl.flock(held, fcntl.LOCK_EX)
        assert cli.main(["hazirla", str(job), "--bildir"]) == 1
    assert shown == [(job.name, "Hazırlık yapılamadı.")]
    job.unlink()
    assert cli.main(["hazirla", str(job), "--bildir"]) == 2
    assert shown[1:] == [(job.name, "Görev dosyası bulunamadı, hazırlık yapılamadı.")]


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
    assert cli.main(["hazirla", str(folder / "haftalik-tahsilat.task"), "--bildir"]) == 0
    assert "bildirim gösterilemedi" in capsys.readouterr().err


def test_a_system_without_a_scheduler_cannot_notify(folder, monkeypatch, capsys):
    monkeypatch.setattr(scheduler, "current", lambda: None)
    assert cli.main(["hazirla", str(folder / "haftalik-tahsilat.task"), "--bildir"]) == 0
    assert "bildirim gösterilemedi" in capsys.readouterr().err


def test_a_damaged_waiting_file_is_listed_as_an_error(folder, capsys):
    job = folder / "haftalik-tahsilat.task"
    cli.main(["hazirla", str(job)])
    (folder / ".kostur/bekleyen" / f"{job.name}.json").write_bytes(b"{")
    capsys.readouterr()
    assert cli.main(["bekleyenler", str(folder)]) == 1 and "[K511]" in capsys.readouterr().err
    assert cli.main(["onayla", str(job)]) == 1
    assert cli.main(["bekleyenler", str(folder / "yok")]) == 2


def test_two_real_processes_cannot_run_together(folder):
    import fcntl
    (folder / ".kostur").mkdir()
    with open(folder / ".kostur/kilit", "a") as held:
        fcntl.flock(held, fcntl.LOCK_EX)
        before = contents(folder)
        for command in ("calistir", "hazirla", "onayla"):
            done = subprocess.run([sys.executable, "-m", "kostur.cli", command, "haftalik-tahsilat.task"], cwd=folder,
                                  stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8")
            assert done.returncode == 1 and "[K512]" in done.stderr
        assert contents(folder) == before
    done = subprocess.run([sys.executable, "-m", "kostur.cli", "hazirla", "haftalik-tahsilat.task"], cwd=folder,
                          stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8")
    assert done.returncode == 0


class FakeScheduler:
    """Stands in for a kostur.scheduler module and records what the command asks of it."""

    MISSED = "Kaçırılan çalışma şöyle ele alınır (deneme cümlesi)."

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


def test_zamanla_schedules_a_task(folder, launch, capsys):
    job = folder / "haftalik-tahsilat.task"
    assert cli.main(["zamanla", str(job)]) == 0
    assert len(launch.calls) == 1
    kind, path, title, when = launch.calls[0]
    assert (kind, path, title) == ("schedule", job, "Weekly collection follow-up")
    assert when.days == "monday" and when.hour == 9 and when.minute == 0
    out = capsys.readouterr().out
    assert "every Monday 09:00" in out and "hiçbir şey gönderilmez" in out
    assert f"kostur onayla {job}" in out and FakeScheduler.MISSED in out
    assert "Uyarı" not in out


def test_relative_path_becomes_absolute(folder, launch, monkeypatch):
    monkeypatch.chdir(folder)
    assert cli.main(["zamanla", "haftalik-tahsilat.task"]) == 0
    scheduled_path = launch.calls[0][1]
    assert scheduled_path.is_absolute() and scheduled_path == Path.cwd() / "haftalik-tahsilat.task"


def test_rescheduling_is_passed_on(folder, launch):
    job = str(folder / "haftalik-tahsilat.task")
    assert cli.main(["zamanla", job]) == 0 and cli.main(["zamanla", job]) == 0
    assert [call[0] for call in launch.calls] == ["schedule", "schedule"]


def test_warning_is_printed(folder, launch, capsys):
    launch.note = "Uyarı: Görev Masaüstü içinde."
    assert cli.main(["zamanla", str(folder / "haftalik-tahsilat.task")]) == 0
    assert "Uyarı: Görev Masaüstü içinde." in capsys.readouterr().out


def test_errors_schedule_nothing(folder, launch, capsys):
    job = folder / "haftalik-tahsilat.task"
    job.write_text(job.read_text("utf-8").replace("Save   as tahsilat.xlsx", "Save   as faturalar.xlsx"), "utf-8")
    assert cli.main(["zamanla", str(job)]) == 1
    assert "[K312]" in capsys.readouterr().err and launch.calls == []


def test_a_task_without_when_is_refused(folder, launch, capsys):
    job = folder / "haftalik-tahsilat.task"
    job.write_text("\n".join(line for line in job.read_text("utf-8").splitlines() if not line.startswith("When")), "utf-8")
    assert cli.main(["zamanla", str(job)]) == 1
    err = capsys.readouterr().err
    assert "When every Monday at 09:00" in err and launch.calls == []


def test_a_file_that_is_not_a_task_is_wrong_usage(folder, launch, capsys):
    assert cli.main(["zamanla", str(folder / "faturalar.xlsx")]) == 2
    assert "Beklenen dosya türü .task" in capsys.readouterr().err
    assert cli.main(["zamanla", str(folder / "yok.task")]) == 2
    assert launch.calls == [] and "Dosya bulunamadı" in capsys.readouterr().err


def test_schedule_fault_is_reported(folder, launch, capsys):
    launch.fault = Fault("K503", "Görev zamanlanamadı, sistem şunu söyledi: hata")
    assert cli.main(["zamanla", str(folder / "haftalik-tahsilat.task")]) == 1
    assert capsys.readouterr().err.strip().endswith("[K503]")


def test_kaldir_removes_a_schedule(folder, launch, capsys):
    job = folder / "haftalik-tahsilat.task"
    assert cli.main(["zamanla", "--kaldir", str(job)]) == 0
    assert launch.calls == [("unschedule", job)] and "kaldırıldı" in capsys.readouterr().out


def test_kaldir_without_a_schedule_says_so(folder, launch, capsys):
    launch.removed = False
    assert cli.main(["zamanla", "--kaldir", str(folder / "haftalik-tahsilat.task")]) == 1
    assert "yok" in capsys.readouterr().err


def test_kaldir_works_after_the_task_is_deleted(folder, launch, monkeypatch):
    job = folder / "haftalik-tahsilat.task"
    job.unlink()
    monkeypatch.chdir(folder)
    assert cli.main(["zamanla", "--kaldir", "haftalik-tahsilat.task"]) == 0
    assert launch.calls == [("unschedule", Path.cwd() / "haftalik-tahsilat.task")]


def test_liste_marks_deleted_tasks(folder, launch, capsys):
    gone = folder / "silinmis.task"
    launch.schedules = [(folder / "haftalik-tahsilat.task", "Haftalık", "her pazartesi 09:00"), (gone, "Eski", "her gün 07:15")]
    assert cli.main(["zamanla", "--liste"]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 2
    assert "Haftalık" in lines[0] and "her pazartesi 09:00" in lines[0] and "(dosya yok)" not in lines[0]
    assert "Eski" in lines[1] and "her gün 07:15" in lines[1] and str(gone) in lines[1] and "(dosya yok)" in lines[1]


def test_liste_when_empty(launch, capsys):
    assert cli.main(["zamanla", "--liste"]) == 0
    assert "Zamanlanmış görev yok." in capsys.readouterr().out


@pytest.mark.parametrize("argv", [
    ["zamanla"], ["zamanla", "--liste", "x.task"], ["zamanla", "--kaldir"],
    ["zamanla", "--kaldir", "--liste"], ["zamanla", "--kaldir", "--liste", "x.task"],
])
def test_zamanla_wrong_usage(launch, capsys, argv):
    assert cli.main(argv) == 2
    assert "Kullanım" in capsys.readouterr().err and launch.calls == []


@pytest.mark.parametrize("argv", [
    ["zamanla", "x.task"], ["zamanla", "--kaldir", "x.task"], ["zamanla", "--liste"],
])
def test_a_system_without_a_scheduler(folder, launch, capsys, argv):
    launch.available = False
    assert cli.main(argv) == 1
    assert "yalnızca macOS ve Linux" in capsys.readouterr().err and launch.calls == []


@pytest.mark.parametrize("argv", [
    ["zamanla", "x.task"], ["zamanla", "--kaldir", "x.task"], ["zamanla", "--liste"],
])
def test_a_scheduler_that_cannot_work_here(folder, launch, capsys, argv):
    launch.reason = "Bu Linux'ta systemd kullanıcı oturumu yok."
    assert cli.main(argv) == 1
    assert "systemd kullanıcı oturumu yok" in capsys.readouterr().err and launch.calls == []
