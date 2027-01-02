# E13 large-samples: proof

Written by `devflow epic verify` on 2027-01-02. It is never edited by hand.

Fingerprint: 57e8457b645f9e6345b99ca9586717c275b652c8

## Criteria

| Criterion | What it shows | Tests | Result |
|---|---|---|---|
| E13-T01-C1 | A row that a `Send` leaves out only because it was sent before (B05) is still in the table of the next step; it is not sent again by the step that left it out. | tests/test_next_step_after_sent.py::test_e13_t01_c1_who_was_sent_before_is_in_the_table_of_the_next_step<br>tests/test_next_step_after_sent.py::test_e13_t01_c1_the_second_step_sends_what_the_first_one_sent_before | green |
| E13-T01-C2 | A row left out by `if empty` or because its address is not valid does not go on to the next step, as before. | tests/test_next_step_after_sent.py::test_e13_t01_c2_incomplete_rows_and_wrong_addresses_do_not_go_on[once per who]<br>tests/test_next_step_after_sent.py::test_e13_t01_c2_incomplete_rows_and_wrong_addresses_do_not_go_on[every time] | green |
| E13-T01-C3 | When a task with two `Send email` steps is interrupted at any point and run again, everyone gets both e-mails, and none a second time without a question; the separate calculation of E11 follows the new rule. | tests/test_next_step_after_sent.py::test_e13_t01_c3_an_interruption_at_any_point_costs_nobody_an_email[False-run]<br>tests/test_next_step_after_sent.py::test_e13_t01_c3_an_interruption_at_any_point_costs_nobody_an_email[False-approve]<br>tests/test_next_step_after_sent.py::test_e13_t01_c3_an_interruption_at_any_point_costs_nobody_an_email[True-run]<br>tests/test_next_step_after_sent.py::test_e13_t01_c3_an_interruption_at_any_point_costs_nobody_an_email[True-approve] | green |
| E13-T01-C4 | The spec, the language documents and the AI guide say that a `Save` after a `Send` also holds the rows that were sent before. | tests/test_next_step_after_sent.py::test_e13_t01_c4_the_documents_say_what_a_save_after_a_send_holds[docs/language/spec.md]<br>tests/test_next_step_after_sent.py::test_e13_t01_c4_the_documents_say_what_a_save_after_a_send_holds[docs/language/overview.md]<br>tests/test_next_step_after_sent.py::test_e13_t01_c4_the_documents_say_what_a_save_after_a_send_holds[docs/language/verbs.md]<br>tests/test_next_step_after_sent.py::test_e13_t01_c4_the_documents_say_what_a_save_after_a_send_holds[docs/language/libraries.md]<br>tests/test_next_step_after_sent.py::test_e13_t01_c4_the_documents_say_what_a_save_after_a_send_holds[docs/skills/writing-kostur-tasks/SKILL.md] | green |
| E13-T02-C1 | The monthly sales report of the branches uses `Open every`, `file name as`, a period, `Summarize` and a library for shares, in both sets, and gives its kept result. | tests/test_medium_samples.py::test_e13_t02_c1_the_report_of_the_branches_is_what_a_separate_calculation_says[en]<br>tests/test_medium_samples.py::test_e13_t02_c1_the_report_of_the_branches_is_what_a_separate_calculation_says[tr]<br>tests/test_medium_samples.py::test_e13_t02_c1_e13_t02_c2_the_results_are_kept[en]<br>tests/test_medium_samples.py::test_e13_t02_c1_e13_t02_c2_the_results_are_kept[tr] | green |
| E13-T02-C2 | The stock task proposes what to order from two files with `Match`, `Choose`, `Fill` and a library with a `yes/no` parameter, in both sets, and gives its kept result. | tests/test_medium_samples.py::test_e13_t02_c2_the_proposal_is_what_a_separate_calculation_says[en]<br>tests/test_medium_samples.py::test_e13_t02_c2_the_proposal_is_what_a_separate_calculation_says[tr]<br>tests/test_medium_samples.py::test_e13_t02_c1_e13_t02_c2_the_results_are_kept[en]<br>tests/test_medium_samples.py::test_e13_t02_c1_e13_t02_c2_the_results_are_kept[tr] | green |
| E13-T02-C3 | Both tasks have 30 to 40 lines. | tests/test_medium_samples.py::test_e13_t02_c3_both_tasks_have_30_to_40_lines[en]<br>tests/test_medium_samples.py::test_e13_t02_c3_both_tasks_have_30_to_40_lines[tr] | green |
| E13-T03-C1 | The task has 60 to 80 lines, reads at least three files, imports two or three libraries of its own folder, and is in both sets with its kept result. | tests/test_large_collection.py::test_e13_t03_c1_the_size_the_files_and_the_libraries[en]<br>tests/test_large_collection.py::test_e13_t03_c1_the_size_the_files_and_the_libraries[tr]<br>tests/test_large_collection.py::test_e13_t03_c1_e13_t03_c2_the_result_is_kept[en]<br>tests/test_large_collection.py::test_e13_t03_c1_e13_t03_c2_the_result_is_kept[tr] | green |
| E13-T03-C2 | It shows degrees of delay, a summary for each representative, and e-mail after approval; a library has a `date` parameter. | tests/test_large_collection.py::test_e13_t03_c1_e13_t03_c2_the_result_is_kept[en]<br>tests/test_large_collection.py::test_e13_t03_c1_e13_t03_c2_the_result_is_kept[tr]<br>tests/test_large_collection.py::test_e13_t03_c2_the_lists_and_the_letters_are_what_a_separate_calculation_says[en]<br>tests/test_large_collection.py::test_e13_t03_c2_the_lists_and_the_letters_are_what_a_separate_calculation_says[tr]<br>tests/test_large_collection.py::test_e13_t03_c2_without_a_yes_nothing_is_sent[en]<br>tests/test_large_collection.py::test_e13_t03_c2_without_a_yes_nothing_is_sent[tr] | green |
| E13-T03-C3 | The approval screen shows warnings that the data causes: an empty address and a customer that is not found. | tests/test_large_collection.py::test_e13_t03_c3_the_screen_warns_of_an_unknown_customer_and_an_empty_address[en-No match in clients.xlsx: C77-'E-mail' is empty, skipped (open-invoices.xlsx row ]<br>tests/test_large_collection.py::test_e13_t03_c3_the_screen_warns_of_an_unknown_customer_and_an_empty_address[tr-No match in cariler.xlsx: C77-'E-posta' is empty, skipped (a\\xe7\\u0131k-faturalar.xlsx row ] | green |
| E13-T04-C1 | The script writes the files of 6 branches, invoices, payments, customers, products and targets for both sets; the same seed gives the same contents as the files in git. | tests/test_company_data.py::test_e13_t04_c1_the_script_writes_the_same_contents_as_the_files_in_git[en]<br>tests/test_company_data.py::test_e13_t04_c1_the_script_writes_the_same_contents_as_the_files_in_git[tr]<br>tests/test_company_data.py::test_e13_t04_c1_the_script_uses_nothing_of_kostur_and_both_sets_have_the_same_numbers | green |
| E13-T04-C2 | The sales of the branches together have 5,000 to 10,000 rows. | tests/test_company_data.py::test_e13_t04_c2_the_sales_have_5000_to_10000_rows[en]<br>tests/test_company_data.py::test_e13_t04_c2_the_sales_have_5000_to_10000_rows[tr] | green |
| E13-T04-C3 | The data has empty cells, names written in different ways, equal amounts and payments that fall short; a test finds each of them. | tests/test_company_data.py::test_e13_t04_c3_there_are_empty_cells[en]<br>tests/test_company_data.py::test_e13_t04_c3_words_are_written_in_different_ways[en]<br>tests/test_company_data.py::test_e13_t04_c3_there_are_equal_amounts[en]<br>tests/test_company_data.py::test_e13_t04_c3_payments_fall_short_and_a_customer_is_unknown[en]<br>tests/test_company_data.py::test_e13_t04_c3_there_are_empty_cells[tr]<br>tests/test_company_data.py::test_e13_t04_c3_words_are_written_in_different_ways[tr]<br>tests/test_company_data.py::test_e13_t04_c3_there_are_equal_amounts[tr]<br>tests/test_company_data.py::test_e13_t04_c3_payments_fall_short_and_a_customer_is_unknown[tr] | green |
| E13-T04-C4 | Every address ends in `example.com`, and the English set has no Turkish word. | tests/test_company_data.py::test_e13_t04_c4_every_address_ends_in_example_com[en]<br>tests/test_company_data.py::test_e13_t04_c4_every_address_ends_in_example_com[tr]<br>tests/test_company_data.py::test_e13_t04_c4_the_english_set_has_no_turkish_word | green |
| E13-T05-C1 | The three tasks run in their order in both sets, each on the files written before it, and give their kept results. | tests/test_company_tasks.py::test_e13_t05_c1_the_tasks_run_in_their_order_and_give_their_kept_results[en]<br>tests/test_company_tasks.py::test_e13_t05_c1_the_tasks_run_in_their_order_and_give_their_kept_results[tr] | green |
| E13-T05-C2 | Each has 30 to 80 lines and imports a library; one library is used by at least two tasks, and one library calls another. | tests/test_company_tasks.py::test_e13_t05_c2_each_has_30_to_80_lines_and_imports_a_library[en]<br>tests/test_company_tasks.py::test_e13_t05_c2_each_has_30_to_80_lines_and_imports_a_library[tr]<br>tests/test_company_tasks.py::test_e13_t05_c2_a_library_is_shared_and_one_calls_another[en]<br>tests/test_company_tasks.py::test_e13_t05_c2_a_library_is_shared_and_one_calls_another[tr] | green |
| E13-T05-C3 | A task started before the one it depends on stops, and the message names the missing file. | tests/test_company_tasks.py::test_e13_t05_c3_a_task_started_too_early_names_the_missing_file[en-check]<br>tests/test_company_tasks.py::test_e13_t05_c3_a_task_started_too_early_names_the_missing_file[en-run]<br>tests/test_company_tasks.py::test_e13_t05_c3_a_task_started_too_early_names_the_missing_file[tr-check]<br>tests/test_company_tasks.py::test_e13_t05_c3_a_task_started_too_early_names_the_missing_file[tr-run] | green |
| E13-T06-C1 | The three tasks run after those of T05 in both sets and give their kept results. | tests/test_company_tasks.py::test_e13_t06_c1_the_last_three_run_after_the_first_and_give_their_kept_results[en]<br>tests/test_company_tasks.py::test_e13_t06_c1_the_last_three_run_after_the_first_and_give_their_kept_results[tr] | green |
| E13-T06-C2 | Each has 30 to 80 lines; the company has 4 to 5 libraries in all. | tests/test_company_tasks.py::test_e13_t06_c2_each_has_30_to_80_lines_and_the_company_has_4_to_5_libraries[en]<br>tests/test_company_tasks.py::test_e13_t06_c2_each_has_30_to_80_lines_and_the_company_has_4_to_5_libraries[tr] | green |
| E13-T06-C3 | The month report goes to each branch manager only after approval, and a second run on the same day sends nothing. | tests/test_company_tasks.py::test_e13_t06_c3_without_a_yes_no_manager_gets_the_report[en]<br>tests/test_company_tasks.py::test_e13_t06_c3_without_a_yes_no_manager_gets_the_report[tr]<br>tests/test_company_tasks.py::test_e13_t06_c3_each_manager_gets_their_own_branch_once[en]<br>tests/test_company_tasks.py::test_e13_t06_c3_each_manager_gets_their_own_branch_once[tr] | green |
| E13-T06-C4 | The `README` of the company gives the order of the tasks, and what each reads and writes, as the tasks themselves say. | tests/test_company_tasks.py::test_e13_t06_c4_the_readme_says_what_each_task_reads_and_writes[en]<br>tests/test_company_tasks.py::test_e13_t06_c4_the_readme_says_what_each_task_reads_and_writes[tr]<br>tests/test_company_tasks.py::test_e13_t06_c4_the_readme_says_who_uses_each_library[en]<br>tests/test_company_tasks.py::test_e13_t06_c4_the_readme_says_who_uses_each_library[tr] | green |
| E13-T07-C1 | A calculation that uses nothing of `kostur/` gives the same rows and totals for every file that the company writes, in both sets; a changed number in any of them is found. | tests/test_epic_e13.py::test_e13_t07_c1_e13_c2_every_row_and_total_equals_the_separate_calculation[en]<br>tests/test_epic_e13.py::test_e13_t07_c1_e13_c2_every_manager_reads_the_calculated_numbers[en]<br>tests/test_epic_e13.py::test_e13_t07_c1_a_changed_number_is_found_in_every_number_column[en]<br>tests/test_epic_e13.py::test_e13_t07_c1_a_missing_row_is_found[en]<br>tests/test_epic_e13.py::test_e13_t07_c1_e13_c2_every_row_and_total_equals_the_separate_calculation[tr]<br>tests/test_epic_e13.py::test_e13_t07_c1_e13_c2_every_manager_reads_the_calculated_numbers[tr]<br>tests/test_epic_e13.py::test_e13_t07_c1_a_changed_number_is_found_in_every_number_column[tr]<br>tests/test_epic_e13.py::test_e13_t07_c1_a_missing_row_is_found[tr]<br>tests/test_epic_e13.py::test_e13_t07_c1_the_calculation_uses_nothing_of_kostur | green |
| E13-T07-C2 | The time of the six tasks is measured in a test, and its limit is 60 seconds. | tests/test_epic_e13.py::test_e13_t07_c2_e13_c4_the_six_tasks_take_less_than_60_seconds[en]<br>tests/test_epic_e13.py::test_e13_t07_c2_e13_c4_the_six_tasks_take_less_than_60_seconds[tr] | green |
| E13-T07-C3 | The language documents and the AI guide point to the large samples, and a task of the company is an example in `examples.md`, equal to its file. | tests/test_epic_e13.py::test_e13_t07_c3_the_documents_point_to_the_large_samples[language/overview.md]<br>tests/test_epic_e13.py::test_e13_t07_c3_the_documents_point_to_the_large_samples[language/libraries.md]<br>tests/test_epic_e13.py::test_e13_t07_c3_the_documents_point_to_the_large_samples[language/examples.md]<br>tests/test_epic_e13.py::test_e13_t07_c3_the_documents_point_to_the_large_samples[skills/writing-kostur-tasks/SKILL.md]<br>tests/test_epic_e13.py::test_e13_t07_c3_the_documents_point_to_the_large_samples[release-notes/0.2.0.md]<br>tests/test_epic_e13.py::test_e13_t07_c3_a_task_of_the_company_is_an_example | green |
| E13-T07-C4 | What the samples showed to be missing in the language is in `docs/SESSIONS.md` for the developer, each with the line that had to be written instead. | tests/test_epic_e13.py::test_e13_t07_c4_the_findings_are_written_down_with_what_stands_there_instead | green |
| E13-C1 [epic] | Every new task of `samples/en/` and `samples/tr/` passes `check`, `explain`, `try` and `run` and gives its kept result; the six tasks of the company run one after the other, each on the files that the earlier ones wrote. | tests/test_epic_e13.py::test_e13_c1_every_new_task_gives_its_kept_result[branch-report]<br>tests/test_epic_e13.py::test_e13_c1_every_new_task_gives_its_kept_result[order-proposal]<br>tests/test_epic_e13.py::test_e13_c1_every_new_task_gives_its_kept_result[weekly-follow-up]<br>tests/test_epic_e13.py::test_e13_c1_every_new_task_gives_its_kept_result[1-sales]<br>tests/test_epic_e13.py::test_e13_c1_every_new_task_gives_its_kept_result[2-payments]<br>tests/test_epic_e13.py::test_e13_c1_every_new_task_gives_its_kept_result[3-overdue]<br>tests/test_epic_e13.py::test_e13_c1_every_new_task_gives_its_kept_result[4-products]<br>tests/test_epic_e13.py::test_e13_c1_every_new_task_gives_its_kept_result[5-targets]<br>tests/test_epic_e13.py::test_e13_c1_every_new_task_gives_its_kept_result[6-month-report]<br>tests/test_epic_e13.py::test_e13_c1_every_new_task_gives_its_kept_result[\\u015fube-raporu]<br>tests/test_epic_e13.py::test_e13_c1_every_new_task_gives_its_kept_result[sipari\\u015f-\\xf6nerisi]<br>tests/test_epic_e13.py::test_e13_c1_every_new_task_gives_its_kept_result[haftalik-takip]<br>tests/test_epic_e13.py::test_e13_c1_every_new_task_gives_its_kept_result[1-sat\\u0131\\u015flar]<br>tests/test_epic_e13.py::test_e13_c1_every_new_task_gives_its_kept_result[2-\\xf6demeler]<br>tests/test_epic_e13.py::test_e13_c1_every_new_task_gives_its_kept_result[3-gecikenler]<br>tests/test_epic_e13.py::test_e13_c1_every_new_task_gives_its_kept_result[4-\\xfcr\\xfcnler]<br>tests/test_epic_e13.py::test_e13_c1_every_new_task_gives_its_kept_result[5-hedefler]<br>tests/test_epic_e13.py::test_e13_c1_every_new_task_gives_its_kept_result[6-ay-raporu]<br>tests/test_epic_e13.py::test_e13_c1_the_company_runs_one_task_after_the_other[en]<br>tests/test_epic_e13.py::test_e13_c1_the_company_runs_one_task_after_the_other[tr] | green |
| E13-C2 [epic] | Every total and every row that the company writes equals a separate calculation that does not use the code of `kostur/`, in both sets. | tests/test_epic_e13.py::test_e13_t07_c1_e13_c2_every_row_and_total_equals_the_separate_calculation[en]<br>tests/test_epic_e13.py::test_e13_t07_c1_e13_c2_every_manager_reads_the_calculated_numbers[en]<br>tests/test_epic_e13.py::test_e13_t07_c1_e13_c2_every_row_and_total_equals_the_separate_calculation[tr]<br>tests/test_epic_e13.py::test_e13_t07_c1_e13_c2_every_manager_reads_the_calculated_numbers[tr] | green |
| E13-C3 [epic] | No task is longer than 80 lines, every new task imports a library of its own folder, and together the new libraries have parameters of the types `date` and `yes/no`. | tests/test_epic_e13.py::test_e13_c3_no_task_is_too_long_and_each_imports_a_library_of_its_folder<br>tests/test_epic_e13.py::test_e13_c3_the_libraries_have_date_and_yes_no_parameters[en]<br>tests/test_epic_e13.py::test_e13_c3_the_libraries_have_date_and_yes_no_parameters[tr] | green |
| E13-C4 [epic] | The six tasks of the company together take less than 60 seconds on the CI, with at least 5,000 rows of sales. | tests/test_epic_e13.py::test_e13_t07_c2_e13_c4_the_six_tasks_take_less_than_60_seconds[en]<br>tests/test_epic_e13.py::test_e13_t07_c2_e13_c4_the_six_tasks_take_less_than_60_seconds[tr] | green |
| E13-C5 [manual] | The developer reads the large weekly collection and says that it can be given to persons who do not program for the reading test. | answer of the developer on 2027-01-02 | yes |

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

1. `git switch epic/E13-large-samples`; the code has the fingerprint 57e8457b645f9e6345b99ca9586717c275b652c8.
2. Set it up: `sh checks/setup.sh`
3. Build it: `.venv/bin/python -m build`
4. Run the whole suite: `.venv/bin/python checks/run_tests.py tests/installed_package.py`

What was tried, for each criterion that shows the epic as a whole:

- E13-C1 [epic]: Every new task of `samples/en/` and `samples/tr/` passes `check`, `explain`, `try` and `run` and gives its kept result; the six tasks of the company run one after the other, each on the files that the earlier ones wrote.: green
  - `tests/test_epic_e13.py::test_e13_c1_every_new_task_gives_its_kept_result[branch-report]`
  - `tests/test_epic_e13.py::test_e13_c1_every_new_task_gives_its_kept_result[order-proposal]`
  - `tests/test_epic_e13.py::test_e13_c1_every_new_task_gives_its_kept_result[weekly-follow-up]`
  - `tests/test_epic_e13.py::test_e13_c1_every_new_task_gives_its_kept_result[1-sales]`
  - `tests/test_epic_e13.py::test_e13_c1_every_new_task_gives_its_kept_result[2-payments]`
  - `tests/test_epic_e13.py::test_e13_c1_every_new_task_gives_its_kept_result[3-overdue]`
  - `tests/test_epic_e13.py::test_e13_c1_every_new_task_gives_its_kept_result[4-products]`
  - `tests/test_epic_e13.py::test_e13_c1_every_new_task_gives_its_kept_result[5-targets]`
  - `tests/test_epic_e13.py::test_e13_c1_every_new_task_gives_its_kept_result[6-month-report]`
  - `tests/test_epic_e13.py::test_e13_c1_every_new_task_gives_its_kept_result[\u015fube-raporu]`
  - `tests/test_epic_e13.py::test_e13_c1_every_new_task_gives_its_kept_result[sipari\u015f-\xf6nerisi]`
  - `tests/test_epic_e13.py::test_e13_c1_every_new_task_gives_its_kept_result[haftalik-takip]`
  - `tests/test_epic_e13.py::test_e13_c1_every_new_task_gives_its_kept_result[1-sat\u0131\u015flar]`
  - `tests/test_epic_e13.py::test_e13_c1_every_new_task_gives_its_kept_result[2-\xf6demeler]`
  - `tests/test_epic_e13.py::test_e13_c1_every_new_task_gives_its_kept_result[3-gecikenler]`
  - `tests/test_epic_e13.py::test_e13_c1_every_new_task_gives_its_kept_result[4-\xfcr\xfcnler]`
  - `tests/test_epic_e13.py::test_e13_c1_every_new_task_gives_its_kept_result[5-hedefler]`
  - `tests/test_epic_e13.py::test_e13_c1_every_new_task_gives_its_kept_result[6-ay-raporu]`
  - `tests/test_epic_e13.py::test_e13_c1_the_company_runs_one_task_after_the_other[en]`
  - `tests/test_epic_e13.py::test_e13_c1_the_company_runs_one_task_after_the_other[tr]`
- E13-C2 [epic]: Every total and every row that the company writes equals a separate calculation that does not use the code of `kostur/`, in both sets.: green
  - `tests/test_epic_e13.py::test_e13_t07_c1_e13_c2_every_row_and_total_equals_the_separate_calculation[en]`
  - `tests/test_epic_e13.py::test_e13_t07_c1_e13_c2_every_manager_reads_the_calculated_numbers[en]`
  - `tests/test_epic_e13.py::test_e13_t07_c1_e13_c2_every_row_and_total_equals_the_separate_calculation[tr]`
  - `tests/test_epic_e13.py::test_e13_t07_c1_e13_c2_every_manager_reads_the_calculated_numbers[tr]`
- E13-C3 [epic]: No task is longer than 80 lines, every new task imports a library of its own folder, and together the new libraries have parameters of the types `date` and `yes/no`.: green
  - `tests/test_epic_e13.py::test_e13_c3_no_task_is_too_long_and_each_imports_a_library_of_its_folder`
  - `tests/test_epic_e13.py::test_e13_c3_the_libraries_have_date_and_yes_no_parameters[en]`
  - `tests/test_epic_e13.py::test_e13_c3_the_libraries_have_date_and_yes_no_parameters[tr]`
- E13-C4 [epic]: The six tasks of the company together take less than 60 seconds on the CI, with at least 5,000 rows of sales.: green
  - `tests/test_epic_e13.py::test_e13_t07_c2_e13_c4_the_six_tasks_take_less_than_60_seconds[en]`
  - `tests/test_epic_e13.py::test_e13_t07_c2_e13_c4_the_six_tasks_take_less_than_60_seconds[tr]`
- E13-C5 [manual]: The developer reads the large weekly collection and says that it can be given to persons who do not program for the reading test.: open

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
- coverage of the changed code: the command passed with a threshold of 80% and 115 changed files

The review of the epic is not complete: the epic has no review, and this project demands one. `devflow epic review` shows what to read.

## Acceptance

Accepted by the developer on 2027-01-02.

Accepted code: 57e8457b645f9e6345b99ca9586717c275b652c8
