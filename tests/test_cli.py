"""The seven commands, on real files (spec 14, 17.4)."""
import shutil
import subprocess
import sys
from datetime import date

import pytest

from kostur import cli, env
from tests.spec_tables import ROOT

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
    return {p.relative_to(folder): p.read_bytes() for p in sorted(folder.rglob("*")) if p.is_file()}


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
    answer(monkeypatch, "evet")
    job = str(folder / "haftalik-tahsilat.task")

    def sent():
        return len((folder / "giden.csv").read_text("utf-8-sig").splitlines()) - 1
    assert cli.main(["calistir", job]) == 0 and sent() == 2
    assert (folder / "tahsilat.xlsx").exists()
    capsys.readouterr()
    assert cli.main(["calistir", job]) == 0 and sent() == 2
    assert "2 kayıt" in capsys.readouterr().out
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
    assert "Önce size sorulur: Email" in capsys.readouterr().out


def test_debug_follows_a_row(folder, capsys):
    assert cli.main(["debug", str(folder / "haftalik-tahsilat.task"), "--izle", "f-204"]) == 0
    out = capsys.readouterr().out
    assert "7. satır: duruyor" in out and "7. satır: elendi" in out
    cli.main(["debug", str(folder / "haftalik-tahsilat.task"), "--izle", "F-201"])
    assert "duruyor" in capsys.readouterr().out
    cli.main(["debug", str(folder / "haftalik-tahsilat.task"), "--izle", "F-999"])
    assert "hiçbir satırda bulunamadı" in capsys.readouterr().out


def test_columns(capsys):
    assert cli.main(["sutunlar", str(SAMPLES / "eposta/musteriler.xlsx")]) == 0
    assert "1 boş hücre" in capsys.readouterr().out
    orders = str(SAMPLES / "bolge/orders.csv")
    cli.main(["sutunlar", orders, "--format", "en-us"])
    assert "Date    tarih" in capsys.readouterr().out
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
