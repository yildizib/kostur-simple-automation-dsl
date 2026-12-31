"""Runs the tests and fails when they cover less of the changed files than the threshold.

    run_coverage.py <threshold in percent> [<changed file> ...]

Only the measured folders of [tool.coverage.run] count. Without a file the whole of them is measured.
"""
import os
import subprocess
import sys
import tomllib
from pathlib import Path


def main(threshold, *changed):
    measured = tomllib.loads(Path("pyproject.toml").read_text(encoding="utf-8"))["tool"]["coverage"]["run"]["source"]
    files = [name for name in changed if name.endswith(".py") and name.split("/")[0] in measured and Path(name).exists()]
    # A measurement that already runs around this script must not mix with the new one.
    env = {name: value for name, value in os.environ.items() if not name.startswith("COV")}
    tests = subprocess.run([sys.executable, "-m", "pytest", "-q", "--cov", "--cov-report="], env=env)
    if tests.returncode:
        return tests.returncode
    if changed and not files:
        print("No measured file changed.")
        return 0
    only = [f"--include={','.join(files)}"] if files else []
    return subprocess.run([sys.executable, "-m", "coverage", "report", f"--fail-under={threshold}", *only], env=env).returncode


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
