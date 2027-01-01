# E10 files-and-libraries: tasks

## T01 roles-in-use
status: completed | issue: github#77 | branch: feature/E10-T01-roles-in-use | pr: #78 (7bbda3b) | depends: none
Goal: A person sees in the `Use` line which files are read and which are written.
- [x] E10-T01-C1: `<file> as input` and `<file> as output` work in `Use`; none, some or all files may have a role.
- [x] E10-T01-C2: A file `as input` that the task saves, and a file `as output` that it opens, are refused by `check`, which names the line.
- [x] E10-T01-C3: A `Use` line that ends with a comma goes on in the next line; a comma with nothing after it is refused.
- [x] E10-T01-C4: `explain` says for every file whether it is read or written.
Out of scope: What `as output` permits and `replacing old` (T02).
Documents: `docs/language/spec.md`, `docs/language/overview.md`, `docs/language/errors.md`, `docs/skills/writing-kostur-tasks/SKILL.md`, `samples/`

## T02 old-copies
status: completed | issue: github#79 | branch: feature/E10-T02-old-copies | pr: #80 (87394ba) | depends: T01
Goal: A result is written without a question when the task says so, and the old one is not lost.
- [x] E10-T02-C1: `Save` to a file `as output` asks nothing, in `run` and in `prepare`; with `Ask me   before Save` it still asks, and a file without a role asks as before.
- [x] E10-T02-C2: The old file moves to `old/<name> <YYYY.MM.DD>.<ext>` with the day it was written; a second one of the same day gets ` (2)`, and no old copy is ever written over.
- [x] E10-T02-C3: `as output replacing old` keeps no copy.
- [x] E10-T02-C4: When the move or the writing fails at any point, the old result is still there complete, and the message says where.
- [x] E10-T02-C5: `try` and `explain` say that an old file will be moved or replaced, and change nothing.
Out of scope: Another date pattern; deleting old copies after some time.
Documents: `docs/language/spec.md`, `docs/language/overview.md`, `docs/language/errors.md`, `docs/skills/writing-kostur-tasks/SKILL.md`, `docs/language/verbs.md`, `docs/language/examples.md`, `docs/release-notes/0.2.0.md`, `samples/`

## T03 file-types-without-import
status: completed | issue: github#81 | branch: feature/E10-T03-file-types-without-import | pr: #82 (143b645) | depends: T02
Goal: A person who opens an Excel or CSV file writes no `Import` for it.
- [x] E10-T03-C1: `.xlsx` and `.csv` are read and written without an `Import` line, also in a task that has none.
- [x] E10-T03-C2: `Import excel` and `Import csv` are refused, and the message shows the line without them.
- [x] E10-T03-C3: An extension that no library defines is still K401, with the known ones in the message.
- [x] E10-T03-C4: No sample, document or part of the AI guide shows the old lines, and the kept results do not change.
Out of scope: New file types.
Documents: `docs/language/spec.md`, `docs/language/overview.md`, `docs/language/verbs.md`, `docs/language/libraries.md`, `docs/language/examples.md`, `docs/language/errors.md`, `docs/skills/writing-kostur-tasks/SKILL.md`, `docs/release-notes/0.2.0.md`, `README.md`, `libs/README.md`, `samples/`

## T04 open-several-files
status: completed | issue: github#83 | branch: feature/E10-T04-open-several-files | pr: #84 (6bf9d40) | depends: T03
Goal: A person opens the files of several branches as one table.
- [x] E10-T04-C1: `Open a.xlsx, b.xlsx` gives the rows of the files one below the other, in the order written; the files may be of different types.
- [x] E10-T04-C2: When the column names differ, the task stops and says which column is missing or extra in which file; another order of the columns is accepted.
- [x] E10-T04-C3: `, file name as <column>` adds the name of the file without its extension; a column that exists already is K307.
- [x] E10-T04-C4: An error or a notice about a row names its own file and the row number in it.
- [x] E10-T04-C5: The same file twice is refused.
Out of scope: All files of a folder (T05); several files after `Match with`.
Documents: `docs/language/spec.md`, `docs/language/overview.md`, `docs/language/verbs.md`, `docs/language/errors.md`, `docs/skills/writing-kostur-tasks/SKILL.md`, `docs/release-notes/0.2.0.md`, `samples/`

