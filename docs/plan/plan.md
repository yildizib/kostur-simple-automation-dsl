# Plan

Status: accepted (2026-12-31)

## Release 0.2.0: a more readable language

Must have:
- All items of a customer are joined into one text, without a limit to their number.
- A person meets only English in the program: messages, commands, settings and library names.
- A condition, a period, a choice of rows per group and a summary are each written in one readable line.
- No row is left out silently because a cell is empty: a notice names it.
- `Use` can say what a file is for, several files open as one table, and an old result is kept when a new one is written.
- Samples of the size of real office work, with libraries, show the language in both languages: two medium tasks, a large one and a company of several tasks.
- A draft and a real sending are different words in the task; nothing is sent without approval, unless the task itself says so with a limit.
- The same e-mail is not sent twice, unless the task itself says `every time`.
- The documents, the samples, the AI guide, the release note and the project page show only the new language, and this is checked.

### E01 skeleton
status: completed | depends: none
Goal: Var olan akış (Excel oku, topla, e-posta taslağı yaz) kurulu paketle baştan sona çalışır ve devflow her kontrolü kendi komutuyla yapar.
Out of scope: Yeni dil özelliği; `Join`, `word` ve ek sonraki epic'lerdedir.
Notes: Kontrol komutları `.devflow/config.yml` dosyasına girer. Geliştirme bağımlılığı olarak `ruff`, `pytest-cov` ve `pip-audit` önerilir.

### E02 join
status: completed | depends: E01
Goal: With `Join` a person sees all items of a customer in one text and can put it into an e-mail.
Out of scope: A separator of choice, the largest and the smallest value, the average.
Notes: Decision 0001. Order: the two specs, documents, AI guide, code, sample.

### E08 english-interface
status: completed | depends: E02
Goal: A person meets only English in Koştur: messages, commands, settings, library names, sample tasks and the project page.
Out of scope: Support for the old names; a choice of language for the messages; the keywords of the language, which are English already; the Turkish `Format` and the reading of Turkish data; the Turkish part of `README.md` and of the project page, where only the names change.
Notes: Decided by the developer on 2027-01-01. The old names (`dene`, `calistir`, `onayla` and the others) stop working at once, without a transition. Besides the commands this covers `eposta.toml`, `giden.csv`, `KOSTUR_SMTP_SIFRE`, the library `maskeleme`, the names of every file and directory (`docs/dil/`, the folders and files of `samples/`, the files of `libs/` and the like) and the commands and outputs on the branch `gh-pages`. The library `turkce` of E05 gets an English name from the start. The release note says what a user of 0.1.0 has to do: schedule again, rename the settings and the imports. It comes before E03, so that later messages and samples are written in English from the start.

### E09 reading-and-calculation
status: completed | depends: E08
Goal: A person reads in one plain line which rows a task takes and what it adds up, and is told about every row that an empty cell left out.
Out of scope: Opening several files, the roles in `Use` and the rules for libraries (E10); sending and approval (E11); the last review of all documents, samples and the AI guide (E12).
Notes: Spec first, then code; in the same epic the language documents, the AI guide and the samples of both sets follow for everything it changes, so that none of them shows a form that no longer works. The promise of compatibility in `spec.md` 16.8 goes. Conditions: `and` and `or` on one line with parentheses when mixed, `at least`, `at most`, `from`, `until`, `is any of`, `is none of`, comparing two columns, and brackets where a word is both a value and a column. Periods such as `in last month`, with the real dates shown. `Keep ... per ...`. `Total`, `Average` and `Count` with `as`, and `Summarize`. `Fill`, numbers in `Choose`, `month of`, `year of`, a date plus or minus days. Notices for empty cells, and the warnings of `check` about conditions and periods. A test compares the results with a separate calculation. A reading test with 3-5 people who do not program can run during this epic; what it finds is decided before E12.

