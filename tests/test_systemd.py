"""Scheduling with systemd user timers (spec 14.1). Nothing here starts a real process or touches the real home folder."""
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from kostur.errors import Fault
from kostur.scheduler import common, systemd


def when(days, hour=9, minute=0, day=None):
    return SimpleNamespace(days=days, day=day, hour=hour, minute=minute)


class Recorder:
    """Records every command with the names of the unit files at that moment; `fail` maps a command word to (code, reason)."""

    def __init__(self, folder):
        self.folder = folder
        self.calls = []
        self.files = []
        self.fail = {}

    def __call__(self, args):
        self.calls.append(args)
        self.files.append(sorted(path.name for path in self.folder.glob("*")) if self.folder.exists() else [])
        return self.fail.get(args[2], (0, ""))

    def words(self):
        return [call[2:] for call in self.calls]


@pytest.fixture
def calls(tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setattr(Path, "home", lambda: home)
    monkeypatch.delenv("XDG_CONFIG_HOME", raising=False)
    recorder = Recorder(home / ".config" / "systemd" / "user")
    monkeypatch.setattr(common, "run", recorder)
    return recorder


def make_task(tmp_path, name="görev.task"):
    folder = tmp_path / "iş"
    folder.mkdir(exist_ok=True)
    task = folder / name
    task.write_text("x", encoding="utf-8")
    return task


def timer_of(task):
    return f"{common.label(task)}.timer"


def systemctl(*words):
    return ["systemctl", "--user", *words]


def value(text, key):
    """The values of every `key=` line."""
    return [line[len(key) + 1:] for line in text.splitlines() if line.startswith(key + "=")]


def split_command(line):
    """Reads an ExecStart line the way systemd does: quotes, C escapes, %% and $$."""
    arguments, current, quoted, started = [], [], False, False
    index = 0
    while index < len(line):
        char = line[index]
        index += 1
        if char == "\\":
            code = line[index]
            index += 1
            if code == "x":
                current.append(chr(int(line[index:index + 2], 16)))
                index += 2
            else:
                current.append({"n": "\n", "t": "\t", "\\": "\\", '"': '"'}[code])
        elif char == '"':
            quoted, started = not quoted, True
        elif char in " \t" and not quoted:
            if started or current:
                arguments.append("".join(current))
            current, started = [], False
        elif char in "%$" and line[index:index + 1] == char:
            current.append(char)
            index += 1
        else:
            assert char not in "%$", f"unescaped {char} in {line}"
            current.append(char)
    assert not quoted
    if started or current:
        arguments.append("".join(current))
    return arguments


NAMES = ["görev.task", 'a & "b" ç.task', "yüzde 100% $HOME ${x}.task", "ters\\eğik.task", "tab\tve\nsatır.task", "ctl\x01\x1f\x7f.task", "'tek'.task",
         "boşluk  çok;noktalı.task"]


@pytest.mark.parametrize("name", NAMES)
def test_exec_start_is_quoted_for_systemd(tmp_path, name):
    task = make_task(tmp_path, name)
    text = systemd.service(task)
    lines = value(text, "ExecStart")
    assert len(lines) == 1 and "\n" not in lines[0] and "\t" not in lines[0]
    assert split_command(lines[0]) == common.command(task)


def test_quoting_is_visible_in_the_line(tmp_path):
    task = make_task(tmp_path, 'a"b%c$d\\e.task')
    line = value(systemd.service(task), "ExecStart")[0]
    assert '\\"' in line and "%%" in line and "$$" in line and "\\\\" in line
    assert line.startswith(f'"{common.command(task)[0]}" "-P" "-m"')


def test_service_fields(tmp_path):
    task = make_task(tmp_path, 'a "b".task')
    text = systemd.service(task)
    assert "[Service]" in text and value(text, "Type") == ["oneshot"]
    assert value(text, "Environment") == ["PYTHONUTF8=1", "PYTHONIOENCODING=utf-8"]
    assert "WorkingDirectory" not in text and "StandardOutput" not in text and "LANG" not in text
    assert "Install" not in text and "Başlık" not in text
    assert value(text, "Description") and task.name not in value(text, "Description")[0]


@pytest.mark.parametrize("form, expected, text", [
    (when("day"), "*-*-* 09:00:00", "her gün 09:00"),
    (when("weekday", 8, 30), "Mon..Fri *-*-* 08:30:00", "her hafta içi 08:30"),
    (when("monday"), "Mon *-*-* 09:00:00", "her pazartesi 09:00"),
    (when("tuesday"), "Tue *-*-* 09:00:00", "her salı 09:00"),
    (when("wednesday"), "Wed *-*-* 09:00:00", "her çarşamba 09:00"),
    (when("thursday"), "Thu *-*-* 09:00:00", "her perşembe 09:00"),
    (when("friday", 17, 45), "Fri *-*-* 17:45:00", "her cuma 17:45"),
    (when("saturday"), "Sat *-*-* 09:00:00", "her cumartesi 09:00"),
    (when("sunday", 23, 5), "Sun *-*-* 23:05:00", "her pazar 23:05"),
    (when("month", day=15), "*-*-15 09:00:00", "her ayın 15. günü 09:00"),
    (when("month", 0, 0, day=1), "*-*-01 00:00:00", "her ayın 1. günü 00:00"),
])
def test_when_forms(tmp_path, form, expected, text):
    task = make_task(tmp_path)
    timer = systemd.timer(task, "Başlık", form)
    assert value(timer, "OnCalendar") == [expected]
    assert json.loads(value(timer, "X-Kostur")[0])["time"] == text


def test_timer_fields(tmp_path):
    task = make_task(tmp_path, 'a "b" ç.task')
    timer = systemd.timer(task, 'Haftalık "rapor" \\ %', when("monday"))
    assert value(timer, "Persistent") == ["true"] and value(timer, "AccuracySec") == ["1s"]
    assert value(timer, "WantedBy") == ["timers.target"]
    assert timer.index("[Unit]") < timer.index("[Timer]") < timer.index("[Install]")
    description = value(timer, "Description")
    assert len(description) == 1 and "Haftalık" not in description[0]
    (line,) = value(timer, "X-Kostur")
    assert line.isascii() and "\n" not in line
    assert json.loads(line) == {"task": str(task), "title": 'Haftalık "rapor" \\ %', "time": "her pazartesi 09:00"}
    assert timer.index("X-Kostur=") < timer.index("[Timer]")


def test_label_is_the_common_one(tmp_path):
    task = make_task(tmp_path)
    assert systemd._timer_path(task).name == f"{common.label(task)}.timer"
    assert systemd._service_path(task).name == f"{common.label(task)}.service"


def test_unit_folder_follows_xdg_only_when_absolute(tmp_path, monkeypatch, calls):
    home = Path.home()
    assert systemd._unit_dir() == home / ".config" / "systemd" / "user"
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "ayar"))
    assert systemd._unit_dir() == tmp_path / "ayar" / "systemd" / "user"
    for bad in ("", "göreli/yol", "."):
        monkeypatch.setenv("XDG_CONFIG_HOME", bad)
        assert systemd._unit_dir() == home / ".config" / "systemd" / "user"


