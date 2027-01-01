"""E10-T08: a test for each criterion of epic E10; the comparison with the separate calculation is in `tests/comparison.py`."""
import re
from collections import Counter
from functools import cache

import pytest

from kostur import empty, table
from kostur.verbs import open as open_verb
from tests import comparison, model, patterns, test_docs, test_interrupted_outputs, test_samples
from tests.memory import World, task
from tests.spec_tables import ROOT, SPEC

CHUNK = 100


@pytest.fixture(autouse=True)
def every_row_is_named(monkeypatch):
    """A notice names five rows and counts the others; here it names them all, so that each one can be compared."""
    monkeypatch.setattr(empty, "_SHOWN", 10 ** 6)


@cache
def cases():
    return [comparison.generate(seed) for seed in comparison.seeds("files")]


# E10-C1: the comparison

@pytest.mark.parametrize("start", range(0, comparison.SIZES["files"].tasks, CHUNK))
def test_e10_c1_tasks_with_files_and_library_steps_give_what_a_separate_calculation_gives(start):
    part = cases()[start:start + CHUNK]
    compared = sum(comparison.compare_tables(case) for case in part)
    assert compared >= 0.8 * len(part)  # the others hold an `or` that every row meets, which is refused (K314)
    for case in part:
        comparison.compare_notices(case)


def test_e10_c1_at_least_500_tasks_with_a_library_step_are_compared_without_code_of_kostur():
    assert sum(comparison.compare_tables(case) for case in cases() if case.forms["library step"]) >= 500
    assert not re.search(r"^\s*(from|import) .*(kostur|tests)", (ROOT / "tests/model.py").read_text("utf-8"), re.M)


def test_e10_t08_c1_the_same_seed_gives_the_same_task():
    for seed in ("files-7", "files-77"):
        assert comparison.generate(seed) == comparison.generate(seed)
    assert len({case.text for case in cases()}) > 0.9 * len(cases())


def test_e10_t08_c1_the_tasks_use_files_folders_their_names_and_library_steps():
    forms = sum((case.forms for case in cases()), Counter())
    wanted = ["Open one", "Open several", "Open every", "file name as", "library step", "library step in a library", "a column of its own",
              "a column that is not given", *(f"parameter {kind}" for kind in ("column", "new column", "text", "number", "date", "yes/no"))]
    assert {form: forms[form] for form in wanted if forms[form] < 50} == {}
    notices = Counter(notice.code for case in cases() for notice in case.notices)
    inside = Counter(notice.code for case in cases() for notice in case.notices if isinstance(notice.line, tuple))
    assert set(notices) == {"B08", "B09", "B10", "B11", "B12", "B13"} and min(notices.values()) >= 20, notices
    assert set(inside) == {"B08", "B09", "B10", "B11"} and min(inside.values()) >= 20, inside
    paths = {path for case in cases() for path in case.files}
    assert {"Şubeler/İzmir.mem", "veri/İstanbul/Iğdır.mem", "ısparta.MEM"} <= paths


def test_e10_t08_c1_the_files_of_one_task_differ():
    several = [case for case in cases() if case.forms["Open several"]]
    assert all(len(case.files) > 1 for case in several)
    orders = [{tuple(rows[0]) for rows in case.files.values()} for case in several]  # the headers, which differ in the order of the columns
    assert sum(len(found) > 1 for found in orders) > 0.9 * len(several)


@pytest.mark.parametrize("owner, name, wrong", [
    (table.Table, "without", lambda found, columns: found),  # a column of the library's own stays
    (open_verb, "_stem", lambda file: file.rsplit("/", 1)[-1]),
    (table.Row, "place", lambda row: "a.mem row 2"),
])
def test_e10_t08_c1_a_wrong_result_is_found_and_printed_with_the_files_and_the_library(monkeypatch, owner, name, wrong):
    monkeypatch.setattr(owner, name, wrong)
    with pytest.raises(AssertionError) as found:
        for case in cases():
            comparison.compare_tables(case)
            comparison.compare_notices(case)
    text = str(found.value)
    assert f"seed {case.seed}" in text and case.text in text and case.library in text and all(f"{path}:\n" in text for path in case.files)


def test_e10_t08_c1_the_separate_calculation_knows_the_examples_of_the_spec():
    """It is no mirror of the program: a few results that were worked out by hand."""
    paths = ["b/İzmir.mem", "b/Iğdır.MEM", "b/old/x.mem", "b/~$y.mem", "b/.z.mem", "b/u.txt", "v.mem", "b/Çorum.mem"]
    assert model.files_of("b", ".mem", paths) == ["b/Çorum.mem", "b/Iğdır.MEM", "b/İzmir.mem"]
    both, notices = model.opened({"b/izmir.mem": [(2, {"k": 1})], "izmir.x": [(3, {"k": 2})]}, 5, {"k": "number"}, "Şube")
    assert [(row.values, row.origin) for row in both.rows] == [
        ({"k": 1, "Şube": "izmir"}, (("b/izmir.mem", 2),)), ({"k": 2, "Şube": "izmir"}, (("izmir.x", 3),))]
    assert notices == [model.Notice(5, "B12", ("izmir", ("b/izmir.mem", "izmir.x")))]
    inside = model.into_body(both, {"k": "amount"})
    assert list(inside.types) == ["amount", model.HIDDEN + "Şube"]
    made, _ = model.add(inside, 1, None, "Şube", "number", model.Column("amount"))  # the library's own, with a name of the task
    assert [row.values for row in model.out_of_body(made, {"amount": "k"}).rows] == [{"k": 1, "Şube": "izmir"}, {"k": 2, "Şube": "izmir"}]


