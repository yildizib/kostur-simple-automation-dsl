# Libraries

A library is a reusable piece of automation that is brought in with `Import`. Developers and AI write the libraries;
the everyday user only imports them. The exact rules: [spec.md](spec.md), sections 16 and 18.

```
task (.task)  ─▶  library (.lib)  ─▶  driver (Python)
what is wanted    how the part works  the lowest-level work the language cannot do
```

## Ready libraries

| Import | What it brings | What does it do? |
|---|---|---|
| `masking` | `Mask` | hides the middle of a value with `*` |
| `regex` | `Rewrite`, `Extract` | replaces by a pattern, takes a part by a pattern |
| `tr`, `en-us` | `Format` | how numbers, dates and yes/no are written in the data; `tr` if not written |

`Draft email` shows an e-mail for every row, `Send email` **really sends** it; neither needs an `Import` ([below](#e-mail-draft-email-and-send-email)).

Excel and CSV files need no `Import` either; the extension says it all:

- `.xlsx`: opens and saves an Excel file; a text with line breaks is shown line by line; a text over 32,767 characters stops the task (K503).
- `.csv`: opens and saves a CSV file.

A file type of your own is a library in `lib/` with a `File` definition, and is imported.

### E-mail: `Draft email` and `Send email`

Both prepare one e-mail for **every row** of the table, with the same three fields, and neither is imported. `Draft email` shows what would be sent; `Send email` sends it.

```
Draft email  as taslaklar.xlsx
  to       E-posta
  subject  "Ödeme hatırlatması"
  body     "Sayın {Müşteri}, {Tutar} TL ödemeniz gecikti."
```

- `Draft email` sends nothing and asks nothing. Without a file the e-mails are shown on the screen; with `as <file>` they are written to that file, which is in `Use` like
  the file of every `Save`. With `When` the file is required, because nobody looks at the screen then.
- A draft keeps no history and counts as sent to nobody: it shows the same result every time, and a later `Send email` sends to everyone.
- If this task really sent to an address before, the draft says on which day, below the e-mail or in the column `last sent` of the file.
- If a value in `to`, `subject`, `body` or `once per` is empty, the task stops before anything is written or sent. `if empty  stop` says the same in the task. To leave out such rows and be told,
  write the line `if empty  skip and tell me` next to the fields. Both steps know this line, no other step does.
- A row with a wrong address is skipped and reported.

#### Real sending: `Send email`

```
Use      faturalar.xlsx, Send email

Do
  Open   faturalar.xlsx
  Send email  once per Fatura No every 7 days
    to       E-posta
    subject  "Ödeme hatırlatması"
    body     "Sayın {Müşteri}, {Tutar} TL ödemeniz gecikti."

Ask me   before Send email
```

- It needs `Send email` in `Use` and `Ask me before Send email` at the end. A small report to known addresses may have `Send without asking   email, at most 20` instead ([overview](overview.md#sending-without-a-question)).
- It always says how often the same person may get it. `once per Fatura No` does not send to the same value a second time; with `every 7 days` it sends again after 7 days;
  `every time` sends at every run.
- Who is left out because it was sent before is still in the table of the next step, so a second `Send email` reaches them, and a `Save` after it writes them too.
- Capital and small letters make no difference: `a@x.com` and `A@X.com` are the same person.
- Who was really sent to, and when, is in the file `.kostur/sent.json` in the task folder. Do not delete it: everyone would be sent to again.
- `every 7 days` counts from the day in `When`, also when the computer prepared later or you approved later.
- The list belongs to the name of the task, the `once per` column and `to`. If you change one of them, it starts from zero; `check` warns and names the old one.
- If the connection drops in the middle of an e-mail, nobody knows whether it arrived. The next run asks `Send again?`. After a no it asks whether the e-mail arrived; say `y` if the person
  has it, then it counts as sent. An e-mail that the server refused did not arrive; the next run simply tries it again.
- If the same value is in two rows, the task stops; first combine them with `Total ... as ...`.

Put `email.toml` in the task folder:

```toml
server   = "smtp.example.com"
port     = 587
security = "starttls"
user     = "report@example.com"
sender   = "Accounting <report@example.com>"
```

- **The password is never written to a file.** It is added to the macOS Keychain (the command asks for the password):
  `security add-generic-password -s kostur-smtp.example.com -a rapor@example.com -w`.
  On other systems the environment variable `KOSTUR_SMTP_PASSWORD` is used; if it exists it is looked at first.
- The password may contain only ASCII characters. Accounts with two-step verification usually need an app password.
- The connection is always encrypted. `security`: `starttls` (587) or `ssl` (465).
- If the settings or the password are missing, the task stops without asking and writes no file.
- If the server does not accept an address, that record is skipped and reported; it is tried again at the next run.
- If the connection breaks in the middle, the task stops and says to whom the last message went. That message may have arrived; check before running again.

### Mask

```
Mask
  from   Telefon
  first  0
  last   2
  into   maskeli telefon
```

`05321234567` → `*********67`. If the value is very short, all of it is hidden. The original column stays in the table; drop it with `Only` before saving.

Masked data is not the same as anonymous data: the first and last characters or the other columns can still give a person away.
The screen of `try` and `debug` also shows the original values.

### Rewrite and Extract

```
Extract
  from     Açıklama
  pattern  "F-\d{3}"
  into     fatura no
```

If the pattern does not match, `Rewrite` leaves the text **as it is** and `Extract` leaves it empty. That is why you use `Mask` for masking.
`Rewrite` is only for replacing a known pattern inside free text.

### Regional format

`1.250` in the data file is one thousand two hundred and fifty in Turkey and one point two five in the USA. The import line of the task says which one it is:

```
Import   en-us
```

- It changes how text cells are read and how numbers and dates look on the screen and in messages.
- It does not change the constants in the task: `1250.50` and `31.12.2026` are written the same everywhere.
- A task has a single format. No Python is needed for a new region:

```lib
Library de

Format
  decimal    ","
  thousands  "."
  date       "DD.MM.YYYY"
  yes        "ja"
  no         "nein"
```

## Your own library

Put the file in the task folder under `lib/`: `lib/collection.lib`.

```lib
Library tahsilat

Step     Overdue
  due    column
  days   number
  late   new column
Do
  Keep   due before today
  Add    late: today - due
  Keep   late over days
```

- **The only rule:** every `Step` takes the current table and leaves a new table. So the task opens a table first; a library step is never its first step.
- **Parameters** are used in the body by their names. All are required. To compare two columns, write the second in brackets: `Keep left is [right]`.
- **A library knows only the columns it is given** as a parameter or makes itself. The column of your data is written in the task: with the
  parameter `paid  column` the library says `Keep paid is no` and the task writes `paid  Ödendi`. So the same library works with the data of everybody.
- **Names have only the letters a-z and A-Z.** Quoted texts and comments may be in any language; yes and no are written `yes` and `no`.
- **Only the columns that the task names leave the step.** For a result, take its name from the caller with `new column`. A column that you make under a
  name of your own is gone after the step and never mixes with a column of the task, even if both have the same name. The same step can be called twice.
- **A library names no file.** `Open`, `Match with` and `Save` with a file are written in the task, where the reader sees them. A table that the
  library itself named with `Call it` can be opened and matched in it.
- **You cannot give permission:** if the library sends e-mail, this must also be written on the `Use` line of the task and on its `Ask me` or `Send without asking` line.
- **Check:** `kostur check lib/collection.lib`
- **A way to send** that has a driver of its own is a `Channel`. The task imports the library and writes `Send` with the name of the channel:

```lib
Library letter

Channel  letter
  to       text
  body     text
Native   send with letter
```

| Parameter type | What does the caller write? |
|---|---|
| `column` | the name of an existing column |
| `new column` | the name of the column to be added |
| `text`, `number`, `date`, `yes/no` | a constant; in a `Native` step an expression is also possible |
| `pattern` | the raw pattern in quotes; `\` and `{}` stay as they are |

A step that makes a table and a column for itself; the task gets only `percent`:

```lib
Library share

Step     Share
  amount   column
  group    column
  percent  new column
Do
  Call it  rows
  Total    amount by group as sum
  Call it  totals
  Open     rows
  Match    with totals by group
  Add      percent: amount / sum * 100
```

A library can import another library. For example, to hide regex behind a meaningful name:

```lib
Library fatura

Import   regex

Step     InvoiceNumber
  text     column
  number   new column
Do
  Extract
    from     text
    pattern  "F-\d{3}"
    into     number
```

Larger libraries at work are in [samples/en/company/](../../samples/en/company/README.md): `share.lib` is used by five tasks, and `closing.lib` is built on `balance.lib`.
In `samples/en/office/`, `delay.lib` has a `date` parameter and `stock.lib` a `yes/no` parameter.

## Native: connecting to Python

Work that the language cannot do is connected to an installed Python driver:

| Written | What does the driver do? | Example |
|---|---|---|
| `Native read with x, write with x` (under `File`) | turns the file into raw rows, writes the table | excel, csv |
| `Native send with x` | sends every row outside | e-mail, SMS |
| `Native calculate with x, gives text` | calculates one value for every row | mask, regex |

A file type of your own needs only these lines; here text files are read and written like CSV files:

```lib
Library text-files

File     .txt
Native   read with csv, write with csv
```

A `.lib` file cannot contain Python code; it only writes the name of the installed driver. A driver has full access to the computer; install only
drivers you trust. Permission, approval, `once per` and the history are in the core; a new `send` step gets them ready-made.
