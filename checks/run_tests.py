"""Runs pytest and writes one line per test, `passed|failed|skipped <test>`, the form devflow reads.

The arguments go to pytest. The exit code is pytest's own: not zero when a test fails or none is found.
"""
import contextlib
import io
import sys

import pytest


class Results:
    """The outcome of every test, in the order they ran."""

    def __init__(self):
        self.outcomes = {}

    def pytest_runtest_logreport(self, report):
        # A test has three phases; an error in the setup or the teardown fails it too.
        if report.when == "call" or report.outcome != "passed":
            if self.outcomes.get(report.nodeid) != "failed":
                self.outcomes[report.nodeid] = report.outcome

    def pytest_collectreport(self, report):
        if report.outcome != "passed":
            self.outcomes[report.nodeid] = report.outcome


def main(args):
    results, output = Results(), io.StringIO()
    try:
        with contextlib.redirect_stdout(output):
            code = pytest.main(args, plugins=[results])
    finally:
        # Indented, so that no line of pytest or of a test looks like a result.
        for line in output.getvalue().splitlines():
            print(f"  {line}")
    for test, outcome in results.outcomes.items():
        print(outcome, test)
    return int(code)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