## T05 open-every-file
status: completed | issue: github#85 | branch: feature/E10-T05-open-every-file | pr: #86 (0796b68) | depends: T04
Goal: A person puts a new file into a folder, and the task reads it without a change.
- [x] E10-T05-C1: `Open every .xlsx in <folder>` opens all files of that type in the folder, by name, and is written the same way in `Use`.
- [x] E10-T05-C2: The lock files of Excel (`~$...`), other types and the folders inside, such as `old`, are not read.
- [x] E10-T05-C3: `try`, `run`, `prepare` and `explain` list the files that are opened; an empty or missing folder is an error.
- [x] E10-T05-C4: `Save` into a place that the same `Open every` would read is refused.
- [x] E10-T05-C5: Folder and file names with Turkish letters work, in both Unicode forms.
Out of scope: Folders inside folders; choosing files by a part of their name.
Documents: `docs/language/spec.md`, `docs/language/overview.md`, `docs/language/verbs.md`, `docs/language/errors.md`, `docs/skills/writing-kostur-tasks/SKILL.md`, `docs/release-notes/0.2.0.md`, `samples/`

## T06 names-in-libraries
status: completed | issue: github#87 | branch: feature/E10-T06-names-in-libraries | pr: #88 (d1439f6) | depends: T05
Goal: A library knows only the columns it is given, so that it works with the data of everybody.
- [x] E10-T06-C1: A letter outside ASCII in a name of a library is refused; in quoted texts and comments every letter is allowed.
- [x] E10-T06-C2: A column that is neither a parameter nor made in the library is refused by `check`, also when the library is checked on its own, and the message suggests a parameter.
- [x] E10-T06-C3: `[name]` is the parameter too, so `Keep left is [right]` compares two column parameters.
- [x] E10-T06-C4: The libraries of both sets of samples follow the rules, with the same kept results.
Out of scope: The columns that leave a step and files in libraries (T07).
Documents: `docs/language/spec.md`, `docs/language/libraries.md`, `docs/language/errors.md`, `docs/skills/writing-kostur-tasks/SKILL.md`, `samples/`

## T07 columns-and-files-of-library-steps
status: completed | issue: github#89 | branch: feature/E10-T07-columns-and-files-of-library-steps | pr: #90 (debccaa) | depends: T06
Goal: A library step leaves only what the task named, and the task itself shows every file.
- [x] E10-T07-C1: A column that the library makes for itself is gone after the step; the same step can be called twice in one task.
- [x] E10-T07-C2: A column of the task with the same name as one inside the library is neither changed nor an error.
- [x] E10-T07-C3: `Open`, `Match` and `Save` with a file are refused in a library, with the advice to write them in the task; a table named there with `Call it` can be opened.
- [x] E10-T07-C4: A library step as the first step of a task is refused, with the advice to write `Open` first.
Out of scope: Table parameters.
Documents: `docs/language/spec.md`, `docs/language/overview.md`, `docs/language/libraries.md`, `docs/language/errors.md`, `docs/skills/writing-kostur-tasks/SKILL.md`, `docs/release-notes/0.2.0.md`, `samples/`

## T08 comparison-and-epic-criteria
status: completed | issue: github#91 | branch: feature/E10-T08-comparison-and-epic-criteria | pr: #92 (dcdf8c5) | depends: T07
Goal: Files and libraries are compared with a separate calculation, and every criterion of the epic has a test that carries its ID.
- [x] E10-T08-C1: The comparison of E09 also generates tasks with several files, folders, file names as a column and library steps, from a fixed seed and with Turkish names.
- [x] E10-T08-C2: A test stops the writing of an output at every step of it and finds the old result each time.
- [x] E10-T08-C3: A test named for each of E10-C1 to E10-C4 exists and passes.
- [x] E10-T08-C4: The test that takes the patterns from `spec.md` also covers `Use`, `Open` and the grammar of libraries.
Out of scope: New syntax.
Documents: `docs/language/spec.md`, `docs/language/libraries.md`, `docs/skills/writing-kostur-tasks/SKILL.md`
