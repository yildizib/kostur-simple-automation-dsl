"""E09-T09: a test for each criterion of epic E09; the comparison with the separate calculation is in `tests/comparison.py`."""
import re
from collections import Counter
from decimal import Decimal
from functools import cache

import pytest

from kostur import empty
from kostur.parser import parse_task
from kostur.verbs import groups
from tests import comparison, model, patterns, test_docs, test_samples
from tests.memory import World, task
from tests.spec_tables import ROOT, SPEC

CHUNK = 100
SIZES = ("small", "medium", "large")  # "files" belongs to E10: tests/test_epic_e10.py
CHUNKS = [pytest.param(size, start, id=f"{size}-{start}")
          for size in SIZES for start in range(0, comparison.SIZES[size].tasks, CHUNK)]


@pytest.fixture(autouse=True)
def every_row_is_named(monkeypatch):
    """A notice names five rows and counts the others; here it names them all, so that each one can be compared."""
    monkeypatch.setattr(empty, "_SHOWN", 10 ** 6)


@cache
def cases(size):
    return [comparison.generate(seed) for seed in comparison.seeds(size)]


def every_case():
    return [case for size in SIZES for case in cases(size)]


# E09-C1, E09-C2: the comparison

@pytest.mark.parametrize("size, start", CHUNKS)
def test_e09_c1_generated_tasks_give_what_a_separate_calculation_gives(size, start):
    part = cases(size)[start:start + CHUNK]
    compared = sum(comparison.compare_tables(case) for case in part)
    assert compared >= 0.9 * len(part)  # the others hold an `or` that every row meets, which is refused (K314)


def test_e09_c1_at_least_500_tasks_are_compared_without_code_of_kostur():
    assert sum(comparison.compare_tables(case) for case in every_case()) >= 500
    assert not re.search(r"^\s*(from|import) .*(kostur|tests)", (ROOT / "tests/model.py").read_text("utf-8"), re.M)


@pytest.mark.parametrize("size, start", CHUNKS)
def test_e09_c2_the_notices_name_exactly_the_rows_that_were_left_out(size, start):
    for case in cases(size)[start:start + CHUNK]:
        comparison.compare_notices(case)


def test_e09_c2_every_kind_of_notice_is_compared_often():
    codes = Counter(notice.code for case in every_case() for notice in case.notices)
    assert set(codes) == {"B08", "B09", "B10", "B11"} and min(codes.values()) >= 50, codes


def test_e09_t09_c1_the_same_seed_gives_the_same_task():
    for seed in ("small-7", "medium-7", "large-7"):
        assert comparison.generate(seed) == comparison.generate(seed)
    assert len({case.text for case in cases("small")}) > 0.9 * len(cases("small"))


def test_e09_t09_c1_three_sizes_with_empty_cells_ties_and_turkish_names():
    rows = {size: [len(case.cells) - 1 for case in cases(size)] for size in SIZES}
    assert max(rows["small"]) < min(rows["medium"]) and max(rows["medium"]) < min(rows["large"])
    cells = [cell for case in every_case() for row in case.cells[1:] for cell in row]
    assert cells.count("") > 0.1 * len(cells) and {"Işık", "IŞIK", "ışık", "İnci", "Şule Öz"} <= set(cells)
    assert sum(notice.code == "B10" for case in every_case() for notice in case.notices) >= 50


def test_e09_t09_c1_the_tasks_use_everything_that_e09_brought():
    forms = sum((case.forms for case in every_case()), Counter())
    wanted = ["Keep", "Remove", "and", "or", "and in parentheses", "or in parentheses", "is any of", "is none of", "is empty",
              "is not empty", "contains", *comparison.NUMBER_TESTS, *comparison.DATE_TESTS,
              *(f"in {word} {unit or 'n days'}" for word, unit in comparison.PERIODS),
              *(f"two columns: {word}" for word in ("is", "is not", *comparison.NUMBER_TESTS, *comparison.DATE_TESTS)),
              *(f"Fill {kind}" for kind in ("number", "date", "bool", "text")), "month of", "year of", "days", "date - date", "template",
              *(f"calculation {sign}" for sign in "+-*/"), "Choose a number", "Choose a text", "Keep first per",
              *(f"Keep {word}{per}" for word in ("highest", "lowest", "latest", "earliest") for per in ("", " per")),
              *(f"{verb}{by}" for verb in ("Total", "Average", "Count") for by in ("", " by")),
              *(f"Summarize {word}" for word in ("total", "average", "highest", "lowest", "latest", "earliest", "count"))]
    assert {form: forms[form] for form in wanted if forms[form] < 15} == {}


@pytest.mark.parametrize("size", SIZES)
def test_e09_t09_c1_a_wrong_result_prints_the_task_and_its_data(size, monkeypatch):
    monkeypatch.setattr(groups, "total_of", lambda numbers: sum(numbers, Decimal(1)))
    with pytest.raises(AssertionError) as wrong:
        for case in cases(size):
            comparison.compare_tables(case)
    text = str(wrong.value)
    assert f"seed {case.seed}" in text and case.text in text and "\n".join("|".join(cells) for cells in case.cells) in text
    assert "The program gives:" in text and "The separate calculation gives:" in text


