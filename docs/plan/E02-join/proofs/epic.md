# E02 join: proof

Written by `devflow epic verify` on 2027-01-01. It is never edited by hand.

Fingerprint: 5f872e8d5c46e5b2cae74d67b0a811d01b0c5661

## Criteria

| Criterion | What it shows | Tests | Result |
|---|---|---|---|
| E02-T01-C1 | The test passes when the Excel file of `hazirla` and `onayla` is written at another time than the one of `calistir`. | tests/test_cli.py::test_e02_t01_c1_prepare_then_approve_equals_a_normal_run | green |
| E02-T01-C2 | The comparison finds a single cell that differs between the two files. | tests/test_cli.py::test_e02_t01_c2_one_different_cell_is_found | green |
| E02-T02-C1 | A test fails when a project document has Turkish prose; code, names in backticks and a written list of exceptions are left out. | tests/test_docs.py::test_e02_t02_c1_document_is_english[AGENTS.md]<br>tests/test_docs.py::test_e02_t02_c1_document_is_english[CLAUDE.md]<br>tests/test_docs.py::test_e02_t02_c1_document_is_english[README.md]<br>tests/test_docs.py::test_e02_t02_c1_document_is_english[docs/MEMORY.md]<br>tests/test_docs.py::test_e02_t02_c1_document_is_english[docs/README.md]<br>tests/test_docs.py::test_e02_t02_c1_document_is_english[docs/SESSIONS.md]<br>tests/test_docs.py::test_e02_t02_c1_document_is_english[docs/architecture/adr/0001-join-verb.md]<br>tests/test_docs.py::test_e02_t02_c1_document_is_english[docs/architecture/adr/0002-document-as-column.md]<br>tests/test_docs.py::test_e02_t02_c1_document_is_english[docs/architecture/adr/0003-optional-attachment.md]<br>tests/test_docs.py::test_e02_t02_c1_document_is_english[docs/architecture/adr/0004-python-docx.md]<br>tests/test_docs.py::test_e02_t02_c1_document_is_english[docs/coding-standards.md]<br>tests/test_docs.py::test_e02_t02_c1_document_is_english[docs/dil/fiiller.md]<br>tests/test_docs.py::test_e02_t02_c1_document_is_english[docs/dil/hatalar.md]<br>tests/test_docs.py::test_e02_t02_c1_document_is_english[docs/dil/kutuphaneler.md]<br>tests/test_docs.py::test_e02_t02_c1_document_is_english[docs/dil/ornekler.md]<br>tests/test_docs.py::test_e02_t02_c1_document_is_english[docs/dil/spec.md]<br>tests/test_docs.py::test_e02_t02_c1_document_is_english[docs/dil/tanim.md]<br>tests/test_docs.py::test_e02_t02_c1_document_is_english[docs/plan/E02-join/epic.md]<br>tests/test_docs.py::test_e02_t02_c1_document_is_english[docs/plan/E02-join/tasks.md]<br>tests/test_docs.py::test_e02_t02_c1_document_is_english[docs/plan/debts.md]<br>tests/test_docs.py::test_e02_t02_c1_document_is_english[docs/plan/plan.md]<br>tests/test_docs.py::test_e02_t02_c1_document_is_english[docs/product.md]<br>tests/test_docs.py::test_e02_t02_c1_document_is_english[docs/skills/writing-kostur-tasks/SKILL.md]<br>tests/test_docs.py::test_e02_t02_c1_document_is_english[docs/superpowers/plans/2026-12-31-phase-1-parser.md]<br>tests/test_docs.py::test_e02_t02_c1_document_is_english[docs/superpowers/plans/2026-12-31-phase-2-6-interpreter.md]<br>tests/test_docs.py::test_e02_t02_c1_document_is_english[docs/superpowers/plans/2026-12-31-phase-7-approval-and-scheduler.md]<br>tests/test_docs.py::test_e02_t02_c1_document_is_english[docs/superpowers/specs/2026-12-31-kostur-temel-dil-design.md]<br>tests/test_docs.py::test_e02_t02_c1_document_is_english[libs/README.md]<br>tests/test_docs.py::test_e02_t02_c1_document_is_english[samples/README.md]<br>tests/test_docs.py::test_e02_t02_c1_turkish_prose_is_found[letters]<br>tests/test_docs.py::test_e02_t02_c1_turkish_prose_is_found[words]<br>tests/test_docs.py::test_e02_t02_c1_turkish_prose_is_found[after-code]<br>tests/test_docs.py::test_e02_t02_c1_turkish_prose_is_found[names]<br>tests/test_docs.py::test_e02_t02_c1_turkish_prose_is_found[lone-backtick]<br>tests/test_docs.py::test_e02_t02_c1_every_exception_is_in_use | green |
| E02-T02-C2 [manual] | No decision, reason or open question was lost in the translation. |  | yes |
| E02-T03-C1 | The test of T02 covers the language documents, the AI guide and the README files of `samples/` and `libs/` too. | tests/test_docs.py::test_e02_t03_c1_language_document_is_covered[docs/dil/fiiller.md]<br>tests/test_docs.py::test_e02_t03_c1_language_document_is_covered[docs/dil/hatalar.md]<br>tests/test_docs.py::test_e02_t03_c1_language_document_is_covered[docs/dil/kutuphaneler.md]<br>tests/test_docs.py::test_e02_t03_c1_language_document_is_covered[docs/dil/ornekler.md]<br>tests/test_docs.py::test_e02_t03_c1_language_document_is_covered[docs/dil/spec.md]<br>tests/test_docs.py::test_e02_t03_c1_language_document_is_covered[docs/dil/tanim.md]<br>tests/test_docs.py::test_e02_t03_c1_language_document_is_covered[docs/skills/writing-kostur-tasks/SKILL.md]<br>tests/test_docs.py::test_e02_t03_c1_language_document_is_covered[libs/README.md]<br>tests/test_docs.py::test_e02_t03_c1_language_document_is_covered[samples/README.md] | green |
| E02-T03-C2 | Every example in the documents still parses and still equals the sample it shows. | tests/test_docs.py::test_e02_t03_c2_example_parses[kutuphaneler.md-0]<br>tests/test_docs.py::test_e02_t03_c2_example_parses[kutuphaneler.md-1]<br>tests/test_docs.py::test_e02_t03_c2_example_parses[kutuphaneler.md-2]<br>tests/test_docs.py::test_e02_t03_c2_example_parses[ornekler.md-0]<br>tests/test_docs.py::test_e02_t03_c2_example_parses[ornekler.md-1]<br>tests/test_docs.py::test_e02_t03_c2_example_parses[ornekler.md-2]<br>tests/test_docs.py::test_e02_t03_c2_example_parses[ornekler.md-3]<br>tests/test_docs.py::test_e02_t03_c2_example_parses[ornekler.md-4]<br>tests/test_docs.py::test_e02_t03_c2_example_parses[ornekler.md-5]<br>tests/test_docs.py::test_e02_t03_c2_example_parses[ornekler.md-6]<br>tests/test_docs.py::test_e02_t03_c2_example_parses[spec.md-0]<br>tests/test_docs.py::test_e02_t03_c2_example_parses[spec.md-1]<br>tests/test_docs.py::test_e02_t03_c2_example_parses[spec.md-2]<br>tests/test_docs.py::test_e02_t03_c2_example_parses[spec.md-3]<br>tests/test_docs.py::test_e02_t03_c2_example_parses[spec.md-4]<br>tests/test_docs.py::test_e02_t03_c2_example_parses[spec.md-5]<br>tests/test_docs.py::test_e02_t03_c2_example_parses[spec.md-6]<br>tests/test_docs.py::test_e02_t03_c2_example_parses[spec.md-7]<br>tests/test_docs.py::test_e02_t03_c2_example_parses[tanim.md-0]<br>tests/test_docs.py::test_e02_t03_c2_example_parses[SKILL.md-0]<br>tests/test_docs.py::test_e02_t03_c2_example_parses[SKILL.md-1]<br>tests/test_samples.py::test_e02_t03_c2_examples_document_matches_the_samples | green |
| E02-T03-C3 | `docs/dil/spec_tr.md` is gone, and no file of the project links to it. | tests/test_docs.py::test_e02_t03_c3_the_turkish_spec_is_gone<br>tests/test_docs.py::test_e02_t03_c3_every_link_leads_to_a_file[AGENTS.md]<br>tests/test_docs.py::test_e02_t03_c3_every_link_leads_to_a_file[CLAUDE.md]<br>tests/test_docs.py::test_e02_t03_c3_every_link_leads_to_a_file[README.md]<br>tests/test_docs.py::test_e02_t03_c3_every_link_leads_to_a_file[docs/MEMORY.md]<br>tests/test_docs.py::test_e02_t03_c3_every_link_leads_to_a_file[docs/README.md]<br>tests/test_docs.py::test_e02_t03_c3_every_link_leads_to_a_file[docs/SESSIONS.md]<br>tests/test_docs.py::test_e02_t03_c3_every_link_leads_to_a_file[docs/architecture/adr/0001-join-verb.md]<br>tests/test_docs.py::test_e02_t03_c3_every_link_leads_to_a_file[docs/architecture/adr/0002-document-as-column.md]<br>tests/test_docs.py::test_e02_t03_c3_every_link_leads_to_a_file[docs/architecture/adr/0003-optional-attachment.md]<br>tests/test_docs.py::test_e02_t03_c3_every_link_leads_to_a_file[docs/architecture/adr/0004-python-docx.md]<br>tests/test_docs.py::test_e02_t03_c3_every_link_leads_to_a_file[docs/coding-standards.md]<br>tests/test_docs.py::test_e02_t03_c3_every_link_leads_to_a_file[docs/dil/fiiller.md]<br>tests/test_docs.py::test_e02_t03_c3_every_link_leads_to_a_file[docs/dil/hatalar.md]<br>tests/test_docs.py::test_e02_t03_c3_every_link_leads_to_a_file[docs/dil/kutuphaneler.md]<br>tests/test_docs.py::test_e02_t03_c3_every_link_leads_to_a_file[docs/dil/ornekler.md]<br>tests/test_docs.py::test_e02_t03_c3_every_link_leads_to_a_file[docs/dil/spec.md]<br>tests/test_docs.py::test_e02_t03_c3_every_link_leads_to_a_file[docs/dil/tanim.md]<br>tests/test_docs.py::test_e02_t03_c3_every_link_leads_to_a_file[docs/plan/E01-skeleton/epic.md]<br>tests/test_docs.py::test_e02_t03_c3_every_link_leads_to_a_file[docs/plan/E01-skeleton/tasks.md]<br>tests/test_docs.py::test_e02_t03_c3_every_link_leads_to_a_file[docs/plan/E02-join/epic.md]<br>tests/test_docs.py::test_e02_t03_c3_every_link_leads_to_a_file[docs/plan/E02-join/tasks.md]<br>tests/test_docs.py::test_e02_t03_c3_every_link_leads_to_a_file[docs/plan/debts.md]<br>tests/test_docs.py::test_e02_t03_c3_every_link_leads_to_a_file[docs/plan/plan.md]<br>tests/test_docs.py::test_e02_t03_c3_every_link_leads_to_a_file[docs/product.md]<br>tests/test_docs.py::test_e02_t03_c3_every_link_leads_to_a_file[docs/skills/writing-kostur-tasks/SKILL.md]<br>tests/test_docs.py::test_e02_t03_c3_every_link_leads_to_a_file[docs/superpowers/brainstorm/T\\xfcrk\\xe7e deklaratif tarif dili.md]<br>tests/test_docs.py::test_e02_t03_c3_every_link_leads_to_a_file[docs/superpowers/plans/2026-12-31-phase-1-parser.md]<br>tests/test_docs.py::test_e02_t03_c3_every_link_leads_to_a_file[docs/superpowers/plans/2026-12-31-phase-2-6-interpreter.md]<br>tests/test_docs.py::test_e02_t03_c3_every_link_leads_to_a_file[docs/superpowers/plans/2026-12-31-phase-7-approval-and-scheduler.md]<br>tests/test_docs.py::test_e02_t03_c3_every_link_leads_to_a_file[docs/superpowers/specs/2026-12-31-kostur-temel-dil-design.md]<br>tests/test_docs.py::test_e02_t03_c3_every_link_leads_to_a_file[libs/README.md]<br>tests/test_docs.py::test_e02_t03_c3_every_link_leads_to_a_file[samples/README.md] | green |
| E02-T04-C1 | One row per group remains, with only the `by` columns and the joined column; the values are in row order, each on a new line. | tests/test_join.py::test_e02_t04_c1_one_row_per_group_with_the_values_in_row_order<br>tests/test_join.py::test_e02_t04_c1_the_groups_stay_in_written_order<br>tests/test_join.py::test_e02_t04_c1_there_is_no_limit_to_the_number_of_values<br>tests/test_join.py::test_e02_t04_c1_the_line_parses_to_a_node | green |
| E02-T04-C2 | An Empty cell is skipped; if all values of a group are Empty, the result is Empty. | tests/test_join.py::test_e02_t04_c2_an_empty_cell_is_skipped<br>tests/test_join.py::test_e02_t04_c2_a_group_of_empty_cells_is_empty | green |
| E02-T04-C3 | Numbers, dates and yes/no are written in the `Format` in effect, as in the text of an e-mail. | tests/test_join.py::test_e02_t04_c3_values_are_written_in_the_format_in_effect<br>tests/test_join.py::test_e02_t04_c3_a_regional_format_changes_the_text | green |
| E02-T04-C4 | A missing column is K301, a column listed twice or both joined and grouped is K308, a line that does not fit the pattern is K203. | tests/test_join.py::test_e02_t04_c4_errors[Join yok by g-K301]<br>tests/test_join.py::test_e02_t04_c4_errors[Join k by yok-K301]<br>tests/test_join.py::test_e02_t04_c4_errors[Join k by g, g-K308]<br>tests/test_join.py::test_e02_t04_c4_errors[Join k by k-K308]<br>tests/test_join.py::test_e02_t04_c4_errors[Join k-K203]<br>tests/test_join.py::test_e02_t04_c4_errors[Join by g-K203]<br>tests/test_join.py::test_e02_t04_c4_errors[Join k g-K203]<br>tests/test_join.py::test_e02_t04_c4_a_column_dropped_by_join_is_gone | green |
| E02-T04-C5 | The new sample `samples/eposta/kalem-listesi.task` writes one draft per customer with the list of their items. | tests/test_join.py::test_e02_t04_c5_the_sample_writes_one_draft_per_customer | green |
| E02-T05-C1 | If a text of more than 32,767 characters would go into an Excel cell, the task stops and the file is not written; the message names the column and the row. | tests/test_excel_long_text.py::test_e02_t05_c1_a_text_at_the_limit_is_written_whole<br>tests/test_excel_long_text.py::test_e02_t05_c1_a_longer_text_stops_the_task_and_names_column_and_row<br>tests/test_excel_long_text.py::test_e02_t05_c1_no_file_is_written_when_one_text_is_too_long | green |
| E02-T05-C2 | A cell with line breaks is shown line by line in Excel, and reading it again gives the same text. | tests/test_excel_long_text.py::test_e02_t05_c2_a_cell_with_line_breaks_wraps_and_reads_back_unchanged | green |
| E02-T06-C1 | A test named for each of E02-C1, E02-C2 and E02-C3 exists and passes; the test of E02-C2 compares the kept results of the samples of 0.1.0 with their digests. | tests/test_epic_e02.py::test_e02_t06_c1_every_epic_criterion_has_a_test | green |
| E02-C1 [epic] | `Join` puts the 500 items of one customer into one text, and the draft e-mail of that customer shows every item on its own line, in the order of the file. | tests/test_epic_e02.py::test_e02_c1_join_of_500_items_reaches_the_draft_in_file_order | green |
| E02-C2 [epic] | The result of the sample tasks that came with 0.1.0 does not change. | tests/test_epic_e02.py::test_e02_c2_the_results_of_the_samples_of_0_1_0_do_not_change | green |
| E02-C3 [epic] | A joined text is written to Excel in full, or the task stops; no text is ever cut silently. | tests/test_epic_e02.py::test_e02_c3_a_joined_text_is_written_to_excel_whole_or_the_task_stops | green |

