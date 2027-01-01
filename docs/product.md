# Product

Status: accepted (2027-01-01)

## User

A person who does not program and does their work with Excel, Word and e-mail (accounting, sales, order tracking).
AI writes the task; the person reads it, tries it out and approves it. The priority is the user who produces documents and messages from a table, not the one who processes incoming documents.

## Problem

Letters, reminders and notices for a single customer are prepared by copying from Excel by hand. A Python script written
by AI cannot be read and checked by this person. A Koştur task can be read; the points where it writes a file, sends and asks for approval are visible in the task.

0.1.0 does this work only halfway: it cannot join rows into one text,
cannot produce a Word document per row and cannot attach a file to an e-mail.

## First release

0.2.0: a language that the person understands when reading it: which rows are taken, what is added up, which files are written and what is really sent.

0.3.0: from the order items in an Excel file, produce a Word document of their own for every customer, and after approval attach it to an e-mail and send it.
`Join`, which joins rows, comes with 0.2.0; a Word document per row and the e-mail attachment follow.

Also in 0.3.0, in this order: the library for Turkish numbers and `txt`; reading `pdf` and `xml`; OCR.

## Out of scope

- Sending the result of OCR before the person has checked it.
- General-purpose programming: variables, loops and functions.
- Sending without approval, unless the task itself says so with `Send without asking` and a limit. Otherwise a scheduled task only prepares.
- The Windows scheduler and publishing on PyPI; both need a separate decision.

## Success measure

0.2.0 is a success if a person who does not program reads a task of the new language and correctly tells which rows it takes, what it adds up and what
will go to whom (the developer tries this by hand with 3-5 people), and if no row, file or e-mail is lost, left out or sent twice silently.

0.3.0 is a success if:

1. A single task prepares a Word document of their own for every customer from an Excel file with hundreds of rows, and after approval attaches it to their e-mail.
   There is no limit to the number of items per customer.
2. The items and the grand total in every document match the Excel file exactly; no document goes to another customer. Automatic tests prove this.
3. No e-mail goes out before approval is given, and the same e-mail is not sent twice.
4. A person who does not program reads the task and correctly tells what will go to whom. The developer tries this by hand.
5. The amount is written in words, `.txt` is read and written; a PDF that contains text and an e-invoice XML file open as a table; the result of a scanned document
   is put before the person to check.

## Critical core

- Sending: approval, `once per` and the sending history. A mistake means an e-mail to the wrong person or sent twice.
- Calculation and matching: `Total`, `Match` and the new `Join`. A mistake shows the customer a wrong amount or the item of someone else.
- Matching a document with its recipient: the document of one customer must not be attached for another customer.
