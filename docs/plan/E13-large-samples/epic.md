# E13 large-samples

Status: accepted (2027-01-02)

Issue: github#115

Goal: A person sees in samples of the size of real office work how tasks and their libraries read and work together, from a medium task to the month end of a whole company.

Out of scope: New verbs and patterns; real data of persons or companies; documents from templates (E03).

## Epic criteria

- E13-C1: Every new task of `samples/en/` and `samples/tr/` passes `check`, `explain`, `try` and `run` and gives its kept result; the six tasks of the company run one after the other, each on the files that the earlier ones wrote.
- E13-C2: Every total and every row that the company writes equals a separate calculation that does not use the code of `kostur/`, in both sets.
- E13-C3: No task is longer than 80 lines, every new task imports a library of its own folder, and together the new libraries have parameters of the types `date` and `yes/no`.
- E13-C4: The six tasks of the company together take less than 60 seconds on the CI, with at least 5,000 rows of sales.
- E13-C5 [manual]: The developer reads the large weekly collection and says that it can be given to persons who do not program for the reading test.

## Decisions

- Proof of the epic criteria: the tests of T07 carry E13-C1 to E13-C4; E13-C5 is looked at with the task of T03.
- The samples use the language as it is. What they show to be missing is written down in T07 and goes to the developer; no verb and no pattern is added here.
- The one change of a rule is T01. It is here because E11 is closed and the release should not go out without it; it is done first, so that the samples are written for the final rule.
- The data comes from a script with a fixed seed, `samples/make_company.py`, which uses nothing of `kostur/`. The files that it writes are in git, so that a person can try the samples without running it.
- All names and addresses are invented; addresses end in `example.com`.
- A result file of more than 200 rows is kept as its number of rows, the totals of its number columns and its first 20 rows; the separate calculation compares all rows.
- The folder of the company is `company` in the English set and `şirket` in the Turkish set; the names of its tasks begin with the number of their order.

## Change log
