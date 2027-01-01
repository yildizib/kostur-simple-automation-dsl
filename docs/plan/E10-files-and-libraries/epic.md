# E10 files-and-libraries

Status: accepted (2027-01-01)

Issue: github#76

Goal: A person sees in `Use` what every file is for, opens several files as one table, and does not lose an old result when a new one is written.

Out of scope: New file types; another date pattern for old copies; a library that opens a file.

## Epic criteria

- E10-C1: For at least 500 generated tasks that open one or several files and use library steps, the result equals a separate calculation that does not use the code of `kostur/`.
- E10-C2: Wherever the writing of an output is interrupted, the old result is still there complete, under its own name or in the subfolder `old`.
- E10-C3: Every form that no longer works (`Import excel`, `Import csv`, a library that names a file, a library with a column it was not given) is refused with a message that says what to write.
- E10-C4: Every new pattern is in `spec.md`, in the language documents, in the AI guide and in a sample of `samples/en/` and of `samples/tr/`; every example parses and every sample gives its kept result.

## Decisions

- Proof of the epic criteria: the tests of T08 carry E10-C1 to E10-C4.
- The rules are those of `docs/SESSIONS.md`, 2027-01-01 14:01 and 15:06. Each task writes them into `spec.md` first, then into the code.
- Each task also changes the language documents, the AI guide and both sets of samples for what it adds, so that nothing shows a form that no longer works.
- `Import excel` and `Import csv` are refused, not ignored, so that there is one way to write a task. Compatibility with older tasks does not matter (13:54).
- The column of `file name as` holds the name without its extension: `izmir`, not `izmir.xlsx`.
- A library names no file at all: `Save` is refused in it like `Open` and `Match` with a file, so that the reader sees every file where the work is done.
- `Ask me   before Save` is stronger than `as output`: with both, the question is asked.
- A file without a role works as before: `Save` asks when the file exists, and after a yes it is written over without a copy.
- Files opened together are one table: the type of a column is found from the cells of all files, the order of the columns is that of the first file.
- `Open every` reads one subfolder, not the folders in it, in the order of the file names.
- Comments in a library are texts for a person and may be in any language; names and column names in it are ASCII.

## Change log