def test_schedule_writes_both_files_and_enables(tmp_path, calls):
    task = make_task(tmp_path, 'a "b" 100%.task')
    systemd.schedule(task, "Başlık", when("monday"))
    folder = systemd._unit_dir()
    assert sorted(path.name for path in folder.iterdir()) == [f"{common.label(task)}.service", timer_of(task)]
    assert value(systemd._timer_path(task).read_text("utf-8"), "OnCalendar") == ["Mon *-*-* 09:00:00"]
    assert split_command(value(systemd._service_path(task).read_text("utf-8"), "ExecStart")[0]) == common.command(task)
    assert calls.calls[-1] == systemctl("enable", "--now", timer_of(task))


def test_the_order_of_commands_and_files(tmp_path, calls):
    task = make_task(tmp_path)
    timer, service = timer_of(task), f"{common.label(task)}.service"
    systemd.schedule(task, "Bir", when("monday"))
    assert calls.calls == [systemctl("stop", timer), systemctl("daemon-reload"), systemctl("clean", "--what=state", timer),
                           systemctl("enable", "--now", timer)]
    # the old timer is stopped before anything is replaced; the temporary files exist next to it
    assert service + ".tmp" in calls.files[0] and timer + ".tmp" in calls.files[0] and timer not in calls.files[0]
    assert calls.files[1] == [service, timer]  # daemon-reload sees the final files and no temporary ones
    assert calls.files[2] == calls.files[3] == [service, timer]


