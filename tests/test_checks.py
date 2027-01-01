"""The commands behind the checks of .devflow/config.yml."""
import functools
import http.server
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import zipfile

import pytest

from kostur_libs import LIBRARIES
from tests.spec_tables import ROOT

RUNNER = ROOT / "checks" / "run_tests.py"
CONFIG = (ROOT / ".devflow" / "config.yml").read_text(encoding="utf-8")


def run_check(name, folder, *more, env=None, **values):
    """Runs the command of a check as .devflow/config.yml gives it, with the tools of this Python.

    The scripts are the ones of this project, not of the folder, so that the coverage sees them.
    """
    program, *args = re.search(rf"^  {name}: (.+)$", CONFIG, re.M)[1].split()
    tool = program.removeprefix(".venv/bin/")
    command = [sys.executable] if tool == "python" else [sys.executable, "-m", tool.replace("-", "_")]
    for arg in args:
        value = values[arg.strip("{}")] if arg.startswith("{") else str(ROOT / arg) if arg.startswith("checks/") else arg
        command += value if isinstance(value, list) else [value]
    return subprocess.run([*command, *more], cwd=folder, capture_output=True, encoding="utf-8", env={**os.environ, **(env or {})})


def copy_project(folder):
    for name in ("kostur", "libs", "tests", "docs", "checks"):
        shutil.copytree(ROOT / name, folder / name, ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copy(ROOT / "pyproject.toml", folder)


def run_tests(folder, source):
    (folder / "test_x.py").write_text(source, encoding="utf-8")
    done = subprocess.run([sys.executable, RUNNER, "test_x.py"], cwd=folder, capture_output=True, encoding="utf-8")
    return done.returncode, [line for line in done.stdout.splitlines() if not line.startswith(" ")]


CHECKS = ("format", "lint", "unused_imports", "compile", "build", "tests", "architecture", "functional", "screen", "end_to_end",
          "coverage", "dependency_scan")


def undecided(config):
    """The checks of devflow that have neither a command nor the reason why they do not apply."""
    sections = re.findall(r"^(?:checks|not_applicable):\n((?:  .*\n|\n)*)", config, re.M)
    decided = re.findall(r"^  (\w+): *[^\s#]", "".join(sections), re.M)
    return [name for name in CHECKS if name not in decided]


def test_e01_c2_every_check_has_a_command_or_a_reason():
    assert undecided(CONFIG) == []


@pytest.mark.parametrize("name", CHECKS)
def test_e01_t04_c1_a_check_without_both_is_found(name):
    for left in (f"  {name}:", f"  {name}: # later", ""):
        config, changed = re.subn(rf"^  {name}: .+$", left, CONFIG, flags=re.M)
        assert changed == 1
        assert undecided(config) == [name]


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
    copy_project(tmp_path)
    with (tmp_path / "kostur" / "verbs" / "__init__.py").open("a", encoding="utf-8") as core:
        core.write(f"\n{line}\n")
    done = run_check("architecture", tmp_path)
    assert (done.returncode != 0) == fails, done.stdout


@pytest.mark.parametrize("check", ["format", "lint", "unused_imports", "compile"])
def test_e01_t02_c1_the_code_of_today_is_clean(check):
    done = run_check(check, ROOT)
    assert done.returncode == 0, done.stdout + done.stderr


@pytest.mark.parametrize("source, rule", [
    (f"x = '{'a' * 140}'\n", "E501"),
    ("x = 1 \n", "W291"),
    ("def a():\n    pass\ndef b():\n    pass\n", "E302"),
], ids=["long line", "blank at the end", "no blank lines"])
def test_a_wrong_layout_is_found(tmp_path, source, rule):
    copy_project(tmp_path)
    (tmp_path / "kostur" / "x.py").write_text(source, encoding="utf-8")
    done = run_check("format", tmp_path, "--output-format", "json")
    assert done.returncode != 0
    assert [found["code"] for found in json.loads(done.stdout)] == [rule]


@pytest.mark.parametrize("file", ["kostur/run_x.py", "libs/csv/x.py", "checks/x.py", "tests/test_x.py"])
def test_e01_t02_c2_an_unused_import_is_found(tmp_path, file):
    copy_project(tmp_path)
    (tmp_path / file).write_text("import json\n", encoding="utf-8")
    done = run_check("unused_imports", tmp_path)
    assert done.returncode != 0
    assert "F401" in done.stdout and file in done.stdout


HALF = "def used():\n    return 1\n\n\ndef unused():\n    a = 1\n    b = 2\n    return a + b\n"  # 3 of 6 lines


@pytest.mark.parametrize("changed, threshold, fails", [
    (["kostur/half.py"], "51", True),
    (["kostur/half.py"], "50", False),
    (["kostur/full.py"], "100", False),
    (["kostur/never_imported.py"], "1", True),
    (["README.md", "kostur/deleted.py", "tests/test_x.py"], "100", False),
    ([], "100", True),
], ids=["below", "at the threshold", "other file is low", "never imported", "nothing measured", "whole project"])
def test_e01_t02_c3_coverage_of_the_changed_files(tmp_path, changed, threshold, fails):
    for folder in ("kostur", "libs", "checks", "tests"):
        (tmp_path / folder).mkdir()
    shutil.copy(ROOT / "pyproject.toml", tmp_path)
    for name, source in {"__init__": "", "half": HALF, "full": "ONE = 1\n", "never_imported": "ONE = 1\n"}.items():
        (tmp_path / "kostur" / f"{name}.py").write_text(source, encoding="utf-8")
    test = "from kostur import full, half\n\n\ndef test_x():\n    assert half.used() == full.ONE\n"
    (tmp_path / "tests" / "test_x.py").write_text(test, encoding="utf-8")
    done = run_check("coverage", tmp_path, threshold=threshold, changed_files=changed)
    assert "1 passed" in done.stdout, done.stdout + done.stderr
    assert (done.returncode != 0) == fails, done.stdout + done.stderr


def test_e01_t02_c3_a_failing_test_fails_the_coverage(tmp_path):
    (tmp_path / "tests").mkdir()
    shutil.copy(ROOT / "pyproject.toml", tmp_path)
    (tmp_path / "tests" / "test_x.py").write_text("def test_x(): assert False\n", encoding="utf-8")
    assert run_check("coverage", tmp_path, threshold="0", changed_files=["README.md"]).returncode != 0


def test_e01_t03_c1_the_wheel_holds_every_standard_library(tmp_path):
    copy_project(tmp_path)
    for name in ("README.md", "LICENSE"):
        shutil.copy(ROOT / name, tmp_path)
    # Without isolation, so that the test downloads nothing; setuptools comes from the dev extra.
    done = run_check("build", tmp_path, "--no-isolation")
    assert done.returncode == 0, done.stdout + done.stderr
    [wheel] = (tmp_path / "dist").glob("*.whl")
    with zipfile.ZipFile(wheel) as file:
        packed = {name for name in file.namelist() if name.endswith(".lib")}
    assert packed == {f"kostur_libs/{path.relative_to(ROOT / 'libs').as_posix()}" for path in (ROOT / "libs").rglob("*.lib")}
    assert packed == {f"kostur_libs/{name}/{name}.lib" for name in LIBRARIES.names()}


def escaped(name):
    """pytest writes the non-ASCII letters of a test id as escapes."""
    return name.encode("unicode_escape").decode()


def test_e01_t03_c3_one_line_for_every_sample():
    done = run_check("functional", ROOT)
    assert done.returncode == 0, done.stdout + done.stderr
    samples = {path.relative_to(ROOT / "samples").as_posix() for path in (ROOT / "samples").rglob("*.task")}
    lines = [line for line in done.stdout.splitlines() if not line.startswith(" ")]
    assert samples and sorted(lines) == sorted(f"passed tests/test_samples.py::test_sample[{escaped(name)}]" for name in samples)


@pytest.fixture
def local_index(tmp_path):
    """A package index with `leaky` 1.0 and a vulnerability service that knows a hole in it, both on this machine."""
    root = tmp_path / "index"
    # pip-audit first updates the tools of its own temporary environment, so the index has them too, empty.
    for name in ("leaky", "pip", "wheel", "setuptools"):
        (root / name).mkdir(parents=True)
        wheel = f"{name}-1.0-py3-none-any.whl"
        with zipfile.ZipFile(root / name / wheel, "w") as file:
            info = f"{name}-1.0.dist-info"
            file.writestr(f"{info}/METADATA", f"Metadata-Version: 2.1\nName: {name}\nVersion: 1.0\n")
            file.writestr(f"{info}/WHEEL", "Wheel-Version: 1.0\nRoot-Is-Purelib: true\nTag: py3-none-any\n")
            file.writestr(f"{info}/RECORD", "")
        (root / name / "index.html").write_text(f'<a href="{wheel}">{wheel}</a>', encoding="utf-8")
    asked = []

    class Handler(http.server.SimpleHTTPRequestHandler):
        def do_POST(self):
            package = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            asked.append((package["package"]["name"], package["version"]))
            holes = {"vulns": [{"id": "TEST-1", "summary": "a hole", "affected": []}]} if self.path == "/holes" else {}
            body = json.dumps(holes).encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Handler, directory=root))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}", asked
    server.shutdown()
    server.server_close()


@pytest.mark.parametrize("service, fails", [("holes", True), ("clean", False)])
def test_e01_t02_c4_a_known_hole_in_a_runtime_dependency(tmp_path, local_index, service, fails):
    url, asked = local_index
    project = tmp_path / "project"
    project.mkdir()
    # The dev dependency is not in the index: the scan would stop if it looked at more than the runtime.
    source = '[project]\nname = "x"\nversion = "1"\ndependencies = ["leaky"]\noptional-dependencies.dev = ["not-in-the-index"]\n'
    (project / "pyproject.toml").write_text(source, encoding="utf-8")
    env = {"PIP_INDEX_URL": url, "PIP_CONFIG_FILE": os.devnull, "PIP_NO_CACHE_DIR": "1"}
    done = run_check("dependency_scan", project, "-s", "osv", "--osv-url", f"{url}/{service}", env=env)
    assert asked == [("leaky", "1.0")], done.stdout + done.stderr
    assert (done.returncode != 0) == fails, done.stdout + done.stderr
    assert ("TEST-1" in done.stdout) == fails
