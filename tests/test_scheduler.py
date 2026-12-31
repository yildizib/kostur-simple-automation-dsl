"""The choice of scheduler and the one place that starts processes."""
import subprocess

import pytest

from kostur import scheduler
from kostur.scheduler import common, launchd, systemd


@pytest.mark.parametrize("platform, module", [
    ("darwin", launchd), ("linux", systemd), ("linux2", systemd), ("win32", None), ("freebsd14", None),
])
def test_current_follows_the_platform(monkeypatch, platform, module):
    monkeypatch.setattr(scheduler.sys, "platform", platform)
    assert scheduler.current() is module


@pytest.mark.parametrize("module", [launchd, systemd])
def test_every_scheduler_has_the_same_interface(module):
    for name in ("problem", "schedule", "unschedule", "scheduled", "warning", "notify"):
        assert callable(getattr(module, name))
    assert isinstance(module.MISSED, str) and module.MISSED


def test_run_returns_output_and_code():
    code, output = common.run(["/bin/sh", "-c", "echo merhaba; exit 3"])
    assert (code, output) == (3, "merhaba")


def test_run_survives_a_missing_program():
    code, output = common.run(["/yok/böyle/bir/program"])
    assert code == 1 and output


def test_run_survives_a_timeout(monkeypatch):
    def slow(*args, **kwargs):
        raise subprocess.TimeoutExpired("x", 30)
    monkeypatch.setattr(subprocess, "run", slow)
    assert common.run(["x"])[0] == 1
