"""What every scheduler shares."""
import hashlib
import subprocess
import sys

PREFIX = "kostur."


def run(args):
    """The only place that starts a process. Returns (exit code, output); never raises."""
    try:
        done = subprocess.run(args, capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired) as error:
        return 1, str(error)
    return done.returncode, (done.stderr or done.stdout).strip()


def label(task):
    digest = hashlib.sha256(str(task).encode("utf-8")).hexdigest()[:16]
    return f"{PREFIX}{digest}"


def command(task):
    # -P: a file such as json.py in the task folder must not replace a Python module
    return [sys.executable, "-P", "-m", "kostur.cli", "prepare", "--notify", str(task)]
