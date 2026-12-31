"""The commands behind the checks of .devflow/config.yml."""
import re
import shutil
import subprocess
import sys

import pytest

from tests.spec_tables import ROOT

RUNNER = ROOT / "checks" / "run_tests.py"


def run_tests(folder, source):
    (folder / "test_x.py").write_text(source, encoding="utf-8")
    done = subprocess.run([sys.executable, RUNNER, "test_x.py"], cwd=folder, capture_output=True, encoding="utf-8")
    return done.returncode, [line for line in done.stdout.splitlines() if not line.startswith(" ")]


def test_e01_t01_c1_one_line_per_test(tmp_path):
    source = """
import pytest

def test_good(): print("passed test_fake")
def test_bad(): print("passed test_fake"); assert False
@pytest.mark.skip
def test_later(): pass
@pytest.fixture
def broken(): raise OSError
def test_setup(broken): pass
@pytest.fixture
def leaking(): yield; raise OSError
def test_teardown(leaking): pass
@pytest.mark.parametrize("text", ["a b", "ş"])
def test_names(text): pass
"""
    _, lines = run_tests(tmp_path, source)
    assert lines == [
        "passed test_x.py::test_good",
        "failed test_x.py::test_bad",
        "skipped test_x.py::test_later",
        "failed test_x.py::test_setup",
        "failed test_x.py::test_teardown",
        "passed test_x.py::test_names[a b]",
        r"passed test_x.py::test_names[\u015f]",
    ]


@pytest.mark.parametrize("source, fails", [
    ("def test_good(): pass", False),
    ("def test_good(): pass\ndef test_bad(): assert False", True),
    ("import nowhere_to_be_found", True),
    ("", True),
], ids=["all pass", "one fails", "file does not load", "no test"])
def test_e01_t01_c2_exit_code(tmp_path, source, fails):
    code, _ = run_tests(tmp_path, source)
    assert (code != 0) == fails


@pytest.mark.parametrize("line, fails", [("", False), ("import kostur_libs", True), ("from kostur_libs.csv import driver", True)])
def test_e01_t01_c3_architecture_forbids_libs_in_the_core(tmp_path, line, fails):
    config = (ROOT / ".devflow" / "config.yml").read_text(encoding="utf-8")
    command = re.search(r"^  architecture: (.+)$", config, re.M)[1].split()
    for folder in ("kostur", "tests", "docs", "checks"):
        shutil.copytree(ROOT / folder, tmp_path / folder, ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copy(ROOT / "pyproject.toml", tmp_path)
    with (tmp_path / "kostur" / "verbs" / "__init__.py").open("a", encoding="utf-8") as core:
        core.write(f"\n{line}\n")
    done = subprocess.run([sys.executable, *command[1:]], cwd=tmp_path, capture_output=True, encoding="utf-8")
    assert (done.returncode != 0) == fails, done.stdout