def test_schedule_twice_replaces_and_forgets_the_stamp(tmp_path, calls):
    task = make_task(tmp_path)
    timer = timer_of(task)
    systemd.schedule(task, "Bir", when("monday"))
    old = systemd._timer_path(task).read_text("utf-8")
    calls.calls.clear()
    calls.files.clear()
    systemd.schedule(task, "İki", when("day", 7, 15))
    assert calls.words() == [["stop", timer], ["daemon-reload"], ["clean", "--what=state", timer], ["enable", "--now", timer]]
    assert value(old, "OnCalendar") == ["Mon *-*-* 09:00:00"]
    assert systemd.scheduled() == [(task, "İki", "her gün 07:15")]
    assert not list(systemd._unit_dir().glob("*.tmp"))


def test_a_failing_clean_does_not_matter(tmp_path, calls):
    task = make_task(tmp_path)
    calls.fail["clean"] = (1, "Unit has no state")
    calls.fail["stop"] = (5, "not loaded")
    systemd.schedule(task, "Başlık", when("day"))
    assert systemd.scheduled() == [(task, "Başlık", "her gün 09:00")]
    assert calls.calls[-1][2:4] == ["enable", "--now"]


@pytest.mark.parametrize("failing", ["first", "second"])
def test_failing_write_keeps_the_old_schedule(tmp_path, calls, monkeypatch, failing):
    task = make_task(tmp_path)
    systemd.schedule(task, "Bir", when("monday"))
    before = {path.name: path.read_bytes() for path in systemd._unit_dir().iterdir()}
    calls.calls.clear()
    real, count = Path.write_text, []

    def full(self, data, *args, **kwargs):
        count.append(self)
        if failing == "first" or len(count) == 2:
            raise OSError("disk dolu")
        return real(self, data, *args, **kwargs)
    monkeypatch.setattr(Path, "write_text", full)
    with pytest.raises(Fault) as caught:
        systemd.schedule(task, "İki", when("day"))
    assert caught.value.code == "K503" and "disk dolu" in caught.value.message
    assert calls.calls == []
    assert {path.name: path.read_bytes() for path in systemd._unit_dir().iterdir()} == before
    assert systemd.scheduled() == [(task, "Bir", "her pazartesi 09:00")]


def test_failing_replace_leaves_no_temporary_file(tmp_path, calls, monkeypatch):
    task = make_task(tmp_path)

    def broken(self, target):
        raise OSError("izin yok")
    monkeypatch.setattr(Path, "replace", broken)
    with pytest.raises(Fault) as caught:
        systemd.schedule(task, "Başlık", when("day"))
    assert caught.value.code == "K503" and "izin yok" in caught.value.message
    assert list(systemd._unit_dir().iterdir()) == []


@pytest.mark.parametrize("failing", ["daemon-reload", "enable"])
def test_a_failing_command_leaves_nothing(tmp_path, calls, failing):
    task = make_task(tmp_path)
    timer = timer_of(task)
    calls.fail[failing] = (1, "Failed to connect to bus")
    with pytest.raises(Fault) as caught:
        systemd.schedule(task, "Başlık", when("day"))
    assert caught.value.code == "K503" and "Görev zamanlanamadı, sistem şunu söyledi: Failed to connect to bus" in caught.value.message
    assert list(systemd._unit_dir().iterdir()) == []
    assert systemd.scheduled() == []
    assert calls.words()[-1] == ["daemon-reload"]


def test_failing_enable_cleans_in_order(tmp_path, calls):
    task = make_task(tmp_path)
    timer = timer_of(task)
    calls.fail["enable"] = (1, "hata")
    with pytest.raises(Fault):
        systemd.schedule(task, "Başlık", when("day"))
    words = calls.words()
    assert words[3] == ["enable", "--now", timer]
    assert words[4] == ["disable", "--now", timer] and words[5] == ["daemon-reload"] and len(words) == 6
    assert calls.files[4] != [] and calls.files[5] == []  # the files are deleted between disable and the last daemon-reload


def test_unschedule(tmp_path, calls):
    task = make_task(tmp_path)
    assert systemd.unschedule(task) is False
    systemd.schedule(task, "Başlık", when("day"))
    task.unlink()
    calls.calls.clear()
    calls.files.clear()
    timer, service = timer_of(task), f"{common.label(task)}.service"
    assert systemd.unschedule(task) is True
    assert calls.calls == [systemctl("disable", "--now", timer), systemctl("clean", "--what=state", timer), systemctl("daemon-reload")]
    assert calls.files[1] == [service, timer]  # clean needs the unit loaded
    assert calls.files[2] == []  # daemon-reload comes after the deletion
    assert systemd.scheduled() == []
    assert systemd.unschedule(task) is False