## Checks

| Check | Result |
|---|---|
| setup | passed |
| format | passed |
| lint | passed |
| unused_imports | passed |
| compile | passed |
| build | passed |
| tests | passed |
| architecture | passed |
| functional | passed |
| screen | not applicable: a command-line tool has no screens |
| end_to_end | passed |
| coverage | passed |
| dependency_scan | passed |

## Result

verified

## Demo

How to start it, on a clean copy of the epic:

1. `git switch epic/E02-join`; the code has the fingerprint 5f872e8d5c46e5b2cae74d67b0a811d01b0c5661.
2. Set it up: `sh checks/setup.sh`
3. Build it: `.venv/bin/python -m build`
4. Run the whole suite: `.venv/bin/python checks/run_tests.py tests/installed_package.py`

What was tried, for each criterion that shows the epic as a whole:

- E02-C1 [epic]: `Join` puts the 500 items of one customer into one text, and the draft e-mail of that customer shows every item on its own line, in the order of the file.: green
  - `tests/test_epic_e02.py::test_e02_c1_join_of_500_items_reaches_the_draft_in_file_order`
- E02-C2 [epic]: The result of the sample tasks that came with 0.1.0 does not change.: green
  - `tests/test_epic_e02.py::test_e02_c2_the_results_of_the_samples_of_0_1_0_do_not_change`
- E02-C3 [epic]: A joined text is written to Excel in full, or the task stops; no text is ever cut silently.: green
  - `tests/test_epic_e02.py::test_e02_c3_a_joined_text_is_written_to_excel_whole_or_the_task_stops`

What came out:

- setup: passed
- format: passed
- lint: passed
- unused_imports: passed
- compile: passed
- build: passed
- tests: passed
- architecture: passed
- functional: passed
- screen: not applicable: a command-line tool has no screens
- end_to_end: passed
- coverage: passed
- dependency_scan: passed
- coverage of the changed code: the command passed with a threshold of 80% and 15 changed files

The review of the epic is complete for this code.

## Acceptance

Accepted by the developer on 2027-01-01.

Accepted code: 5f872e8d5c46e5b2cae74d67b0a811d01b0c5661
