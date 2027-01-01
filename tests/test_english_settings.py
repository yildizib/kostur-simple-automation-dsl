"""E08-T04: the settings, the drafts and the scheduled jobs carry English names. Nothing here sends e-mail."""
import plistlib
from types import SimpleNamespace

import pytest

from kostur.compiler import Host, compile_task, compute_task
from kostur.env import MemoryEnvironment
from kostur.errors import Fault
from kostur.runner import EffectRunner
from kostur.scheduler import common, launchd, systemd
from kostur_libs import LIBRARIES
from kostur_libs.smtp import driver as smtp
from tests.memory import task
from tests.test_std import DRIVERS
from tests.test_smtp import folder, settings

OLD = ("sunucu", "gonderen", "guvenlik", "kullanici", "eposta", "giden", "SIFRE", "KOSTUR_ZAMAN", "KOSTUR_BASLIK")


def test_e08_t04_c1_settings_are_read_from_email_toml(monkeypatch):
    found = smtp.read_settings(folder(settings()))
    assert smtp.SETTINGS == "email.toml" and smtp.PASSWORD == "KOSTUR_SMTP_PASSWORD"
    assert set(found) == {"server", "port", "security", "user", "sender"}
    monkeypatch.setenv("KOSTUR_SMTP_SIFRE", "old")
    monkeypatch.delenv("KOSTUR_SMTP_PASSWORD", raising=False)
    monkeypatch.setattr(smtp, "_keychain", lambda server, user: None)
    with pytest.raises(Fault):
        smtp.find_password("s", "u")
    monkeypatch.setenv("KOSTUR_SMTP_PASSWORD", "new")
    assert smtp.find_password("s", "u") == "new"


def test_e08_t04_c1_the_old_file_and_keys_are_not_read():
    old = MemoryEnvironment({"eposta.toml": b'sunucu = "x"\ngonderen = "a@b.com"\n'})
    with pytest.raises(Fault) as fault:
        smtp.read_settings(old)
    assert "email.toml" in fault.value.message
    with pytest.raises(Fault) as fault:
        smtp.read_settings(folder('sunucu = "x"\ngonderen = "a@b.com"\n'))
    assert "unknown setting: sunucu" in fault.value.message


def test_e08_t04_c2_the_drafts_have_english_columns():
    """Since E11-T02 there is no outbox.csv; the task names the file of its drafts."""
    steps = 'Open a.csv\nDraft email as d.csv\n  to ad\n  subject "s"\n  body "b"'
    env = MemoryEnvironment({"a.csv": b"ad\na@b.com\n"})
    host = Host(env, DRIVERS, LIBRARIES)
    compiled = compile_task(task(steps, "", "a.csv, d.csv").encode(), host)
    assert EffectRunner(compiled.program, ctx := compute_task(compiled, host), env).apply(ctx.effects)
    assert env.files["d.csv"].decode("utf-8-sig").splitlines() == ["to;subject;body;last sent", "a@b.com;s;b;"]


def when(days, hour=9, minute=0, day=None):
    return SimpleNamespace(days=days, day=day, hour=hour, minute=minute)


def test_e08_t04_c3_the_launchd_job_is_english_and_uses_the_new_commands(tmp_path):
    task = tmp_path / "a.task"
    task.write_text("x", encoding="utf-8")
    data = plistlib.loads(launchd.plist(task, "Title", when("monday")))
    assert data["ProgramArguments"][-3:-1] == ["prepare", "--notify"]
    assert data["Label"].startswith("kostur.") and {"KOSTUR_TITLE", "KOSTUR_WHEN"} <= set(data["EnvironmentVariables"])
    assert data["EnvironmentVariables"]["KOSTUR_WHEN"] == "every Monday 09:00"


def test_e08_t04_c3_the_systemd_units_are_english_and_use_the_new_commands(tmp_path, monkeypatch):
    task = tmp_path / "a.task"
    task.write_text("x", encoding="utf-8")
    assert common.command(task)[-3:-1] == ["prepare", "--notify"]
    assert "Turkish" not in systemd.DESCRIPTION and systemd.DESCRIPTION.replace("Koştur", "").isascii()
    assert systemd._service_path(task).name.startswith("kostur.") and systemd._timer_path(task).name.startswith("kostur.")


@pytest.mark.parametrize("text, setting", [
    ('sender = "a@b.com"', "server"), ('server = "x"', "sender"), (settings(security="none"), "security"),
    (settings(port=0), "port"), ('server = "x"\nsender = "a@b.com"\nuser = 1', "user"),
])
def test_e08_t04_c4_a_wrong_setting_is_named_by_its_new_name(text, setting):
    with pytest.raises(Fault) as fault:
        smtp.read_settings(folder(text))
    message = fault.value.message
    assert setting in message
    assert not any(word in message for word in OLD[:5])
    assert not any(letter in message for letter in "ığüşöçİĞÜŞÖÇ")


def test_e08_t04_c4_a_missing_file_and_a_missing_password_are_english(monkeypatch):
    with pytest.raises(Fault) as fault:
        smtp.read_settings(folder())
    assert "email.toml" in fault.value.message and fault.value.message.isascii()
    monkeypatch.delenv("KOSTUR_SMTP_PASSWORD", raising=False)
    monkeypatch.setattr(smtp, "_keychain", lambda server, user: None)
    with pytest.raises(Fault) as fault:
        smtp.find_password("s", "u")
    assert fault.value.message.isascii() and "no password found" in fault.value.message