def test_unschedule_with_only_a_service_file_reports_false(tmp_path, calls):
    task = make_task(tmp_path)
    systemd._unit_dir().mkdir(parents=True)
    systemd._service_path(task).write_text("[Service]\n", "utf-8")
    assert systemd.unschedule(task) is False
    assert not systemd._service_path(task).exists()


def test_scheduled_skips_foreign_and_corrupt(tmp_path, calls):
    task = make_task(tmp_path)
    other = make_task(tmp_path, "öteki.task")
    systemd.schedule(task, "Başlık", when("friday", 17, 45))
    folder = systemd._unit_dir()
    good = systemd._timer_path(task).read_text("utf-8")
    (folder / "backup.timer").write_text("[Timer]\nOnCalendar=daily\n", "utf-8")
    (folder / "kostur.yabanci.timer").write_text("[Timer]\nOnCalendar=daily\n", "utf-8")
    (folder / "kostur.bozuk.timer").write_text("[Unit]\nX-Kostur={bozuk\n", "utf-8")
    (folder / "kostur.eksik.timer").write_text('[Unit]\nX-Kostur={"task": "/a/b.task"}\n', "utf-8")
    (folder / "kostur.tur.timer").write_text('[Unit]\nX-Kostur={"task": 1, "title": 2, "time": 3}\n', "utf-8")
    (folder / "kostur.liste.timer").write_text("[Unit]\nX-Kostur=[]\n", "utf-8")
    (folder / "kostur.ikili.timer").write_bytes(b"[Unit]\nX-Kostur=\xff\xfe\n")
    (folder / "kostur.bos.timer").write_bytes(b"")
    (folder / f"{common.label(other)}.timer").write_text(good, "utf-8")  # right content, name of another task
    (folder / "kostur.0123456789abcdef.timer").write_text(good, "utf-8")  # right content, name not from its task
    assert systemd.scheduled() == [(task, "Başlık", "her cuma 17:45")]


def test_scheduled_without_a_folder(calls):
    assert systemd.scheduled() == []


def test_scheduled_keeps_turkish_text(tmp_path, calls):
    task = make_task(tmp_path, 'ğüşiöç "x" %.task')
    systemd.schedule(task, "Çalışma ŞİĞÜ \"x\" 100%", when("month", day=3))
    assert systemd.scheduled() == [(task, "Çalışma ŞİĞÜ \"x\" 100%", "her ayın 3. günü 09:00")]


def test_problem(calls):
    assert systemd.problem() is None
    assert calls.calls == [systemctl("show-environment")]
    calls.fail["show-environment"] = (1, "Failed to connect to bus: No medium found")
    reason = systemd.problem()
    assert "systemd" in reason and "zamanla" in reason and "hazirla" in reason


def test_problem_when_systemctl_is_missing(monkeypatch):
    monkeypatch.setattr(common.subprocess, "run", lambda *args, **kwargs: (_ for _ in ()).throw(FileNotFoundError("systemctl")))
    assert systemd.problem()


def test_warning(monkeypatch):
    monkeypatch.setattr(systemd.shutil, "which", lambda name: None)
    text = systemd.warning(Path("/a/b.task"))
    assert "notify-send" in text and "bekleyenler" in text
    monkeypatch.setattr(systemd.shutil, "which", lambda name: f"/usr/bin/{name}")
    assert systemd.warning(Path("/a/b.task")) is None


def test_notify_passes_text_as_arguments(calls):
    title, text = '-Rapor "A" & \\ \'b\'', 'Satır 1\nSatır "2" 3 bekliyor'
    systemd.notify(title, text)
    assert calls.calls[-1] == ["notify-send", "--", title, text]  # "--": a title may start with "-"


def test_notify_survives_a_missing_program(monkeypatch):
    monkeypatch.setattr(common.subprocess, "run", lambda *args, **kwargs: (_ for _ in ()).throw(FileNotFoundError("notify-send")))
    systemd.notify("a", "b")


def test_missed_runs_are_described_for_linux():
    assert "oturum" in systemd.MISSED and "bir kez" in systemd.MISSED