def test_e09_t09_c1_a_wrong_notice_prints_the_task_and_its_data(monkeypatch):
    shown = empty.places
    monkeypatch.setattr(empty, "places", lambda rows: shown(rows[1:] or rows))
    with pytest.raises(AssertionError) as wrong:
        for case in cases("medium"):
            comparison.compare_notices(case)
    assert "The notices are wrong" in str(wrong.value) and case.text in str(wrong.value)


def test_e09_t09_c1_the_separate_calculation_knows_the_examples_of_the_spec():
    """It is no mirror of the program: a few results that were worked out by hand."""
    assert model.fold("IŞIK") == model.fold("ışık") == model.fold("Işık") == "işik"
    assert [model.shown(Decimal(x)) for x in ("12500.5", "700", "4.999", "-0.001", "-1250")] == ["12.500,50", "700", "5", "0", "-1.250"]
    row = {"Ödendi": None, "Tutar": Decimal(5)}
    unpaid, known = model.Test("Ödendi", "is", (False,)), model.Test("Ödendi", "is not empty", ())
    unknown = model.Test("Ödendi", "is empty", ())
    line = model.Row(row, (2,))
    assert model.deciding_columns(unpaid, line, None) == {"Ödendi"}
    assert model.deciding_columns(model.Parts("and", (unpaid, known)), line, None) == set()
    assert model.deciding_columns(model.Parts("or", (unpaid, unknown)), line, None) == set()


# E09-C3: a result without a name

@pytest.mark.parametrize("line, shown", [
    ("Total Tutar by Müşteri", "Total Tutar by Müşteri as Tutar"), ("Total Tutar", "Total Tutar as Tutar"),
    ("Count by Müşteri", "Count by Müşteri as count"), ("Count", "Count as count"),
])
def test_e09_c3_a_total_or_a_count_without_as_is_refused_with_the_new_line(line, shown):
    world = World({"a.mem": ["Müşteri|Tutar", "Işık|5"]})
    found = world.check(task(f"Open a.mem\n{line}")).report.sorted()
    assert [(d.line, d.code) for d in found] == [(6, "K203")] and found[0].message.endswith(f": {shown}")
    assert world.codes(task(f"Open a.mem\n{shown}")) == []


# E09-C4, E09-T09-C3: the documents and the samples show the whole language

def test_e09_c4_every_verb_and_pattern_is_in_the_documents_and_in_both_sets_of_samples():
    assert patterns.missing(patterns.texts()) == []


@pytest.mark.parametrize("path", ["docs/language/verbs.md", patterns.GUIDE])
def test_e09_c4_every_example_of_a_step_parses(path):
    examples = patterns.examples_in(path)
    assert len(examples) >= 15
    for steps in examples:
        _, found = parse_task(f"Test\nImport en-us\nUse a.xlsx\nDo\n  Open a.xlsx\n{steps}\n")
        assert [str(d) for d in found] == [], steps


def test_e09_c4_every_example_task_parses():
    for example in test_docs.FOUND:
        test_docs.test_e02_t03_c2_example_parses(*example.values)


@pytest.mark.parametrize("path", test_samples.TASKS, ids=lambda p: p.stem)
def test_e09_c4_every_sample_gives_its_kept_result(path, tmp_path, capsys, monkeypatch):
    monkeypatch.undo()  # the notices are kept as a person sees them
    monkeypatch.setattr(test_samples.env, "date", test_samples.Day)
    monkeypatch.setattr(test_samples, "UPDATE", False)
    test_samples.test_sample(path, tmp_path, capsys, monkeypatch)


def test_e09_t09_c3_the_list_of_forms_comes_from_the_grammar_of_the_spec():
    found = {form.text for form in patterns.forms()}
    assert {"Keep highest <column>", "Keep <positive-integer>", "Keep first per <columns>", "Fill <column> with <literal>", "last week",
            "next <positive-integer> days", "month of <column>", "total <column> as <column>", "<column> is not <bracketed-name>",
            "until"} <= found
    newer = SPEC.replace('= "Show" ;', '= "Show" | "Print" , column ;')
    assert {form.text for form in patterns.forms(newer)} - found == {"Print <column>"}


@pytest.mark.parametrize("name", ["verbs.md", "the AI guide", "samples/en", "samples/tr"])
def test_e09_t09_c3_a_missing_form_is_found_in_each_text(name):
    shown = patterns.texts()
    for form, words in (("last week", "last week"), ("earliest <column> as <column>", "earliest"), ("Fill <column> with <literal>", "Fill"),
                        ("Keep lowest <column>", "Keep +lowest")):
        without = {**shown, name: re.sub(words, "", shown[name])}
        assert f"{form}: not in {name}" in patterns.missing(without)


def test_e09_t09_c2_every_epic_criterion_has_a_test():
    """Each criterion of the epic that the plan names has a test that carries its ID."""
    plan = (ROOT / "docs/plan/E09-reading-and-calculation/epic.md").read_text("utf-8")
    criteria = set(re.findall(r"\bE09-C(\d+)\b", plan))
    assert criteria == {"1", "2", "3", "4"}
    for number in criteria:
        assert any(name.startswith(f"test_e09_c{number}_") for name in globals()), number