### E10 files-and-libraries
status: completed | depends: E09
Goal: A person sees in `Use` what every file is for, opens several files as one table, and does not lose an old result when a new one is written.
Out of scope: New file types; another date pattern for old copies; a library that opens a file.
Notes: Spec first, then code; in the same epic the language documents, the AI guide and the samples of both sets follow for everything it changes, so that none of them shows a form that no longer works. The optional roles `as input`, `as output` and `replacing old`; old copies in the subfolder `old`; a `Use` line that goes on after a comma; `.xlsx` and `.csv` without `Import`; `Open a, b` and `Open every .xlsx in <folder>` with `file name as`. Libraries: only ASCII outside their texts, only columns given as parameters or made by themselves, `[name]` is the parameter, only columns named by the task leave a step, no files opened. Critical: writing over a file.

### E11 sending-and-approval
status: completed | depends: E10
Goal: A person sees in the task whether an e-mail is a draft or is really sent, approves it on a screen that shows the risks first, and can let a small daily report go without a question.
Out of scope: Attachments (E04); other channels than e-mail; leaving one person out on the approval screen.
Notes: Spec first, then code; in the same epic the language documents, the AI guide and the samples of both sets follow for everything it changes, so that none of them shows a form that no longer works. `Draft email` and `Send email` replace `Import email` and `Import smtp`; `once per` and `every time`; `if empty` replaces `Problem`; the order of the approval screen; a new preparation beside the one that waits; `Send without asking   email, at most <n>` with its safeguards. The three findings of the code review of 2026-12-31 are corrected: days count from the planned day, the case of an address is ignored, a changed task name gives a warning. Critical: no e-mail to a wrong person, none twice, none without the permission written in the task. Tests never send an e-mail.

### E13 large-samples
status: completed | depends: E11
Goal: A person sees in samples of the size of real office work how tasks and their libraries read and work together, from a medium task to the month end of a whole company.
Out of scope: New verbs and patterns; real data of persons or companies; documents from templates (E03).
Notes: Every sample is in `samples/en/` and `samples/tr/` and imports libraries of its own. Two medium tasks of 30 to 40 lines: the monthly sales report of the branches (`Open every`, `file name as`, a period, `Summarize`, a library for shares), and stock with a proposal of what to order (two files with `Match`, `Choose`, `Fill`, a library with a `yes/no` parameter). One large task of 60 to 80 lines: the weekly collection with several files, two or three libraries, degrees of delay, a summary for each representative, e-mail and approval. One company, in a folder of its own: 5 to 6 tasks of 30 to 80 lines for the month end, where the output of one is the input of the next, 4 to 5 libraries of which one calls another and at least one serves several tasks, and 5,000 to 10,000 rows in the files of 6 branches, invoices, payments, customers, products and targets; its `README` gives the order of the tasks. No task is longer than 80 lines; longer work becomes two tasks. Together the libraries also use parameters of the types `date` and `yes/no`, which no sample has yet. The data is invented and comes from a script with a fixed seed, with empty cells, names written in different ways, equal amounts and payments that fall short. Each result is kept and compared like those of the other samples, and the totals of the company are also compared with a separate calculation. The time that the company takes is measured. What the samples show to be missing in the language goes to the developer before the release. One of the large tasks can serve for the reading test with 3 to 5 persons who do not program.

### E14 small-language-fixes
status: in_progress | depends: E13
Goal: A person writes the month end of an office without rounding by hand, without a date that depends on the day of the run, and without a notice that is longer than the result.
Out of scope: The share of the whole table; bringing different spellings of a name together; `by` and `in` inside a name.
Notes: Five of the findings of E13-T07 in `docs/SESSIONS.md`, decided by the developer on 2027-01-02. Spec first, then code; in the same epic the language documents, the AI guide and the samples of both sets follow. `, rounded to <n>` at the end of a calculation in `Add`; a short notice of `Match`; `last day of last month` and `last day of this month` as date values; `once per <column> every month`; dates and yes/no in an Excel file follow the imported `Format`. The samples of the company use the new forms and the separate calculation is brought along.

