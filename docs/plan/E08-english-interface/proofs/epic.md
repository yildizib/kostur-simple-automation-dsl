# E08 english-interface: proof

Written by `devflow epic verify` on 2027-01-01. It is never edited by hand.

Fingerprint: 10e860aa1106d719340b1c9bc9772898949c61e9

## Criteria

| Criterion | What it shows | Tests | Result |
|---|---|---|---|
| E08-T01-C1 | The message of each K1xx, K2xx and K3xx error that the parser, the checks and the library reader raise is English, with the same code and the same place in the text. | tests/test_english_messages.py::test_e08_t01_c1_a_bad_task_is_refused_in_english_with_the_same_code[Open a.mem\\nKeep sehr is Van-K301]<br>tests/test_english_messages.py::test_e08_t01_c1_a_bad_task_is_refused_in_english_with_the_same_code[Open a.mem\\nTotal ad by sehir-K303]<br>tests/test_english_messages.py::test_e08_t01_c1_a_bad_task_is_refused_in_english_with_the_same_code[Open a.mem\\nFrobnicate x-K201]<br>tests/test_english_messages.py::test_e08_t01_c1_a_bad_task_is_refused_in_english_with_the_same_code[Open a.mem\\nSave as a.mem-K]<br>tests/test_english_messages.py::test_e08_t01_c1_the_lines_of_a_file_that_is_not_utf8_are_refused_in_english | green |
| E08-T01-C2 | A test fails when a string of the modules `lines`, `parser`, `check`, `bind`, `expr`, `calls`, `steps`, `values`, `schema`, `table`, `library`, `library_parser` and `kostur/verbs/` has a Turkish letter. | tests/test_english_messages.py::test_e08_t01_c2_the_check_modules_are_among_the_scanned_files | green |
| E08-T02-C1 | The messages of K4xx and K5xx errors, of the questions before sending, of the approval, of the list of waiting work and of the trace are English. | tests/test_english_messages.py::test_e08_t02_c1_the_question_before_sending_is_english_and_y_approves<br>tests/test_english_messages.py::test_e08_t02_c1_only_y_or_yes_approves[e]<br>tests/test_english_messages.py::test_e08_t02_c1_only_y_or_yes_approves[evet]<br>tests/test_english_messages.py::test_e08_t02_c1_only_y_or_yes_approves[h]<br>tests/test_english_messages.py::test_e08_t02_c1_only_y_or_yes_approves[]<br>tests/test_english_messages.py::test_e08_t02_c1_only_y_or_yes_approves[None]<br>tests/test_english_messages.py::test_e08_t02_c1_a_missing_file_is_refused_in_english | green |
| E08-T02-C2 | `explain` describes every verb in English sentences; the words of `Format` (`evet`, `hayır`) are data and stay. | tests/test_english_messages.py::test_e08_t02_c2_explain_describes_every_step_in_english | green |
| E08-T02-C3 | The test of T01 covers every module of `kostur/` except `cli.py`. | tests/test_english_messages.py::test_e08_t02_c3_no_turkish_letter_is_left_in_the_messages_of_the_core | green |
| E08-T03-C1 | `kostur` knows `check`, `explain`, `try`, `debug`, `run`, `prepare`, `approve`, `columns` and `pending`, with the options `--notify` and `--watch`. | tests/test_english_messages.py::test_e08_t03_c1_kostur_knows_the_english_commands_and_options | green |
| E08-T03-C2 | An old command such as `dene` ends like any unknown command, with no hint of the new name. | tests/test_english_messages.py::test_e08_t03_c2_an_old_command_ends_like_any_unknown_command[kontrol]<br>tests/test_english_messages.py::test_e08_t03_c2_an_old_command_ends_like_any_unknown_command[acikla]<br>tests/test_english_messages.py::test_e08_t03_c2_an_old_command_ends_like_any_unknown_command[dene]<br>tests/test_english_messages.py::test_e08_t03_c2_an_old_command_ends_like_any_unknown_command[calistir]<br>tests/test_english_messages.py::test_e08_t03_c2_an_old_command_ends_like_any_unknown_command[hazirla]<br>tests/test_english_messages.py::test_e08_t03_c2_an_old_command_ends_like_any_unknown_command[onayla]<br>tests/test_english_messages.py::test_e08_t03_c2_an_old_command_ends_like_any_unknown_command[sutunlar]<br>tests/test_english_messages.py::test_e08_t03_c2_an_old_command_ends_like_any_unknown_command[bekleyenler]<br>tests/test_english_messages.py::test_e08_t03_c2_an_old_command_ends_like_any_unknown_command[zamanla] | green |
| E08-T03-C3 | Help, prompts and every line of output of `kostur/cli.py` are English. | tests/test_english_messages.py::test_e08_t03_c3_the_help_is_english | green |
| E08-T04-C1 | The settings are read from `email.toml` with the keys `server`, `port`, `security`, `user`, `sender`, and the password from `KOSTUR_SMTP_PASSWORD`; the old file and variable are not read. | tests/test_english_settings.py::test_e08_t04_c1_settings_are_read_from_email_toml<br>tests/test_english_settings.py::test_e08_t04_c1_the_old_file_and_keys_are_not_read | green |
| E08-T04-C2 | The outbox is `outbox.csv`; a file `giden.csv` is not used. | tests/test_english_settings.py::test_e08_t04_c2_the_outbox_is_outbox_csv | green |
| E08-T04-C3 | The launchd and systemd jobs, their labels, their files and the lines of `kostur prepare --list` are English and are made with the new command names. | tests/test_english_settings.py::test_e08_t04_c3_the_launchd_job_is_english_and_uses_the_new_commands<br>tests/test_english_settings.py::test_e08_t04_c3_the_systemd_units_are_english_and_use_the_new_commands | green |
| E08-T04-C4 | A missing or wrong setting is a message in English that names the setting by its new name. | tests/test_english_settings.py::test_e08_t04_c4_a_wrong_setting_is_named_by_its_new_name[sender = "a@b.com"-server]<br>tests/test_english_settings.py::test_e08_t04_c4_a_wrong_setting_is_named_by_its_new_name[server = "x"-sender]<br>tests/test_english_settings.py::test_e08_t04_c4_a_wrong_setting_is_named_by_its_new_name[text2-security]<br>tests/test_english_settings.py::test_e08_t04_c4_a_wrong_setting_is_named_by_its_new_name[text3-port]<br>tests/test_english_settings.py::test_e08_t04_c4_a_wrong_setting_is_named_by_its_new_name[server = "x"\\nsender = "a@b.com"\\nuser = 1-user]<br>tests/test_english_settings.py::test_e08_t04_c4_a_missing_file_and_a_missing_password_are_english | green |
| E08-T10-C1 | The lock is `.kostur/lock`, the send history is `.kostur/sent.json`, the pending approvals are in `.kostur/pending/` and the scheduler log is `.kostur/scheduler.log`; the old names are not read or written. | tests/test_english_internal_names.py::test_e08_t10_c1_the_names_of_the_files_are_english<br>tests/test_english_internal_names.py::test_e08_t10_c1_the_lock_is_a_file_named_lock<br>tests/test_english_internal_names.py::test_e08_t10_c1_an_old_file_is_not_read<br>tests/test_english_internal_names.py::test_e08_t10_c1_the_scheduler_log_is_scheduler_log | green |
| E08-T10-C2 | A test runs `prepare`, `approve` and `run` in a temporary folder and finds that no file or directory under `.kostur/` has a Turkish letter or an old name. | tests/test_english_internal_names.py::test_e08_t10_c2_no_old_name_or_turkish_letter_appears_inside_kostur | green |
| E08-T10-C3 | The documents name the new files, and the release note of T08 lists the old and the new names. | tests/test_english_internal_names.py::test_e08_t10_c3_the_documents_name_the_new_files_and_no_old_one | green |
| E08-T05-C1 | The library `maskeleme` is `masking`, in `libs/`, in the entry points and in the tests; `import maskeleme` is an unknown library. | tests/test_english_libraries.py::test_e08_t05_c1_the_library_is_masking_and_maskeleme_is_unknown<br>tests/test_english_libraries.py::test_e08_t05_c1_importing_maskeleme_is_an_unknown_library | green |
| E08-T05-C2 | The messages and comments of the drivers in `libs/` are English; `tr` and `en-us` keep their names and their Turkish and American data. | tests/test_english_libraries.py::test_e08_t05_c2_no_turkish_letter_is_left_in_the_drivers_and_the_library_files<br>tests/test_english_libraries.py::test_e08_t05_c2_the_data_libraries_keep_their_names_and_their_data | green |
| E08-T05-C3 | The test of T01 covers `libs/`. | tests/test_english_libraries.py::test_e08_t05_c3_the_scan_of_the_messages_covers_libs | green |
| E08-T06-C1 | The folders of `samples/` and of `tests/expected/` are `basics`, `email`, `report`, `library`, `privacy`, `region` and `orders`, and every file inside has an English name. | tests/test_english_sample_names.py::test_e08_t06_c1_folders_and_files_have_english_names | green |
| E08-T06-C2 | Every sample task, its column names in the data files and its comments are English. | tests/test_english_sample_names.py::test_e08_t06_c2_tasks_column_names_and_comments_are_english | green |
| E08-T06-C3 | The result of every sample equals its kept result, after the words of the messages and the column names are renamed; the numbers and the drafts are the same. | tests/test_english_sample_names.py::test_e08_t06_c3_results_keep_their_numbers_and_drafts | green |
| E08-T07-C1 | `docs/dil` is `docs/language`, and its files are `spec.md`, `overview.md`, `verbs.md`, `libraries.md`, `errors.md` and `examples.md`. | tests/test_english_document_names.py::test_e08_t07_c1_the_language_documents_have_english_names | green |
| E08-T07-C2 | A test finds every link of every document and of the code that points to a path, and all of them exist. | tests/test_english_document_names.py::test_e08_t07_c2_every_link_points_to_a_file_that_exists<br>tests/test_english_document_names.py::test_e08_t07_c2_every_path_named_in_the_code_and_the_documents_exists | green |
| E08-T07-C3 | No file or directory of the repository has a Turkish letter or a Turkish word in its name, except the closed record in `docs/plan/` and `docs/superpowers/brainstorm/`, listed in the test; the test holds the list of every old name of this epic (for example `dil`, `eposta`, `giden`, `kilit`, `maskeleme`, `hatirlatma`, `musteriler`, `gizle.lib`) and fails when one is found, also inside `.kostur/`, `samples/`, `libs/` and `tests/`. | tests/test_english_document_names.py::test_e08_t07_c3_no_file_or_directory_has_a_turkish_name | green |
| E08-T08-C1 | A test named for each of E08-C1 to E08-C6 exists and passes. | tests/test_epic_e08.py::test_e08_t08_c1_every_epic_criterion_has_a_test | green |
| E08-T08-C2 | `docs/release-notes/0.2.0.md` lists every old name with its new one (commands, options, settings, variable, library, folders) and says: schedule again, rename the settings and the imports. | tests/test_epic_e08.py::test_e08_t08_c2_the_release_note_has_a_table_for_each_kind_of_name | green |
| E08-T11-C1 | `samples/` holds `README.md`, `en/` and `tr/` only; the folders `basics`, `email`, `library`, `privacy`, `region` and `report` are in `samples/en/`, and the kept results are in `tests/expected/en/` and `tests/expected/tr/`. | tests/test_english_and_turkish_samples.py::test_e08_t11_c1_samples_hold_only_a_readme_and_the_two_sets | green |
| E08-T11-C2 | No file of `samples/en/` has a Turkish letter in its name, its text or its data: values such as names, cities and notes are English too. | tests/test_english_and_turkish_samples.py::test_e08_t11_c2_nothing_in_the_english_set_is_turkish | green |
| E08-T11-C3 | `samples/tr/` has a folder and a task for every one of `samples/en/`, with Turkish file names (at least one with a Turkish letter and at least one without), Turkish column names, Turkish messages and Turkish data. | tests/test_english_and_turkish_samples.py::test_e08_t11_c3_the_turkish_set_mirrors_the_english_set_in_turkish<br>tests/test_english_and_turkish_samples.py::test_e08_t11_c3_the_two_sets_show_the_same_things | green |
| E08-T11-C4 | Every task of both sets passes `check`, `try` and `run`, and its screen output and written files equal the kept result; the date is 31.12.2026 and no e-mail is sent. | tests/test_english_and_turkish_samples.py::test_e08_t11_c4_every_task_of_both_sets_keeps_its_result | green |
| E08-T11-C5 | The `region` sample of `tr` writes the Turkish format with `Import tr`; every sample of `en` writes the American format with `Import en-us`, so that no Turkish word such as `hayır` is written by the program; every core verb and ready library is in a sample of the two sets together (`tr` only in `tr`). | tests/test_english_and_turkish_samples.py::test_e08_t11_c5_en_sets_write_the_american_format_and_tr_sets_the_turkish_one | green |
| E08-T11-C6 | `explain` prints the English word `then` where a `Choose` case is told, and no word of the program's own text is Turkish; a word a task or a data file holds is shown as it is. | tests/test_english_and_turkish_samples.py::test_e08_t11_c6_explain_tells_a_choose_case_with_then[report/urgency.task]<br>tests/test_english_and_turkish_samples.py::test_e08_t11_c6_explain_tells_a_choose_case_with_then[rapor/aciliyet.task] | green |
| E08-T12-C1 [epic] | The test of the installed package approves with `y`, the only answer the program takes, and the draft is written. | tests/installed_package.py::test_e01_c1_e01_t03_c2_e01_t04_c2_e08_t12_c1_from_excel_to_the_draft_of_an_email | green |
| E08-T13-C1 | `docs/language/errors.md` and section 15 of `docs/language/spec.md` quote the messages as the program prints them; a test fails when one of the old Turkish messages is in them. | tests/test_epic_review_e08.py::test_e08_t13_c1_the_error_guide_and_the_spec_quote_the_english_messages<br>tests/test_epic_review_e08.py::test_e08_t13_c1_a_quoted_message_is_one_the_program_has[is in more than one row-kostur/verbs/match.py]<br>tests/test_epic_review_e08.py::test_e08_t13_c1_a_quoted_message_is_one_the_program_has[is in two rows-kostur/calls.py]<br>tests/test_epic_review_e08.py::test_e08_t13_c1_a_quoted_message_is_one_the_program_has[has an Excel error in cell-libs/excel/driver.py]<br>tests/test_epic_review_e08.py::test_e08_t13_c1_a_quoted_message_is_one_the_program_has[Division by zero-kostur/evaluate.py]<br>tests/test_epic_review_e08.py::test_e08_t13_c1_a_quoted_message_is_one_the_program_has[No match in-kostur/verbs/match.py]<br>tests/test_epic_review_e08.py::test_e08_t13_c1_a_quoted_message_is_one_the_program_has[is empty, skipped-kostur/calls.py]<br>tests/test_epic_review_e08.py::test_e08_t13_c1_a_quoted_message_is_one_the_program_has[Sent before, skipped-kostur/history.py] | green |
| E08-T13-C2 | A folder that holds nothing but `__pycache__` does not count as a file or directory of the repository in the tests of the names; a folder with any other file still does. | tests/test_epic_review_e08.py::test_e08_t13_c2_a_folder_with_only_a_cache_does_not_count | green |
| E08-T13-C3 | `uv.lock` is not in the repository, and `.gitignore` names it, so that `uv run` does not bring it back. | tests/test_epic_review_e08.py::test_e08_t13_c3_the_lock_file_of_uv_is_ignored_and_not_in_the_repository | green |
| E08-T13-C4 | The six messages that still hold Turkish words without a Turkish letter are English: K503 (sending stops), K308 (a column listed twice), K110 (a date that does not exist), K104 (a word that cannot stand here) and the two usage lines of `Choose` and `Native`; a test fails when such a word is in a text of `kostur/` or `libs/`. | tests/test_epic_review_e08.py::test_e08_t13_c4_no_word_of_the_old_messages_is_left<br>tests/test_epic_review_e08.py::test_e08_t13_c4_the_messages_of_a_task_are_english[Only ad, ad-The column 'ad' is listed twice.]<br>tests/test_epic_review_e08.py::test_e08_t13_c4_the_messages_of_a_task_are_english[Join ad by il, il-The column 'il' is listed twice in 'by'.]<br>tests/test_epic_review_e08.py::test_e08_t13_c4_the_messages_of_a_task_are_english[Keep ad is 31.02.2026-'31.02.2026' is not a date on the calendar.]<br>tests/test_epic_review_e08.py::test_e08_t13_c4_the_messages_of_a_task_are_english[Choose x\\n "a"-It is written like this: "<template>" when <condition> or "<template>" otherwise]<br>tests/test_epic_review_e08.py::test_e08_t13_c4_the_messages_of_a_library_are_english[Library x\\n\\nDo\\n-'Do' cannot be here.]<br>tests/test_epic_review_e08.py::test_e08_t13_c4_the_messages_of_a_library_are_english[Library x\\n\\nStep Foo\\n a text\\nNative foo\\n-message1]<br>tests/test_epic_review_e08.py::test_e08_t13_c4_the_message_of_a_sending_that_stops_is_english | green |
| E08-C1 [epic] | The program prints no Turkish: every message, question, explanation and help text in `kostur/` and `libs/` is English, and a test fails when a Turkish letter or a word of the old messages is found there. | tests/test_epic_e08.py::test_e08_c1_the_program_prints_no_turkish | green |
| E08-C2 [epic] | The commands are `check`, `explain`, `try`, `debug`, `run`, `prepare`, `approve`, `columns` and `pending`; an old command such as `dene` is refused like any unknown command. | tests/test_epic_e08.py::test_e08_c2_an_old_command_is_refused_like_any_unknown_command[kontrol]<br>tests/test_epic_e08.py::test_e08_c2_an_old_command_is_refused_like_any_unknown_command[acikla]<br>tests/test_epic_e08.py::test_e08_c2_an_old_command_is_refused_like_any_unknown_command[dene]<br>tests/test_epic_e08.py::test_e08_c2_an_old_command_is_refused_like_any_unknown_command[calistir]<br>tests/test_epic_e08.py::test_e08_c2_an_old_command_is_refused_like_any_unknown_command[hazirla]<br>tests/test_epic_e08.py::test_e08_c2_an_old_command_is_refused_like_any_unknown_command[onayla]<br>tests/test_epic_e08.py::test_e08_c2_an_old_command_is_refused_like_any_unknown_command[sutunlar]<br>tests/test_epic_e08.py::test_e08_c2_an_old_command_is_refused_like_any_unknown_command[bekleyenler]<br>tests/test_epic_e08.py::test_e08_c2_an_old_command_is_refused_like_any_unknown_command[zamanla]<br>tests/test_epic_e08.py::test_e08_c2_the_commands_are_english | green |
| E08-C3 [epic] | The settings are `email.toml`, `outbox.csv` and `KOSTUR_SMTP_PASSWORD` with English keys; the old names are not read. | tests/test_epic_e08.py::test_e08_c3_the_settings_keep_the_new_names_only | green |
| E08-C4 [epic] | Every file and directory of the repository has an English name, except the Turkish copy of the samples in `samples/tr/`, and no old name such as `docs/dil` or `samples/eposta` is left. | tests/test_epic_e08.py::test_e08_c4_every_file_and_directory_has_an_english_name | green |
| E08-C5 [epic] | The samples come in two complete sets. `samples/en/` is English in everything (task, file names, column names, data, messages, library `masking`); `samples/tr/` is Turkish in everything; the result of every sample of both sets is the one that is kept for it. | tests/test_epic_e08.py::test_e08_c5_every_sample_is_english_and_keeps_its_result | green |
| E08-C6 [epic] | The release note names every old name and its new name, and tells a user of 0.1.0 to schedule again, rename the settings and the imports. | tests/test_epic_e08.py::test_e08_c6_the_release_note_names_every_old_name_and_its_new_name<br>tests/test_epic_e08.py::test_e08_c6_the_release_note_tells_what_to_do | green |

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

