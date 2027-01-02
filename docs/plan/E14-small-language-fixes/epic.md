# E14 small-language-fixes

Status: accepted (2027-01-02)

Issue: github#132

Goal: A person writes the month end of an office without rounding by hand, without a date that depends on the day of the run, and without a notice that is longer than the result.

Out of scope: The share of the whole table; bringing different spellings of a name together; `by` and `in` inside a name.

## Epic criteria

- E14-C1: In at least 500 generated cases rounding, the last day of a month and monthly sending equal a separate calculation that does not use the code of `kostur/`.
- E14-C2: Tasks without the new forms give the same results as before, except for the notice of `Match` and the Excel format with an imported `Format`.
- E14-C3: Every new form that is written wrongly is refused with a message that says what to write.
- E14-C4: Every new form is in `spec.md`, in the language documents, in the AI guide and in a sample of `samples/en/` and of `samples/tr/`; every sample gives its kept result.
- E14-C5 [manual]: The developer reads the month end report and says that a person who does not program understands it.

## Decisions

- Proof of the epic criteria: the tests of T06 carry E14-C1 to E14-C4; E14-C5 is looked at with the month end report of T06.
- The five changes are findings of E13-T07, decided by the developer on 2027-01-02; the reasons are in `docs/MEMORY.md`.
- Each task writes its rule into `spec.md` first, then into the code, and brings the language documents and the AI guide along. The samples of the company follow in T06.
- No test sends an e-mail.

Approved by the developer with this plan on 2027-01-02:

- A half is rounded up as in Excel and as on the screen (6.4): `2.345` becomes `2.35`. 0 to 6 places can be written; Empty stays Empty; nothing is rounded by itself.
- `every month` means the calendar month of the planned day (13.3): sent on 25 January, it goes out again on 1 February, but not twice in February.
- The notice of `Match` names up to three values that were not found; with more, the first three and the number of the others. The approval screen shows the same.
- `last day of this month` is added beside `last day of last month`, and no other form.
- For E14 only, the developer allows up to three helper agents, which write code and tests in separate copies. They commit nothing; the main agent reads, tests, documents and merges everything.

## Change log
