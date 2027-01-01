"""Scheduling a task with the macOS launchd of the user (spec 14.1)."""
import os
import plistlib
from pathlib import Path
from xml.parsers.expat import ExpatError

from ..errors import Fault
from ..explain import when_text
from . import common

WEEKDAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
SLOW_FOLDERS = ["Desktop", "Documents", "Downloads", "Library/Mobile Documents"]
TITLE_KEY = "KOSTUR_BASLIK"
TIME_KEY = "KOSTUR_ZAMAN"


MISSED = "If the computer is off or nobody is logged in at that time, this run is missed."


def problem():
    return None


def _plist_path(task):
    return Path.home() / "Library" / "LaunchAgents" / f"{common.label(task)}.plist"


def _domain():
    return f"gui/{os.getuid()}"


def _intervals(when):
    at = {"Hour": when.hour, "Minute": when.minute}
    if when.days == "weekday":
        return [{"Weekday": number, **at} for number in range(1, 6)]
    if when.days in WEEKDAYS:
        return [{"Weekday": (WEEKDAYS.index(when.days) + 1) % 7, **at}]
    if when.days == "month":
        return [{"Day": when.day, **at}]
    return [at]


def plist(task, title, when):
    folder = task.parent
    return plistlib.dumps({
        "Label": common.label(task),
        "ProgramArguments": common.command(task),
        "WorkingDirectory": str(folder),
        "StartCalendarInterval": _intervals(when),
        "RunAtLoad": False,
        "StandardOutPath": str(folder / ".kostur" / "zamanlayici.log"),
        "StandardErrorPath": str(folder / ".kostur" / "zamanlayici.log"),
        # launchd starts with an almost empty environment; without this Turkish output fails
        "EnvironmentVariables": {"LANG": "tr_TR.UTF-8", "PYTHONIOENCODING": "utf-8", TITLE_KEY: title,
                                 TIME_KEY: when_text(when)},
    })


def schedule(task, title, when):
    path = _plist_path(task)
    temporary = path.with_name(path.name + ".tmp")
    try:
        (task.parent / ".kostur").mkdir(exist_ok=True)  # launchd does not create the log folder
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary.write_bytes(plist(task, title, when))
        common.run(["launchctl", "bootout", f"{_domain()}/{common.label(task)}"])
        temporary.replace(path)
    except OSError as error:
        temporary.unlink(missing_ok=True)
        raise Fault("K503", f"The schedule file could not be written: {error}") from error
    code, reason = common.run(["launchctl", "bootstrap", _domain(), str(path)])
    if code != 0:
        path.unlink(missing_ok=True)
        raise Fault("K503", f"The task could not be scheduled, the system said: {reason}")


def unschedule(task):
    path = _plist_path(task)
    common.run(["launchctl", "bootout", f"{_domain()}/{common.label(task)}"])
    existed = path.exists()
    path.unlink(missing_ok=True)
    return existed


def scheduled():
    """(task path, title, time text) of every Koştur schedule; foreign and corrupt files are skipped."""
    found = []
    for path in sorted((Path.home() / "Library" / "LaunchAgents").glob(f"{common.PREFIX}*.plist")):
        try:
            data = plistlib.loads(path.read_bytes())
            task = Path(data["ProgramArguments"][-1])
            title = data["EnvironmentVariables"][TITLE_KEY]
            text = data["EnvironmentVariables"][TIME_KEY]
        except (OSError, ValueError, KeyError, IndexError, TypeError, ExpatError):
            continue
        if data.get("Label") == path.stem == common.label(task):
            found.append((task, title, text))
    return found


def warning(task):
    resolved = task.resolve()
    home = Path.home().resolve()
    if any(resolved.is_relative_to(home / folder) for folder in SLOW_FOLDERS):
        return ("Warning: The task is in Desktop, Documents, Downloads or iCloud Drive. "
                "macOS may not let it run in the background; move the task to another folder.")
    return None


def notify(title, text):
    """Shows a notification; title and text travel as arguments so nothing is interpreted as script."""
    script = ["on run argv", "display notification (item 2 of argv) with title (item 1 of argv)", "end run"]
    args = ["osascript"] + [part for line in script for part in ("-e", line)] + ["--", title, text]
    common.run(args)  # run never raises, so a missing notification cannot break a run