1. `git switch epic/E08-english-interface`; the code has the fingerprint 10e860aa1106d719340b1c9bc9772898949c61e9.
2. Set it up: `sh checks/setup.sh`
3. Build it: `.venv/bin/python -m build`
4. Run the whole suite: `.venv/bin/python checks/run_tests.py tests/installed_package.py`

What was tried, for each criterion that shows the epic as a whole:

- E08-T12-C1 [epic]: The test of the installed package approves with `y`, the only answer the program takes, and the draft is written.: green
  - `tests/installed_package.py::test_e01_c1_e01_t03_c2_e01_t04_c2_e08_t12_c1_from_excel_to_the_draft_of_an_email`
- E08-C1 [epic]: The program prints no Turkish: every message, question, explanation and help text in `kostur/` and `libs/` is English, and a test fails when a Turkish letter or a word of the old messages is found there.: green
  - `tests/test_epic_e08.py::test_e08_c1_the_program_prints_no_turkish`
- E08-C2 [epic]: The commands are `check`, `explain`, `try`, `debug`, `run`, `prepare`, `approve`, `columns` and `pending`; an old command such as `dene` is refused like any unknown command.: green
  - `tests/test_epic_e08.py::test_e08_c2_an_old_command_is_refused_like_any_unknown_command[kontrol]`
  - `tests/test_epic_e08.py::test_e08_c2_an_old_command_is_refused_like_any_unknown_command[acikla]`
  - `tests/test_epic_e08.py::test_e08_c2_an_old_command_is_refused_like_any_unknown_command[dene]`
  - `tests/test_epic_e08.py::test_e08_c2_an_old_command_is_refused_like_any_unknown_command[calistir]`
  - `tests/test_epic_e08.py::test_e08_c2_an_old_command_is_refused_like_any_unknown_command[hazirla]`
  - `tests/test_epic_e08.py::test_e08_c2_an_old_command_is_refused_like_any_unknown_command[onayla]`
  - `tests/test_epic_e08.py::test_e08_c2_an_old_command_is_refused_like_any_unknown_command[sutunlar]`
  - `tests/test_epic_e08.py::test_e08_c2_an_old_command_is_refused_like_any_unknown_command[bekleyenler]`
  - `tests/test_epic_e08.py::test_e08_c2_an_old_command_is_refused_like_any_unknown_command[zamanla]`
  - `tests/test_epic_e08.py::test_e08_c2_the_commands_are_english`
