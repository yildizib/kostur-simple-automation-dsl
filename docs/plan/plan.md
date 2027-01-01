# Plan

Status: accepted (2026-12-31)

## Release 0.2.0: producing, sending and reading documents

Must have:
- All items of a customer are joined into one text, without a limit to their number.
- For every row, the document of that customer is produced from a Word template.
- After approval the document is attached to the e-mail of the same customer; it is not sent without approval or a second time.
- Tasks written for 0.1.0 run without a change, apart from the names that E08 makes English.
- An amount is written in words; IBAN, TCKN and VKN are checked.
- A `.txt` file is read and written.
- The table in a PDF that contains text, and an e-invoice XML file, open as a table.
- Values read from a scanned document are put before the person to check before they are used.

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
status: in_progress | depends: E02
Goal: A person meets only English in Koştur: messages, commands, settings, library names, sample tasks and the project page.
Out of scope: Support for the old names; a choice of language for the messages; the keywords of the language, which are English already; the Turkish `Format` and the reading of Turkish data; the Turkish part of `README.md` and of the project page, where only the names change.
Notes: Decided by the developer on 2027-01-01. The old names (`dene`, `calistir`, `onayla` and the others) stop working at once, without a transition. Besides the commands this covers `eposta.toml`, `giden.csv`, `KOSTUR_SMTP_SIFRE`, the library `maskeleme`, the names of every file and directory (`docs/dil/`, the folders and files of `samples/`, the files of `libs/` and the like) and the commands and outputs on the branch `gh-pages`. The library `turkce` of E05 gets an English name from the start. The release note says what a user of 0.1.0 has to do: schedule again, rename the settings and the imports. It comes before E03, so that later messages and samples are written in English from the start.

### E03 word-documents
status: planned | depends: E08
Goal: A person gives a Word template; `dene` shows which document is prepared for every customer, and the documents are filled in correctly.
Out of scope: Reading a table from Word, producing PDF, a table in the document whose rows multiply, and images.
Notes: Decisions 0002 and 0004. The template can be chosen by the type of the customer. In this epic the document is seen only in the tests and in the sample; sending is in E04.

### E04 email-attachment
status: planned | depends: E03
Goal: A person attaches to every customer their own document and sends it after approval; with `Import email` they look at the documents in a folder first.
Out of scope: More than one attachment, HTML e-mail, attaching a file that is not a document.
Notes: Decision 0003. Includes an end-to-end test with hundreds of rows of data. That someone who does not program can read the task is tried by hand.

### E05 turkce-and-txt
status: planned | depends: E04
Goal: A person shows an amount in words, separates wrong identity and account numbers, and works with a plain text file.
Out of scope: Asking a service whether the number really exists; a separate `.txt` file per row.

### E06 pdf-and-xml
status: planned | depends: E05
Goal: A person opens an incoming PDF or e-invoice file like Excel and works on it with the same verbs.
Out of scope: Scanned PDF, writing PDF, sending an e-invoice.
Notes: Opening all files in a folder needs a separate decision about the language; it is made before the epic is opened.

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
