"""Scheduling with the systemd user timers of the user (spec 14.1)."""
import json
import os
import shutil
from pathlib import Path

from ..errors import Fault
from ..explain import when_text
from . import common

DAYS = {"monday": "Mon", "tuesday": "Tue", "wednesday": "Wed", "thursday": "Thu", "friday": "Fri", "saturday": "Sat", "sunday": "Sun"}
INFO_KEY = "X-Kostur"  # systemd ignores keys that start with X-
DESCRIPTION = "Koştur scheduled task preparation"
MISSED = "If the computer is off or nobody is logged in at that time, the missed run is made once at the next login."
NO_SESSION = ("This Linux has no systemd user session, so `zamanla` cannot work. "
              "You can start `kostur hazirla` by hand or with another scheduler.")
ESCAPES = {"\\": "\\\\", '"': '\\"', "\n": "\\n", "\t": "\\t", "%": "%%", "$": "$$"}


def _systemctl(*words):
    return common.run(["systemctl", "--user", *words])


def problem():
    code, _ = _systemctl("show-environment")  # is-system-running fails for "degraded", which is fine for us
    return None if code == 0 else NO_SESSION


def _unit_dir():
    configured = os.environ.get("XDG_CONFIG_HOME", "")
    base = Path(configured) if os.path.isabs(configured) else Path.home() / ".config"
    return base / "systemd" / "user"


def _service_path(task):
    return _unit_dir() / f"{common.label(task)}.service"


def _timer_path(task):
    return _unit_dir() / f"{common.label(task)}.timer"


def _quote(argument):
    parts = []
    for char in argument:
        if char in ESCAPES:
            parts.append(ESCAPES[char])
        elif ord(char) < 32 or ord(char) == 127:
            parts.append(f"\\x{ord(char):02x}")
        else:
            parts.append(char)
    return '"' + "".join(parts) + '"'


def service(task):
    arguments = " ".join(_quote(argument) for argument in common.command(task))
    return "\n".join([
        "[Unit]", f"Description={DESCRIPTION}", "",
        "[Service]", "Type=oneshot", f"ExecStart={arguments}",
        "Environment=PYTHONUTF8=1", "Environment=PYTHONIOENCODING=utf-8", "",
    ])


def _calendar(when):
    time = f"{when.hour:02d}:{when.minute:02d}:00"
    if when.days == "day":
        return f"*-*-* {time}"
    if when.days == "weekday":
        return f"Mon..Fri *-*-* {time}"
    if when.days == "month":
        return f"*-*-{when.day:02d} {time}"
    return f"{DAYS[when.days]} *-*-* {time}"


def timer(task, title, when):
    info = json.dumps({"task": str(task), "title": title, "time": when_text(when)}, ensure_ascii=True)
    return "\n".join([
        "[Unit]", f"Description={DESCRIPTION}", f"{INFO_KEY}={info}", "",
        "[Timer]", f"OnCalendar={_calendar(when)}",
        "Persistent=true",  # a run missed while the computer was off happens once at the next login
        "AccuracySec=1s", "",
        "[Install]", "WantedBy=timers.target", "",
    ])


def _temporary(path):
    return path.with_name(path.name + ".tmp")


def _write_temporaries(task, title, when):
    _unit_dir().mkdir(parents=True, exist_ok=True)
    _temporary(_service_path(task)).write_text(service(task), encoding="utf-8")
    _temporary(_timer_path(task)).write_text(timer(task, title, when), encoding="utf-8")


def _forget_temporaries(task):
    _temporary(_service_path(task)).unlink(missing_ok=True)
    _temporary(_timer_path(task)).unlink(missing_ok=True)


def _remove(task):
    _service_path(task).unlink(missing_ok=True)
    _timer_path(task).unlink(missing_ok=True)


def schedule(task, title, when):
    unit = f"{common.label(task)}.timer"
    try:
        _write_temporaries(task, title, when)
    except OSError as error:
        _forget_temporaries(task)
        raise Fault("K503", f"The schedule file could not be written: {error}") from error
    _systemctl("stop", unit)
    try:
        _temporary(_service_path(task)).replace(_service_path(task))
        _temporary(_timer_path(task)).replace(_timer_path(task))
    except OSError as error:
        _forget_temporaries(task)
        raise Fault("K503", f"The schedule file could not be written: {error}") from error
    code, reason = _systemctl("daemon-reload")
    if code == 0:
        # Persistent= keeps the stamp of an earlier schedule, and a new one would run at once; failing is fine, there may be no stamp
        _systemctl("clean", "--what=state", unit)
        code, reason = _systemctl("enable", "--now", unit)
    if code != 0:
        _systemctl("disable", "--now", unit)
        _remove(task)
        _systemctl("daemon-reload")
        raise Fault("K503", f"The task could not be scheduled, the system said: {reason}")


def unschedule(task):
    unit = f"{common.label(task)}.timer"
    existed = _timer_path(task).exists()
    _systemctl("disable", "--now", unit)
    _systemctl("clean", "--what=state", unit)  # needs the unit loaded and stopped, so before the files go
    _remove(task)
    _systemctl("daemon-reload")
    return existed


def _read_info(path):
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith(f"{INFO_KEY}="):
            return json.loads(line[len(INFO_KEY) + 1:])
    return None


def scheduled():
    """(task path, title, time text) of every Koştur schedule; foreign and corrupt files are skipped."""
    found = []
    for path in sorted(_unit_dir().glob(f"{common.PREFIX}*.timer")):
        try:
            info = _read_info(path)
            task, title, text = Path(info["task"]), info["title"], info["time"]
        except (OSError, ValueError, KeyError, TypeError):
            continue
        if isinstance(title, str) and isinstance(text, str) and path.stem == common.label(task):
            found.append((task, title, text))
    return found


def warning(task):
    if shutil.which("notify-send") is None:
        return ("Warning: notify-send was not found, so no notice can be shown. "
                "You can see the result of the preparation with `kostur bekleyenler`.")
    return None


def notify(title, text):
    common.run(["notify-send", "--", title, text])  # run never raises, so a missing notification cannot break a run