# E10-C2: an interrupted output; every step of the writing is in tests/test_interrupted_outputs.py

@pytest.mark.parametrize("error", [KeyboardInterrupt, OSError])
def test_e10_c2_an_interrupted_writing_leaves_the_old_result_complete(tmp_path, error):
    test_interrupted_outputs.stop_at_every_step(tmp_path, error)


# E10-C3: what no longer works

ROWS = {"a.mem": ["who|paid", "Işık|no"]}


def in_library(line, call="S"):
    return task(f"Open a.mem\n{call}", "mem, l"), {"l": f"Library l\n\nStep S\n  who column\nDo\n  {line}\n"}


@pytest.mark.parametrize("text, libs, code, advice", [
    (task("Open a.mem", "mem, excel"), {}, "K610", "Write: Import mem"),
    (task("Open a.mem", "mem, csv"), {}, "K610", "Write: Import mem"),
    (*in_library("Open a.mem", "S\n  who who"), "K612", "in the task"),
    (*in_library("Open every .mem in b", "S\n  who who"), "K612", "in the task"),
    (*in_library("Match with a.mem by who", "S\n  who who"), "K612", "in the task"),
    (*in_library("Save as b.mem", "S\n  who who"), "K612", "in the task"),
    (*in_library("Keep paid is no", "S\n  who who"), "K611", "paid  column"),
])
def test_e10_c3_a_form_that_no_longer_works_is_refused_with_what_to_write(text, libs, code, advice):
    world = World(ROWS, libs)
    world.standard.libs |= {name: f"Library {name}\n\nFile .{name}\nNative read with mem, write with mem\n" for name in ("excel", "csv")}
    found = [d for d in world.check(text).report.errors if d.code == code]
    assert found and advice in found[0].message, [str(d) for d in world.check(text).report.sorted()]


# E10-C4, E10-T08-C4: the documents and the samples show every form

def test_e10_c4_every_form_of_use_open_and_libraries_is_in_the_documents_the_guide_and_the_samples():
    assert patterns.missing(patterns.texts()) == []  # the steps, with `Open`
    assert patterns.missing(patterns.head_texts(), "use") == []
    assert patterns.missing_in_libraries(patterns.library_texts()) == []


def test_e10_c4_every_example_parses():
    for example in test_docs.FOUND:
        test_docs.test_e02_t03_c2_example_parses(*example.values)


WITH_NEWS = [p for p in test_samples.TASKS if re.search(r"\bas (input|output)\b|^Import ", p.read_text("utf-8"), re.M)]


@pytest.mark.parametrize("path", WITH_NEWS, ids=lambda p: p.stem)
def test_e10_c4_every_sample_with_roles_or_libraries_gives_its_kept_result(path, tmp_path, capsys, monkeypatch):
    monkeypatch.undo()  # the notices are kept as a person sees them
    monkeypatch.setattr(test_samples.env, "date", test_samples.Day)
    monkeypatch.setattr(test_samples, "UPDATE", False)
    test_samples.test_sample(path, tmp_path, capsys, monkeypatch)


def test_e10_t08_c4_the_forms_of_use_open_and_libraries_come_from_the_grammar():
    use, step, library = ({form.text for form in patterns.forms(start=start)} for start in ("use", "step", "library"))
    assert {"as input", "as output", "replacing old", "every . <extension> in <folder>"} <= use
    assert {"Open <file>", ", <file>", "Open <every-file>", ", file name as <new-column>"} <= step
    assert {"Step <step-word> <do>", "File . <extension> Native <file-job>", "Format <format-field>", "new column",
            "read with <driver>"} <= library
    newer = SPEC.replace('"replacing old" ]', '"replacing old" | "for ever" ]').replace('"Format" , format-field', '"Shape" , format-field')
    assert {form.text for form in patterns.forms(newer, "use")} - use == {"for ever"}
    assert {form.text for form in patterns.forms(newer, "library")} - library == {"Shape <format-field>"}


@pytest.mark.parametrize("texts, missing, form, words", [
    (patterns.texts, patterns.missing, "every . <extension> in <folder>", r"every +\."),
    (patterns.texts, patterns.missing, ", file name as <new-column>", "file name as"),
    (patterns.head_texts, lambda shown: patterns.missing(shown, "use"), "replacing old", "replacing old"),
    (patterns.head_texts, lambda shown: patterns.missing(shown, "use"), "every . <extension> in <folder>", r"every +\."),
    (patterns.library_texts, patterns.missing_in_libraries, "Step <step-word> <do>", "Step "),
    (patterns.library_texts, patterns.missing_in_libraries, "Format <format-field>", "Format"),
])
def test_e10_t08_c4_a_missing_form_is_found_in_each_text(texts, missing, form, words):
    shown = texts()
    for name in shown:
        assert f"{form}: not in {name}" in missing({**shown, name: re.sub(words, "", shown[name])}), name


def test_e10_t08_c3_every_epic_criterion_has_a_test():
    """Each criterion of the epic that the plan names has a test that carries its ID."""
    plan = (ROOT / "docs/plan/E10-files-and-libraries/epic.md").read_text("utf-8")
    criteria = set(re.findall(r"\bE10-C(\d+)\b", plan))
    assert criteria == {"1", "2", "3", "4"}
    for number in criteria:
        assert any(name.startswith(f"test_e10_c{number}_") for name in globals()), number
