"""The scheduler of the system the user works on (spec 14.1). One module per system, all with the same functions:
problem, schedule, unschedule, scheduled, warning, notify and the sentence MISSED."""
import sys


def current():
    """The module for this system, or None where scheduling does not exist."""
    if sys.platform == "darwin":
        from . import launchd
        return launchd
    if sys.platform.startswith("linux"):
        from . import systemd
        return systemd
    return None