- E08-C3 [epic]: The settings are `email.toml`, `outbox.csv` and `KOSTUR_SMTP_PASSWORD` with English keys; the old names are not read.: green
  - `tests/test_epic_e08.py::test_e08_c3_the_settings_keep_the_new_names_only`
- E08-C4 [epic]: Every file and directory of the repository has an English name, except the Turkish copy of the samples in `samples/tr/`, and no old name such as `docs/dil` or `samples/eposta` is left.: green
  - `tests/test_epic_e08.py::test_e08_c4_every_file_and_directory_has_an_english_name`
- E08-C5 [epic]: The samples come in two complete sets. `samples/en/` is English in everything (task, file names, column names, data, messages, library `masking`); `samples/tr/` is Turkish in everything; the result of every sample of both sets is the one that is kept for it.: green
  - `tests/test_epic_e08.py::test_e08_c5_every_sample_is_english_and_keeps_its_result`
- E08-C6 [epic]: The release note names every old name and its new name, and tells a user of 0.1.0 to schedule again, rename the settings and the imports.: green
  - `tests/test_epic_e08.py::test_e08_c6_the_release_note_names_every_old_name_and_its_new_name`
  - `tests/test_epic_e08.py::test_e08_c6_the_release_note_tells_what_to_do`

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
- coverage of the changed code: the command passed with a threshold of 80% and 177 changed files

The review of the epic is not complete: the review has open findings: docs/language/errors.md and docs/language/spec.md section 15 still quote messages in Turkish that the program prints in English; uv.lock came in with T11, lists no dependency and nothing uses it; tests of E08-T05-C1, E08-T07-C3 and E08-C4 fail where only __pycache__ of a renamed folder is left; six messages of the program still hold Turkish words without a Turkish letter: kostur/runner.py:124, kostur/values.py:106, kostur/verbs/base.py:35, kostur/library_parser.py:138 and 154, kostur/steps.py:120. Say of each whether it is fixed or a debt, with `devflow epic review finding fixed <what>` or `... finding debt <what>`.

## Acceptance

Accepted by the developer on 2027-01-01.

Accepted code: 10e860aa1106d719340b1c9bc9772898949c61e9