### E12 samples-guide-and-page
status: planned | depends: E14
Goal: A person and an AI that see Koştur for the first time learn only the new language, from the documents, the samples, the AI guide, the release note and the project page.
Out of scope: A new design of the project page; running Koştur in the browser; new verbs.
Notes: Everything is checked against `spec.md`: `README.md`, `overview.md`, `verbs.md`, `libraries.md`, `errors.md`, `examples.md`, `libs/README.md`, `samples/README.md`, the open decisions in `docs/architecture/adr/` and the lines marked as not implemented in `docs/MEMORY.md`. A test parses every example in the documents and the AI guide, runs every sample of both sets against its kept result, finds no old form, and finds every new verb and pattern in a sample and in the AI guide. The samples are revised as a whole, and the AI guide is written again as one text and tried with an AI that does not know the project: it writes tasks from plain requests, and the results are compared with a separate calculation. The release note tells a user of 0.1.0 what to change. `gh-pages` is prepared here and published by the developer together with the release. Closes the debt of E08 on the AI guide.

## Release 0.3.0: producing, sending and reading documents

Must have:
- For every row, the document of that customer is produced from a Word template.
- After approval the document is attached to the e-mail of the same customer; it is not sent without approval or a second time.
- An amount is written in words; IBAN, TCKN and VKN are checked.
- A `.txt` file is read and written.
- The table in a PDF that contains text, and an e-invoice XML file, open as a table.
- Values read from a scanned document are put before the person to check before they are used.

### E03 word-documents
status: planned | depends: E12
Goal: A person gives a Word template; `kostur try` shows which document is prepared for every customer, and the documents are filled in correctly.
Out of scope: Reading a table from Word, producing PDF, a table in the document whose rows multiply, and images.
Notes: Decisions 0002 and 0004; their examples are first brought to the grammar of 0.2.0. The template can be chosen by the type of the customer. In this epic the document is seen only in the tests and in the sample; sending is in E04.

### E04 email-attachment
status: planned | depends: E03
Goal: A person attaches to every customer their own document and sends it after approval; with `Draft email` they look at the documents in a folder first.
Out of scope: More than one attachment, HTML e-mail, attaching a file that is not a document.
Notes: Decision 0003; its examples are first brought to the grammar of 0.2.0. Includes an end-to-end test with hundreds of rows of data. That someone who does not program can read the task is tried by hand.

### E05 turkce-and-txt
status: planned | depends: E04
Goal: A person shows an amount in words, separates wrong identity and account numbers, and works with a plain text file.
Out of scope: Asking a service whether the number really exists; a separate `.txt` file per row.

### E06 pdf-and-xml
status: planned | depends: E05
Goal: A person opens an incoming PDF or e-invoice file like Excel and works on it with the same verbs.
Out of scope: Scanned PDF, writing PDF, sending an e-invoice.
Notes: Opening all files in a folder is decided and comes with E10; here it also works for PDF and XML.

### E07 ocr
status: planned | depends: E06
Goal: A person turns scanned documents into a table and checks the result in Excel.
Out of scope: Sending the result of OCR unchecked; handwriting.
Notes: Which OCR tool is used is decided before the epic is opened.

## Change log

- 2027-01-01: E03, E08: The developer decided that messages, commands and samples become English, before E03 adds new ones
- 2027-01-01: 0.2.0, E02, E03, E04, E05, E06, E07: Translate the plan into English; the content does not change
- 2027-01-01: E08: The developer decided that E08 replaces the Turkish names at once, without support for the old ones, and covers settings, library and file names and the project page too
- 2027-01-01: E08: The developer decided that file names and directory names become English too
- 2027-01-01: E08: The developer asked for a task that gives the files in `.kostur/` (lock, pending approvals, send history, scheduler log) English names; added as T10, between T04 and T05; no epic criterion changes
- 2027-01-01: 0.2.0, 0.3.0, E03, E04, E05, E06, E07, E09, E10, E11, E12: 0.2.0 becomes the release of the more readable language with the new epics E09 to E12; E03, E04, E05, E06 and E07 move to 0.3.0 after E12
- 2027-01-01: 0.2.0, E12, E13: The developer asked for medium and large samples with libraries, data and several tasks, as an epic of its own (E13) in 0.2.0, between E11 and E12
- 2027-01-02: E12, E14: The developer decided that five findings of E13-T07 are solved in 0.2.0, as an epic of its own (E14) between E13 and E12, and approved its plan
