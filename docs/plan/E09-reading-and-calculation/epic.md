# E09 reading-and-calculation

Status: accepted (2027-01-01)

Issue: github#56

Goal: A person reads in one plain line which rows a task takes and what it adds up, and is told about every row that an empty cell left out.

Out of scope: Opening several files, the roles in `Use` and the rules for libraries (E10); sending and approval (E11); the last review of all documents, samples and the AI guide (E12).

## Epic criteria

- E09-C1: For at least 500 generated tasks that use the new conditions, periods, choices per group and summaries, the result equals a separate calculation that does not use the code of `kostur/`.
- E09-C2: In those tasks every row that an empty cell left out of a choice, a total or a calculation is named in a notice, and no notice names a row that was not left out.
- E09-C3: A form that no longer works (`Total` or `Count` without `as`) is refused with a message that shows the new line to write.
- E09-C4: Every new verb and pattern is in `spec.md`, in `verbs.md`, in the AI guide and in a sample of `samples/en/` and of `samples/tr/`; every example parses and every sample gives its kept result.

## Decisions

- Proof of the epic criteria: the tests of T09 carry E09-C1 to E09-C4.
- The rules are those of `docs/SESSIONS.md`, 2027-01-01 13:54, 14:01 and 15:06. Each task writes them into `spec.md` first, then into the code.
- Each task also changes the language documents, the AI guide and both sets of samples for what it adds, so that nothing shows a form that no longer works.
- New whole words in a bare name that need brackets: `and`, `in`, `at`, `as`, `per`, `from`, `until`. The message of K107 that suggests the brackets covers them; there is no new rule.
- `is none of` treats an empty cell as `is not` does: the row fits.
- A total of a group whose cells are all empty stays 0, with a notice, so that `Ödenen` can be subtracted from `Tutar` for a customer who paid nothing. The average, highest, lowest, latest and earliest of such a group are empty.
- The new name after `as` may be the name of the column that is added up, because that column is gone after the step: `Total Tutar by Müşteri as Tutar`.
- `Keep highest ...` is a choice per group only when the line has no operator: `Keep first name is Ali` stays a condition on the column `first name`.
- The filters on the approval screen come with E11; in this epic `explain` and `try` show the real dates of a period.
- The reading test with 3-5 people can start after T08; it is a criterion of E12, before the release.

## Change log
