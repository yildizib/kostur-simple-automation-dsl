"""E10-T03: the file types of the tool are known by their extension and need no Import."""
import re
from pathlib import Path

import pytest

from kostur import cli
from kostur.compiler import Host, check_library, compile_task, describe_file
from kostur.env import LocalEnvironment, MemoryEnvironment
from kostur.errors import Fault
from kostur_libs import LIBRARIES
from tests.test_std import DRIVERS, book, host

ROOT = Path(__file__).parents[1]
STEPS = "Do\n  Open a.csv\n  Save as b.xlsx\n"


def errors(text, **files):
    return [(d.line, d.code, d.message) for d in compile_task(text.encode(), host(**files)).report.errors]


@pytest.mark.parametrize("imports", ["", "Import en-us\n", "Import masking, en-us\n"])
@pytest.mark.parametrize("source, result", [("a.csv", "b.xlsx"), ("a.xlsx", "b.csv"), ("a.CSV", "b.XLSX")])
def test_e10_t03_c1_excel_and_csv_need_no_import(tmp_path, capsys, imports, source, result):
    data = book(["name", "note"], ["Ali", "x"], ["Can", "y"]) if source == "a.xlsx" else b"name;note\nAli;x\nCan;y\n"
    (tmp_path / source).write_bytes(data)
    (tmp_path / "t.task").write_text(f"T\n{imports}Use {source}, {result} as output\nDo\n  Open {source}\n"
                                     f"  Keep note is y\n  Save as {result}\n", "utf-8")
    assert cli.main(["run", str(tmp_path / "t.task")]) == 0, capsys.readouterr().err
    table, *_ = describe_file(result, Host(LocalEnvironment(tmp_path), DRIVERS, LIBRARIES))
    assert [row.values for row in table.rows] == [{"name": "Can", "note": "y"}]


@pytest.mark.parametrize("imports, fix", [
    ("excel", ".xlsx files are known without an import. Delete the Import line."),
    ("csv", ".csv files are known without an import. Delete the Import line."),
    ("excel, csv", ".xlsx, .csv files are known without an import. Delete the Import line."),
    ("excel, masking, en-us", ".xlsx files are known without an import. Write: Import masking, en-us"),
    ("masking, csv, en-us, excel", ".csv, .xlsx files are known without an import. Write: Import masking, en-us"),
])
def test_e10_t03_c2_an_import_of_a_file_type_is_refused_with_the_line_to_write(imports, fix):
    found = errors(f"T\nImport {imports}\nUse a.csv, b.xlsx\n{STEPS}", a_csv=b"name;note\nAli;x\n")
    assert found == [(2, "K610", fix)]
    shown = re.search(r"Write: (.+)", fix)
    repaired = f"T\n{shown[1] if shown else ''}\nUse a.csv, b.xlsx\n{STEPS}"
    assert errors(repaired, a_csv=b"name;note\nAli;x\n") == []


def test_e10_t03_c2_a_library_cannot_import_them_either():
    report = check_library(b"Library l\nImport csv, masking\nStep S\nDo\n  Show\n", "l", host())
    assert [(d.code, d.message) for d in report.errors] == [
        ("K610", ".csv files are known without an import. Write: Import masking")]


def test_e10_t03_c3_an_unknown_extension_names_the_known_ones():
    found = errors("T\nUse a.pdf\nDo\n  Open a.pdf\n")
    assert found == [(4, "K401", "The file type .pdf is not known. The known ones: .csv, .xlsx")]
    with pytest.raises(Fault) as caught:
        describe_file("a.pdf", host())
    assert caught.value.code == "K401" and ".csv, .xlsx" in caught.value.message


def own(text):
    return Host(MemoryEnvironment({"a.q": b"name\nAli\n", "a.csv": b"name\nAli\n", "lib/mine.lib": text}), DRIVERS, LIBRARIES)


def test_e10_t03_c3_a_type_of_an_imported_library_is_known_too():
    library = b"Library mine\nFile .q\nNative read with csv\n"
    task = "T\n{}Use a.q, a.z\nDo\n  Open a.{}\n"
    assert compile_task(task.format("Import mine\n", "q").encode(), own(library)).ok
    (error,) = compile_task(task.format("Import mine\n", "z").encode(), own(library)).report.errors
    assert error.message == "The file type .z is not known. The known ones: .csv, .q, .xlsx"
    (error,) = compile_task(task.format("", "q").encode(), own(library)).report.errors
    assert error.message == "The file type .q is not known. The known ones: .csv, .xlsx"


def test_e10_t03_c3_an_own_type_comes_before_the_standard_one():
    compiled = compile_task(b"T\nImport mine\nUse a.csv, b.csv\nDo\n  Open a.csv\n  Save as b.csv\n",
                            own(b"Library mine\nFile .csv\nNative read with csv\n"))
    assert [(d.code, d.line) for d in compiled.report.errors] == [("K401", 6)]  # the own one cannot write


def test_e10_t03_c4_nothing_shows_the_old_lines():
    documents = [ROOT / "README.md", ROOT / "libs" / "README.md", *(ROOT / "docs" / "language").glob("*.md"),
                 *(ROOT / "docs" / "skills").rglob("*.md"), *(ROOT / "docs" / "release-notes").glob("0.2.0.md")]
    samples = [path for path in (ROOT / "samples").rglob("*") if path.suffix in (".task", ".lib", ".md")]
    assert len(samples) > 50 and len(documents) > 8
    for path in documents + samples:
        for line in path.read_text("utf-8").splitlines():
            assert not re.match(r"\s*Import\b.*\b(excel|csv)\b", line), (path, line)
            if re.search(r"Import [^`]*\b(excel|csv)\b", line):  # named only to say that it is refused
                assert "K610" in line or "delete the word" in line, (path, line)


def test_e10_t03_c4_the_kept_results_do_not_know_the_change():
    """The results themselves are compared by test_samples.py; here: none of them was taken from a refused task."""
    kept = [path.read_text("utf-8") for path in (ROOT / "tests" / "expected").rglob("*") if path.is_file()]
    assert len(kept) >= 50 and not any("K610" in text or "K401" in text for text in kept)
