# Koştur Language Specification

Version: **0.1 (draft)** · Date: 2026-12-31

This document is normative. The parser, checker, engine and tests follow it. If another document disagrees with it, this one wins. If the implementation has to deviate, change this document first.

**Conventions:** an *error* (`K...`) stops the task. A *warning* (`U...`) or *notice* (`B...`) does not.
"Implementation-defined" leaves the choice to the implementer. User-facing messages are in English.

Contents: 0 Layers · 1 Source text · 2 Lines and sections · 3 Names, strings, literals · 4 Grammar · 5 AST ·
6 Values and types · 7 Reading tables · 8 Conditions · 9 Expressions and templates · 10 Checking · 11 Verbs ·
12 Execution and effects · 13 Send steps · 14 Commands · 15 Diagnostic codes · 16 Libraries · 17 Conformance tests ·
18 Standard libraries

---

## 0. Layers

| Layer | Contains | Written in |
|---|---|---|
| Core | grammar, types, conditions, expressions, table verbs, permissions, approval, `once per`, `Import` | Python |
| Library | new step words (`Step`) and file types (`File`) | this language, `.lib` files |
| Driver | the lowest-level work the language cannot express (`Native`) | Python |

- The core does **not** know Excel, CSV or e-mail. They are standard libraries (section 18). Those that bring
  a step or a format need `Import`; those that bring only file types do not (16.2).
- The core never touches the file system, network, clock or terminal directly; it receives them through an
  **environment** object. It uses no threads and no subprocesses. The same core can therefore run on the command line, in
  tests, and on WebAssembly (Python in the browser); only the environment and the drivers change.

## 1. Source text

1. Files are UTF-8; a leading BOM is skipped. An undecodable file is K101.
2. Lines end with LF or CRLF. Line numbers start at 1.
3. Text is first normalised to Unicode NFC. Table headers, cell texts and file names are also normalised to NFC before
   any comparison. (On macOS, `ö` in a file name may be two characters.)
4. *Whitespace* is space and tab. Outside quotes and brackets, a run of whitespace counts as one space, and trailing
   whitespace is dropped.
5. Language words are case-sensitive: `Keep` is valid, `keep` is not.

## 2. Lines and sections

This section covers task files (`.task`). For library files (`.lib`) see section 16.

Each line is of the first kind that matches:

| Kind | Definition |
|---|---|
| blank | whitespace only |
| comment | first non-whitespace character is `#` |
| title | the first line that is neither blank nor a comment |
| section | a section word at column 0, followed by whitespace or end of line |
| case | inside `Do`, indented, starts with `"`, a digit or `-` and a digit |
| field | inside `Do`, indented, starts with a lowercase letter |
| step | inside `Do`, indented |
| other | error K104 |

- If the title line starts with a section word, the title is missing (K102).
- Section words: `Import`, `When`, `Use`, `Do`, `Ask me`, `Send without asking`, in this order (K103). Each appears at
  most once (K103). `Do` is required and has at least one step (K105).
- `Library`, `Step`, `File`, `Channel`, `Format` and `Native` are only valid in `.lib` files; in a task they are K202.
- Nothing else is written on the `Do` line. The other sections have their content on the same line, and it cannot be empty (K104).
- A `When` line that does not follow the grammar is K113; the message lists the four forms: `every day at 09:00`, `every weekday at 09:00`,
  `every Monday at 09:00`, `every month on day 1 at 09:00`. `weekday` is Monday to Friday. Day names are compared folded. The hour is 0-23 with one
  or two digits, the minute always two digits. Days 29-31 are K113, because some months would be skipped.
- A `Use` line that ends with a comma goes on in the next line that is neither blank nor a comment; that line is indented and may end with a comma too.
  A comma with nothing after it is K104. No other section goes on in the next line.
- The amount of indentation is irrelevant; only its presence matters.
- A case line belongs to a `Choose` step, a field line to `Summarize` or to a step word that is not a core verb. Only blank lines, comments and
  lines of the same kind may come between. An orphan line is K104; if it is a verb written in lowercase (`keep`), the
  correct spelling is suggested. Under `Choose` a line such as `paid when ...` is K203, and the quotes are shown.

## 3. Names, strings, literals

### 3.1 Opaque regions

`"..."` and `[...]` are opaque: keywords and symbols are never searched for inside them. An unclosed region is K106.
A square bracket opens a region only at the start of a name.

### 3.2 Names

Column names, file names and given names share one form:

- **Bare name:** text without reserved words or symbols. `Son Ödeme`, `E-posta`, `rapor.xlsx`.
- **Bracketed name:** `[Paid by]`. May contain anything except `]`. Leading and trailing whitespace is dropped.

These cannot appear in a bare name as whole words:
`is or and by to when otherwise with over under before after contains every in at as per from until`.
Nor can these symbols: `, : " [ ] { }`. In conditions and expressions also `( )`, in expressions also `+ - * /` surrounded by whitespace.
Such a name is written in brackets, `[Check in]`; the message of K107 shows that spelling.

- A name cannot be empty (K107). Names match exactly and case-sensitively.
- A **file name** ends with `.` and 1-5 ASCII letters or digits. Any other name is a *given name* and cannot contain `.` (K107).
  The extension must be one of a standard library (`.xlsx`, `.csv`) or of an imported library, else K401 with the known ones in the
  message (extensions are case-insensitive).
- A **step word** has the form `[A-Z][A-Za-z]*`; **field and library names** `[a-z][a-z0-9-]*`.
- File paths are relative to the task file's folder. Subfolders use `/`. Absolute paths and `..` are errors (K402).

### 3.3 Strings

```
string = '"' { any character except '"' | '""' } '"'
```

- `""` is a quote, `\n` a newline, `\\` a backslash. Any other `\x` is K108.
- Strings in `Add`, `Choose` and send fields are **templates** (9.2). Strings in conditions are plain; `{` is not special there.

### 3.4 Literals

An unquoted value is tried in this order:

| Order | Form (must match entirely) | Type |
|---|---|---|
| 1 | `yes`, `evet`, `no`, `hayır` (folded comparison, 6.3) | Bool |
| 2 | `today`, `<n> days ago` with integer n ≥ 0, `last day of last month`, or `last day of this month` | Date |
| 3 | `D.M.YYYY` (1-2 digit day and month) or `YYYY-MM-DD` | Date |
| 4 | `-?(0\|[1-9][0-9]*)(\.[0-9]+)?` | Number |
| 5 | `-?[0-9.]*,[0-9]+` or `-?[0-9]{1,3}(\.[0-9]{3}){2,}` | error K109 (Turkish number format) |
| 6 | anything else | Text |

- Text that fits form 3 but is not a calendar date (`31.02.2026`) is K110. So is `<n> days ago` with n above 100000.
- With `today` = D, `last day of last month` is the day before day 1 of the month of D, and `last day of this month` the last day of the month of D, also if it is still to come.
  Where `today` can be written, they can. Words that look like such a day but are none, such as `last day of next month`, `first day of last month` and `end of last month`, are K203,
  and the message lists the forms; in quotes they are a text, in brackets a column.
- A number with exactly three decimals (`1.250`) is accepted and means 1.25; warning U03 is given.
- A digit string with a leading zero (`001`) does not match 4 and is Text.
- A quoted value is always Text. An empty string `""` in a condition is an error; `is empty` is suggested (K111).
- Every literal also keeps its raw text (needed in 8.4).

### 3.5 Periods

A period is written only after `in`, in a condition. It is a run of whole days, and both ends belong to it. With `today` = D:

| Written | First day | Last day |
|---|---|---|
| `last week` | Monday of the week before the week of D | the Sunday after it |
| `last month` | day 1 of the month before the month of D | last day of that month |
| `last year` | 1 January of the year before | 31 December of the year before |
| `this month` | day 1 of the month of D | last day of the month of D, also if it is still to come |
| `last <n> days` | D - (n - 1) | D |
| `next <n> days` | D | D + (n - 1) |

- A week starts on Monday. `last <n> days` and `next <n> days` are n days and both include today; n is 1 or more, else K203, and at most 100000, else K110.
- Anything else after `in` is K203, and the message lists the forms.

## 4. Grammar

EBNF: `[ ]` optional, `{ }` zero or more, `|` alternative. Words are separated by at least one whitespace.

```ebnf
task          = title-line , [ import ] , [ when ] , [ use ] , do , [ ask-me ] , [ unasked ] ;
import        = "Import" , library-name , { "," , library-name } ;
when          = "When" , "every" , ( "day" | "weekday" | day-name | "month" , "on" , "day" , day ) , "at" , time ;
day-name      = "Monday" | "Tuesday" | "Wednesday" | "Thursday" | "Friday" | "Saturday" | "Sunday" ;
day           = 1 .. 28 ;
time          = hour , ":" , minute ;
use           = "Use" , resource , { "," , resource } ;
resource      = step-word | "Send" , channel | file , [ "as" , ( "input" | "output" , [ "replacing old" ] ) ] | every-file , [ "as" , "input" ] ;
every-file    = "every" , "." , extension , "in" , folder ;
do            = "Do" , step , { step } ;
ask-me        = "Ask me" , "before" , effect , { "," , effect } ;
effect        = step-word | "Send" , channel | "Save" ;
unasked       = "Send without asking" , ( channel | step-word ) , { "," , ( channel | step-word ) } , "," , "at most" , positive-integer ;

step          = open | call | match | keep | pick | remove | fill | add | choose
              | sort | total | average | count | summarize | join | show | save | only | send | draft | word ;

open          = "Open" , ( ( file , { "," , file } | every-file ) , [ "," , "file name as" , new-column ] | given-name ) ;
call          = "Call" , "it" , given-name ;
match         = "Match" , "with" , table , "by" , column ;
keep          = "Keep" , condition ;
pick          = "Keep" , ( [ positive-integer ] , ( "highest" | "lowest" | "latest" | "earliest" ) , column , [ "per" , columns ]
                         | "first" , "per" , columns ) ;
remove        = "Remove" , condition ;
fill          = "Fill" , column , "with" , ( string | literal ) ;
add           = "Add" , column , ":" , ( string | expression , [ "," , "rounded to" , places ] ) ;
places        = 0 .. 6 ;
choose        = "Choose" , column , { case } , default ;
case          = ( string | number ) , "when" , condition ;            (* number: form 4 of 3.4 *)
default       = ( string | number ) , "otherwise" ;
sort          = "Sort" , "by" , column , [ "," , "highest first" ] ;
total         = "Total" , column , [ "by" , columns ] , "as" , column ;
average       = "Average" , column , [ "by" , columns ] , "as" , column ;
count         = "Count" , [ "by" , columns ] , "as" , column ;
summarize     = "Summarize" , [ "by" , columns ] , summary , { summary } ;
summary       = ( ( "total" | "average" | "highest" | "lowest" | "latest" | "earliest" ) , column | "count" ) , "as" , column ;
join          = "Join" , column , "by" , columns ;
show          = "Show" ;
save          = "Save" , "as" , file ;
only          = "Only" , columns ;
send          = "Send" , channel , repeat , { field } , [ if-empty ] ;
draft         = "Draft" , channel , [ "as" , file ] , { field } , [ if-empty ] ;
if-empty      = "if empty" , ( "skip and tell me" | "stop" ) ;             (* a line of its own, like a field *)
word          = step-word , [ repeat ] , { field } ;
repeat        = "once per" , column , [ interval ] | "every time" ;
field         = field-name , ( string | expression ) ;
interval      = "every" , positive-integer , "days" ;

condition     = operand , ( { "and" , operand } | { "or" , operand } ) ;
operand       = comparison | "(" , condition , ")" ;
comparison    = column , ( "is empty" | "is not empty" | ( "is" | "is not" ) , ( literal | bracketed-name )
                         | order , ( literal | column ) | "contains" , literal | list-operator , literal , { "," , literal }
                         | "in" , period ) ;
order         = "over" | "under" | "at least" | "at most" | "before" | "after" | "from" | "until" ;
period        = "last" , ( "week" | "month" | "year" ) | "this" , "month" | ( "last" | "next" ) , positive-integer , "days" ;
list-operator = "is any of" | "is none of" ;

expression    = term , { ( "+" | "-" ) , term } ;
term          = factor , { ( "*" | "/" ) , factor } ;
factor        = literal | column | "(" , expression , ")" | ( "month of" | "year of" ) , column | days ;
days          = integer , "days" ;

table         = file | given-name ;
columns       = column , { "," , column } ;
```

### 4.1 Disambiguation

1. If the first word of a step is not a core verb, the line is parsed as `word`; the checker decides whether it is defined.
   A line that does not fit its core verb's pattern is K203, and the message shows the correct pattern. An undefined word gets
   only K201, never a pattern error. If a standard library defines the word, the `Import` line is suggested; if the word
   is the name of a channel (`Email`), `Draft email` and `Send email` are.
   `Send` and `Draft` are always followed by a channel, in lowercase ASCII letters (K203); `Send` or `Draft` and the channel together are the word of the step.
   After `Draft <channel>` only `as <file>` may follow: `once per` and `every time` there are K203, because a draft counts as sent to nobody.
2. Separator words are searched for outside opaque regions, as whole words, at their **leftmost** occurrence.
3. In a condition `(` and `)` are symbols everywhere, and the whole words `and` and `or` separate its parts. In each part the leftmost operator
   (`is`, `over`, `under`, `at least`, `at most`, `before`, `after`, `contains`, `in`, `from`, `until`) separates the column from the value.
   `and` and `or` next to each other without parentheses are K114, and the message shows both ways to write the line: `a or b and c` is either
   `(a or b) and c` or `a or (b and c)`. Parentheses may be nested up to 100 deep.
4. After `is`, the rest is tried in order: exactly `not empty`, exactly `empty`, `any of <values>`, `none of <values>`, `not <value>`, `<value>`.
   So `ad is empty shop` compares with the value "empty shop".
5. A missing value, or anything next to a quoted string, is K203. An unquoted value containing a comma that is not K109, a parenthesis, or
   one of the operators of rule 3, is K112 (quotes are suggested). A part after `and` or `or` without an operator is K112 too:
   for `şehir is Aydın or İzmir` the message suggests `şehir is any of Aydın, İzmir` and the quotes.
   After an `order` word, what fits none of the forms 1-5 of 3.4 is a column: `Ödenen under Tutar`. After `is` and `is not` only a bracketed name
   is a column: `Teslim Şehri is [Fatura Şehri]`. `contains` and the lists take no column (K203).
   If `in`, `from` or `until` is the leftmost operator, no period or value follows it, and another operator stands later in the part, the word belongs
   to a name: `Check in is x` is K107 and the message shows `[Check in]`.
   In the list of `is any of` and `is none of` a comma between two digits without a space is K109: `is any of 1250,50` may be one number or two.
6. In expressions `(` and `)` are symbols everywhere, `+ - * /` only when surrounded by whitespace. The whole text between symbols is
   one operand: a literal if it matches forms 1-5 of 3.4, `<n> days`, `month of <column>` or `year of <column>`, otherwise a column (8.3 if it is both).
   `[2026]` is always a column.
   A quoted string inside an expression is K203. On a field line the first word is the field name and the rest is the value; a
   field name may be a reserved word (`to`).
7. A `Keep` line without an operator of rule 3 that begins with `highest`, `lowest`, `latest`, `earliest` or `first`, or with a whole number and one of
   them, is `pick`. So `Keep highest is yes` is a condition on a column `highest`. `by` instead of `per`, the number after the word, and the words
   `newest`, `oldest`, `largest`, `biggest`, `smallest` and `top` are K203, and the message shows the right line. After `Remove` a `pick` is K203.
8. There is no unary minus; `-5` is a literal, and `-Tutar` is written `0 - Tutar`.
9. `, rounded to <n>` is searched for only at the end of an `Add` line, outside opaque regions. Another number than 0 to 6, other words (`rounded 2`, `round to 2`,
   `rounded to 2 places`), a missing comma and a string before it are K203, and the message shows the line to write. In any other step, and in a field, it is
   K203 too: the rounding is written in `Add`. A column with such a name is written in brackets.

## 5. AST

The parser builds this tree from text alone. It opens no files and does not check whether columns exist.
Every node carries its source file and line number.

```
Task(title, imports: [name], when: When?, uses: [Resource], steps: [Step], approvals: [name])
When(days: day | weekday | monday .. sunday | month, day: int?, hour: int, minute: int)
Resource(kind: file | step, name)

Open(source: TableRef)          Call(name)
Match(source: TableRef, key)    Keep(condition)        Remove(condition)
Pick(count: int, which: highest | lowest | latest | earliest | first, column: column?, groups)
Fill(column, value: Literal)    Add(name, value: Expr, places: int?)
Choose(name, cases: [(Template | Literal, Condition)], default: Template | Literal)
Sort(column, descending: bool)
Total(column, groups, name)     Average(column, groups, name)     Count(groups, name)
Summarize(groups, lines: [Summary(what, column: column?, name)])
Join(column, groups)
Show()                          Save(file)             Only(columns)
Word(name, args: [Arg], once_per: column?, every_days: int?, every_time: bool, file: file?, if_empty: skip | stop?)     file: only of `Draft ... as`
Invalid()

Library(name, imports, steps: [StepDef], files: [FileDef], format: FormatDef?)
StepDef(name, params: [(name, type)], body: [Step] | Native(job, driver, result: type?))
FileDef(extension, reader: driver?, writer: driver?)
FormatDef(decimal, thousands, date, yes, no)

TableRef(kind: file | name, name)
Arg(name, value: Expr | Quoted(raw), raw)
Condition = Comparison | Joined(word: and | or, parts: [Condition])          at least two parts
Comparison(column, operator, values: [Literal | Field])                    none for is empty, several for a list-operator, a period for in
Expr = Template(parts: [text | Field(column)]) | BinOp(op, left, right) | Field(column) | Literal(type, value, raw)
       | DatePart(unit: month | year, column) | Days(count, raw)
```

A quoted field value stays `Quoted`, because only the parameter type (16.4) says whether it is a template, plain text or a pattern; its K108
errors are reported when the word is bound to its definition. Names remember whether they were written in brackets (needed in 16.5).

Operators associate to the left: `a - b - c` = `(a - b) - c`. Parentheses have no node of their own.

The parser does not stop at an error: it skips the bad line and continues. At most one syntax error is reported per line.
A skipped step is replaced by an `Invalid` node.

## 6. Values and types

### 6.1 Types

| Type | Content |
|---|---|
| Number | decimal; 28 significant digits, round half to even. Binary floating point is not used |
| Date | calendar day without time |
| Bool | yes / no |
| Text | at least one character, NFC, leading and trailing whitespace removed |
| Empty | a single value; empty text is Empty too |

`today` is taken once, in local time, when the command starts, and is fixed for the whole run. Tests can supply it.

### 6.2 Column types

A column's type is the type of its non-empty cells. If all are empty it is `empty`; with more than one type it is `mixed`.
`unknown` is used only by the checker after an error (10.3).

**Code column rule:** if a column contains only Numbers and digit-string Texts (such as `001`, 7.3), and at least one digit string,
the whole column becomes Text; Number cells return to their raw spelling (canonical text, 6.4, for numeric cells). So
`001, 002, 123` is Text, not mixed.

### 6.3 Folding

`fold(s)`: maps `İ`, `I`, `ı` to `i`, then lowercases. `is`, `is not` and `contains` fold both sides when comparing Text, and so does the sending history (13.3): `a@x.com` and `A@X.com` are one key.
Grouping and `Match` do not fold.

### 6.4 Rendering

Rendering follows the `Format` in effect (16.9). The examples use `tr`, which also applies when no `Format` is imported.

| Type | On screen, in templates and in `contains` | Canonical text (keys and CSV) |
|---|---|---|
| Number | with thousands separator, 2 places (half up); no decimals if whole: `12.500,50`, `700` | full precision, no thousands separator: `12500,5` |
| Date | `31.12.2026` | same |
| Bool | `evet`, `hayır` | same |
| Text | itself | same |
| Empty | empty text | empty text |

Whether a number is whole is decided after rounding: 4.999 is shown as `5`. `-0` is written `0`.

## 7. Reading tables

### 7.1 From source to grid

- The `File` definition for the extension is looked up (16.2; else K401) and its `read` driver is called.
- The driver returns a raw **grid**: the real row number and the list of cells. A raw cell is empty, text, number, bool, date or
  time. Finding the header and converting cells (7.2, 7.3) is format-independent and belongs to the core.
- A missing file is K403 (checked by the core). If the driver cannot read the file it reports K404 or a more specific 4xx code.

### 7.2 Header

1. Completely empty rows are dropped. If no row is left: K405.
2. Among the first 10 remaining rows, those whose non-empty cells are all raw text are candidates. The candidate with the most
   non-empty cells is the header; on a tie, the uppermost. With no candidate: K405.
3. Rows above the header are dropped, rows below are data. Having no data rows is not an error.
4. Header text is normalised to NFC; line breaks and whitespace runs become one space; leading and trailing whitespace is dropped.
5. A repeated header is K406. A column without a header is not read; if it holds data, notice B07 is given.
6. A column whose header contains `]`, `{` or `}` cannot be referenced from a task.

### 7.3 Cell conversion

- A bool cell is Bool. A date cell is Date; its time part is dropped. A time-only cell is Text `HH:MM`.
- A numeric cell is rounded to 15 significant digits and becomes Number.
- A text cell (in CSV every cell is text) is normalised to NFC, trimmed, and tried in this order:

`T` and `D` are the thousands and decimal separators of the `Format` in effect (16.9).

| Order | Form (must match entirely) | Result |
|---|---|---|
| 1 | empty | Empty |
| 2 | `yes`, `no`, or the `yes` and `no` words of the `Format` (folded) | Bool |
| 3 | valid date in the order and separator of the `Format` (1-2 digit day and month), or `YYYY-MM-DD` | Date |
| 4 | `0[0-9]+`, or more than 15 digits | Text (digit string) |
| 5 | `-?[1-9][0-9]{0,2}(T[0-9]{3})+(D[0-9]+)?`, unless `T` is empty | Number |
| 6 | `-?[0-9]+(D[0-9]+)?` | Number |
| 7 | `-?[0-9]+\.[0-9]+` | Number; decimal dot |
| 8 | anything else | Text |

So with `tr`, `1.250` is one thousand two hundred and fifty, while `0.250` and `1.25` are decimals. Literals in a task file follow a different rule
(3.4): there the dot is always the decimal point, whatever the `Format`, so a task means the same everywhere.

### 7.4 Row identity

Every row carries the file it came from and the set of its real row numbers there. Filtering and sorting keep the identity, `Total`,
`Average`, `Count`, `Summarize` and `Join` merge the identities of a group (none for the one row of a table without rows), `Match` keeps the left row's identity.
Error messages and `debug --watch` use it. A task reaches only the name of the file, with `file name as` (7.5).

### 7.5 Several files as one table

`Open izmir.xlsx, ankara.csv` reads several files as one table.

- Each file goes through 7.1 and 7.2 on its own, so the header may be in another row and the file of another type.
- The rows stand one below the other, in the order in which the files are written; within a file in their own order.
- The column names of every file must be the same as those of the first one; otherwise K409, whose message lists for each file what is missing
  and what is extra. The order of the columns may differ; the table has that of the first file.
- The cells of all files together decide the type of a column (6.2), so a column of digit strings in one file makes it one in the others too.
  In the message of K304 the examples name their file.
- The same file twice in one `Open` is K317; two `Open`s may read the same file.
- `, file name as <new-column>` comes last and adds a Text column at the end: the name of the file of each row, without folder and extension
  (`branches/izmir.xlsx` gives `izmir`). It works with one file too. An existing column is K307. If two files give the same value: B12.
- Every row keeps its own file and row number (7.4), so each message names the right file.

### 7.6 Every file of a folder

`Open every .xlsx in branches` reads all files of one type in a folder as one table, by the rules of 7.5.

- The folder is below the folder of the task (K402 otherwise, also for a name that ends with `/`). If it does not exist, or holds no file of that type: K403.
- Files whose names begin with `~$` (Excel writes them while a file is open) or with `.`, files of other types and folders inside, such as `old`, are not read.
  The extension is compared without regard to case.
- The files are read in the order of their names, by the rule of `Sort` for texts (11.7). The folder is looked at once per run.
- The notice B13 lists the files that were opened, in every command that computes; `explain` lists them in the sentence of the step.
- In `Use` it is written the same way, `every .xlsx in branches`, with `as input` or without a role; `as output` is K203. It permits reading every file it stands for,
  also by its own name, and never writing. Files that are named one by one in `Use` do not permit `Open every`, because tomorrow there may be another one.
- A `Save` whose file the same `Open every` would read in the next run is K312.

Names of files and folders are compared in NFC: a name on the disk in the other Unicode form, with a letter and its sign apart, is the same file.

## 8. Conditions

### 8.1 Operators

| Operator | Allowed column type | Literal type | True when |
|---|---|---|---|
| `is` | all but mixed | same as column | equal |
| `is not` | all but mixed | same as column | not equal, **or the cell is Empty** |
| `is any of` | all but mixed | each the same as column | `is` holds for at least one value |
| `is none of` | all but mixed | each the same as column | `is` holds for no value, **or the cell is Empty** |
| `over`, `under` | Number | Number | `>`, `<` |
| `at least`, `at most` | Number | Number | `>=`, `<=` |
| `before`, `after` | Date | Date | `<`, `>` |
| `from`, `until` | Date | Date | `>=`, `<=` |
| `in` | Date | period (3.5) | the day is in the period |
| `contains` | all | any | the folded rendering contains the literal's folded raw text |
| `is empty`, `is not empty` | all | none | the cell is Empty, is not Empty |

- An Empty cell makes every comparison false except `is empty`, `is not <literal>` and `is none of <literals>`.
- A column of type `empty` may be used with every operator without a type error.
- `or` is true if at least one part is true, `and` if every part is true. The types of all parts are checked.
- An `or` that every row meets is K314. Only the parts that compare the same column with `is`, `is not`, `is any of`, `is none of`, `is empty` or
  `is not empty` are looked at: `Şehir is not Aydın or Şehir is not İzmir` is true for every city. The message suggests `Şehir is none of Aydın, İzmir`.
- A wrong type is K303, a mixed column K304. The K304 message shows one example row per type.

### 8.2 Comparing two columns

- Both cells are of the same row. The types of the columns must be the same, and Number or Date where 8.1 asks for it; otherwise K303, which names both types.
- If one of the two cells is Empty, the comparison is false, except `is not`, which is true. Two Empty cells are not equal either.
- Text is folded as in 6.3.

### 8.3 A word that is a value and a column

An unquoted literal in a condition, also in a list and after `contains`, and an unquoted literal in an expression, is K315 if the table has a column
with exactly that name: `Add kopya: No` in a table with a column `No`. The program does not guess; the message shows the spelling of the column, `[No]`
(or says that no column can be written there: in a list and after `contains`), and
another spelling of the value: quotes for a text, or the same value written differently (`hayır`, `2026.0`). A value given to a parameter of a library step is
not looked at.

### 8.4 Unquoted literal on a Text column

If the column is Text, the type of an unquoted literal is ignored and its raw text is used.
`Müşteri Kodu is 123` compares a Text column with "123". There is no reverse: `"123"` on a Number column is K303.

### 8.5 Rows that an empty cell decided about

A comparison on an Empty cell, except `is empty` and `is not empty`, is *in doubt*: another value in the cell could have made it true or false.
An empty cell *decided* about a row if the condition gives one result with every comparison in doubt true and another with every one of them false.
`Ödendi is no or Ödendi is empty` and `Ödendi is no and Ödendi is not empty` leave no doubt, because the task itself says what happens to the empty ones.

- `Keep` and `Remove` give B08 for the rows an empty cell decided about, one notice for the rows that stayed and one for those that left. It names the
  columns, the rows and, outside a library, the line with the other answer: `Keep Ödendi is no or Ödendi is empty`. The result does not change.
- `Choose` gives B08 if an empty cell decided about a condition that was looked at for the row, up to and including the one that was true. There is no
  notice about a column for which the true condition itself says `is empty`.
- `Keep highest ...` and its relatives (11.16) give B08 for the rows without a value or a group.
- `Add` and `Choose` give B09 for the rows where a calculation, `month of`, `year of` or a text with `{ }` is Empty because a column in it is Empty.
- `Total`, `Average` (11.8) and the lines of `Summarize` (11.17) give B11 for the rows whose cell is Empty.
- A notice names the first 5 rows with file and row number, and how many more there are.

## 9. Expressions and templates

### 9.1 Expressions

| Left | Operator | Right | Result |
|---|---|---|---|
| Number | `+ - * /` | Number | Number |
| Date | `-` | Date | Number (days; positive if left is later) |
| Date | `+ -` | `<n> days` | Date |
| `empty` | any | any | `empty` |

- Any other combination is K305; a mixed column is K304.
- If an operand is Empty, the result is Empty. This takes precedence over division by zero.
- Division by zero is K501 and names the source row.
- A single column or literal is also an expression: `Add kopya: Tutar`.
- `<n> days` is a whole number n ≥ 0 and the word `days`; above 100000 it is K110. It stands only to the right of `+` or `-` after a date. A date and a
  number without the word are K305, and the message shows the line with `days`; `1 day`, `2 weeks` and the like are K203 if there is no such column.
  A result outside the years 1-9999 is K110 and names the source row.
- `month of <column>` gives the year and the month as Text, `2027-03`, and `year of <column>` the year as Text, `2027`, so text order is calendar order and
  the year is shown without a thousands separator. The column must be a Date (K303). An Empty cell gives Empty.
- `, rounded to <n>` after the expression of `Add` rounds the finished result to n places, half up as on the screen (6.4) and away from zero for a negative number:
  `2.345` becomes `2.35` and `-2.345` becomes `-2.35`. The parts of the expression are not rounded. The value itself is rounded, so the later steps and the files get
  the rounded number. Empty stays Empty. The expression must be a Number (K305). Without `rounded to` nothing is rounded.
- If a column is named exactly like one of these forms (`month of birth`, `30 days`), the bare words are K315; `[month of birth]` means the column,
  `month of [birth]` the calculation.

### 9.2 Templates

- `{Name}` is replaced by the rendering (6.4) of the value in that row. Whitespace around the name is dropped; `{[Name]}` is valid too.
- `{{` and `}}` are literal braces. An unclosed or empty `{`, or a lone `}`, is K108.
- If any field is Empty, the result is Empty. The result type is Text.

## 10. Checking

### 10.1 Order

1. Parse. 2. Load libraries (16.2). 3. Section and permission rules. 4. Read source files. 5. Schema, step by step.

All stages run, and everything found is listed in line order, then code order. With at least one error `try`, `debug` and
`run` do not start. Checking only reads.

### 10.2 Section and permission rules

| Rule | Code |
|---|---|
| The first step must be `Open`. A library step works on a table that is open already, so it cannot be the first | K204 |
| Every file used must be in `Use` | K310 |
| Every send step used (`Native send`) must be in `Use`, a channel as `Send <channel>` | K310 |
| Every send step used needs `Ask me before <step>`, or its channel on the line `Send without asking` (12.6) | K311 |
| A send step is on both lines | K319 |
| `every time` in a step that is on the line `Send without asking`; `once per <column> every 1 days` is suggested | U02 |
| `Draft <channel>` in `Use` or `Ask me`: a draft sends nothing, so it needs neither; only the file of `Draft ... as` is in `Use` (K310) | K203 |
| `When` and a `Draft` without a file: nobody would see the drafts | K318 |
| A file `as input` cannot be a `Save` target, a file `as output` cannot be read with `Open` or `Match`, and a file has one role | K316 |
| A `Save` target cannot be a file the task reads with `Open` or `Match` (regardless of order), nor one that its `Open every` would read next time | K312 |
| Two `Save` steps cannot share a target | K313 |
| Two send steps cannot have the same identity (13.3) | K309 |
| `if empty` under a step that is neither a `Send` nor a `Draft` (13.2) | K203 |
| A name in `Use`, `Ask me` or `Send without asking` is never used; an imported library is never used | U01 |
| `When every month`, and a `Keep` with `in last <n> days`, n from 28 to 31; `in last month` is suggested | U04 |
| `When every weekday`, and a `Keep` with `is today`; `When every day` and `in last 3 days` are suggested | U04 |
| A send step starts without a history, and the history holds the same step under an older name (13.3) | U05 |

The file of `Draft ... as` is a `Save` target in these rules.

These rules apply **after** `Step` bodies are expanded: a step that a library sends with must be named in the task's own `Use` line and in its `Ask me`
or `Send without asking`. A library cannot grant permission, and it names no file at all (16.5).

The role of a file in `Use` is optional: none, some or all files may have one. `as input` says that the file is only read, `as output` that it is only written.
A file without a role may be either. `as output` is also the permission to write without a question (12.2), and says what becomes of an older file (12.3).

Files are compared by absolute path with symbolic links resolved. On a case-insensitive file system `Rapor.xlsx` and `rapor.xlsx` are the same file.

### 10.3 Schema

A schema is an ordered list of (column, type). Each verb checks its input schema and yields an output schema (section 11).

- A missing column is K301. The message suggests a similar name, if any, and lists the existing columns. If the header exists but needs
  brackets (`Tutar (TL)`), the bracketed spelling is suggested.
- After an `Invalid` node, or a step whose schema cannot be determined, the schema is `unknown`. Column and type errors are then
  suppressed. An `Open` with a known schema restores normal checking.
- If the expression in `Add` or `Choose` is wrong, the column is still added, with type `unknown`.
- A column of type `unknown` is accepted everywhere.
- Types are not recomputed after filtering: a `mixed` column stays mixed even if `Keep` would have cleaned it.

## 11. Verbs

Notation: `S` input schema, `T` input table.

### 11.1 Open

- **Check:** a given name must have been defined by an earlier `Call` (K302). For files, section 7; for several files, 7.5; for `every`, 7.6.
- **Schema:** that of the source. **Result:** the source table; `T` is dropped. The file type is determined by the `File` definition.
- A file is read once per run; every `Open` sees the same content.

### 11.2 Call

- **Check:** the name is given for the first time in the task (K306). **Schema and result:** `S`, `T`; the name is bound to `T`.

### 11.3 Match

`R` is the other table, `k` the key.

- **Check:** `k` is in both schemas (K301). The types must be equal, or one Number and the other Text; otherwise K303. Mixed is K304.
- **Schema:** `S` + the columns of `R` not in `S`, in `R`'s order. For other columns present on both sides `S` wins and B03 is given.
- **Result:** each row of `T` once, in the same order. If `R` has a row with an equal key its values are added, otherwise Empty and B02.
- B02 comes once for the step: `No match in <table> for <m> of <n> rows: <values>`. `m` counts every row that found nothing, `n` the rows of `T`. Each value is named once, in the order of
  the rows; an Empty key is named with its row. Up to three values are all named. With more, the first three are, and ` and <k> more` says how many others there are.
- Equality is exact. If one side is Number and the other Text, both are compared by canonical text.
- An Empty key matches nothing. A non-empty key occurring twice in `R` is K502.

### 11.4 Keep, Remove

- **Check:** section 8. **Schema:** `S`. **Result:** `Keep` leaves rows where the condition is true, `Remove` where it is false, in order.
- B08 for the rows that an empty cell decided about (8.5).

### 11.5 Add

- **Check:** the name is not in `S` (K307); expression per section 9. **Schema:** `S` + (name, type of the expression). **Result:** the value for each row; B09 (8.5).

### 11.6 Choose

- **Check:** the name is not in `S` (K307); each condition per section 8, each string per 9.2. `otherwise` missing, not last or repeated is K205.
  The values are all strings or all numbers; a mixture is K303. A column cannot stand as a value.
- **Schema:** `S` + (name, Text), or (name, Number) for numbers. **Result:** the value of the first true case from the top, else the default; B08 and B09 (8.5).

### 11.7 Sort

- **Check:** the column exists and is not mixed (K304). **Schema:** `S`.
- **Result:** stable sort; equal rows keep their input order in both directions. Empty is last in both directions.
- Number and Date use natural order, `hayır` < `evet`. Text is sorted case-insensitively by the Turkish alphabet:
  `a b c ç d e f g ğ h ı i j k l m n o ö p q r s ş t u ü v w x y z`. Here `I` lowercases to `ı` and `İ` to `i`.
  Digits come before letters; other characters come first, in Unicode order.

### 11.8 Total, Average

`Total <column> by <column>, ... as <new-column>`, `Average ...` in the same way. Without `by` the whole table is one group.

- **Check:** the column is Number or `empty` (K303, K304). It cannot be among the groups, and groups cannot repeat (K308).
  The new name cannot be among the groups (K308); it may be the name of the column itself or of any other column, because those are gone after the step.
- A line without `as`, or with nothing after it, is K203, and the message shows the complete line: `Total Tutar by Müşteri as Tutar`. So is a `by` after `as`.
- **Schema:** the groups in written order + (new name, Number).
- **Result:** one row per distinct group value, in order of first appearance. Without `by` always one row, also for a table without rows.
- Empty cells are left out: B11 names their rows (8.5). `Total` of a group without any number is 0, `Average` is Empty.
  `Average` is the total divided by the number of cells that are not Empty.
- Group equality is exact in type and value. Empty forms its own group.

### 11.9 Count

`Count by <column>, ... as <new-column>`. Without `by` the whole table is one group.

- **Check:** the groups exist and do not repeat, and the new name is not among them (K308). A missing name is K203 as in 11.8: `Count by Şehir as count`.
- **Schema:** groups + (new name, Number).
- **Result:** the number of rows per group, whether their cells are Empty or not. Without `by` always one row; 0 for a table without rows.

### 11.10 Show

- **Schema and result:** `S`, `T`. Prints the table. Not an effect, needs no approval. The row limit is implementation-defined, but the number of hidden rows is printed.

### 11.11 Save

- **Check:** 10.2; the extension must have a `write` driver (K401). **Schema and result:** `S`, `T`. **Effect:** writes `T` as it is at that point (12.3).

### 11.12 Library step

A `Word` node is bound to the `Step` definition with its name.

- **Check:** the word is defined (K201). Every parameter is given exactly once: extra or repeated is K207, missing K208.
  Values follow 16.4. A `send` step says how often: `once per <column>`, `once per <column> every <n> days` or `every time`. None of them is K203, and the message shows
  the three forms. On any other step they are K203. The `every` number is at least 1 (K203).
- **With a `Do` body:** 16.5. **`Native calculate`:** 16.6. **`Native send`:** section 13.

- **`Send <channel>`** is bound to the `Channel` definition with that name (16.1) and is a send step: section 13.
- **`Draft <channel>`** is bound to the same definition and sends nothing: 13.4.

### 11.13 Only

- **Check:** the columns exist (K301) and do not repeat (K308). **Schema:** just the listed columns, in written order. **Result:** the same rows.
- Later steps cannot access a dropped column. This is how personal data is removed from a file to be shared.

### 11.14 Join

`Join <column> by <column>, ...` collects the values of a group into one text.

- **Check:** the joined column and the groups exist (K301); groups do not repeat and the joined column is not among them (K308).
  A line that does not fit the pattern is K203. A mixed column is allowed.
- **Schema:** the groups in written order + (joined column, Text).
- **Result:** one row per distinct group value, in order of first appearance, as in `Total`. The text holds the values of the group in row order,
  one on each line, separated by a line break (`\n`), with no break at the end. An Empty cell is skipped; if all cells of a group are Empty, the result is Empty.
- Numbers, dates and yes/no are written as in a template: with the `Format` in effect (6.4).
- There is no limit to the number of values. The separator cannot be chosen, and equal values are not removed.

### 11.15 Fill

- **Check:** the column exists and is not mixed (K301, K304). The value is a literal or a string without `{Name}` (K203) and with at least one character
  (K203). Its type must be the type of the column (K303); an unquoted number for a Text column is K303 too, and the quotes are shown.
- **Schema:** `S`; an `empty` column gets the type of the value. **Result:** Empty cells of the column get the value, the others stay. The row identity stays.

### 11.16 Keep highest, lowest, latest, earliest, first

- **Check:** the groups exist and do not repeat, and the compared column is not among them (K301, K308). `highest` and `lowest` need a Number column,
  `latest` and `earliest` a Date column (K303, with the right word); a mixed column is K304. **Schema:** `S`.
- **Result:** whole rows, in the order of the table. Without `per` the whole table is one group; group equality as in 11.8.
  - `highest` and `latest` take the rows with the largest values of each group, `lowest` and `earliest` those with the smallest: `n` rows, or one without
    a number. A group with fewer rows keeps them all.
  - `first` takes the row that is on top of the group at that moment, so a `Sort` before it counts.
- A row whose compared cell or a group cell is Empty is not taken: B08, with the line that leaves such rows out without a notice.
- If a row that is not taken has the same value as the last one taken, the rows higher in the table were taken: B10 names both.

### 11.17 Summarize

`Summarize by <column>, ...` with one indented line for each result: `total`, `average`, `highest`, `lowest`, `latest` or `earliest` with
`<column> as <new-column>`, or `count as <new-column>`. Without `by` the whole table is one group.

- **Check:** the groups as in 11.8. `total` and `average` check their column as in 11.8, `highest`, `lowest`, `latest` and `earliest` as in 11.16. A new name
  cannot be among the groups or on two lines (K308). Every one of these errors has the line of the result, and all lines are checked.
- No line below `Summarize`, another word at the start of a line, a column after `count` and a `by` on such a line are K203.
  A line without `as` is K203 with the complete line: `total Tutar as total Tutar`.
- **Schema:** the groups in written order + the new names in the order of the lines. `latest` and `earliest` give a Date, all others a Number.
- **Result:** one row per distinct group value, in order of first appearance, and always one row without `by`, as in 11.8. Every value is what the verb for it alone
  gives: `total` 11.8, `average` 11.8, `count` 11.9; the others give the cell that 11.16 takes, Empty if the group has no filled cell.
- Empty cells are left out: B11 names their rows, with the line of the result.

## 12. Execution and effects

### 12.1 Two phases

1. **Compute:** all steps run in memory, in order. `Save` and send steps add effects to a queue.
   On an error the queue is discarded; nothing is written.
2. **Effects:** only in `run`, applied in queue order.

`try` and `debug` show the effects without applying them; they read the send history but do not change it.

### 12.2 Approval

- Every effect that asks has its own question, asked immediately before it, below the approval screen (12.5). It names the kind of the effect and the number of records.
  Only `y` or `yes` approves; `list` shows every record and asks again; everything else, also an empty answer, does not approve.
- Sending asks, unless the task has the line `Send without asking` and 12.6 lets the record go. `Save` asks if it is named in `Ask me`, or if the target file already exists and is not `as output`.
- Without a terminal the answer is no. A refused effect is skipped with notice B06; later effects continue.
- A send step with no remaining records does not ask.
- The question of a send step holds the note of the driver's session (16.6), such as server and sender.
- Before the first question, `prepare` is called for every send step that has records. If one fails: K503, and **no** effect is applied.

### 12.3 Save

- The `write` driver makes the whole file first; the core writes it to a temporary path in the same folder and then renames it. No partial file is left behind.
- If the target exists, its role in `Use` decides:

  | In `Use` | The old file |
  |---|---|
  | `<file> as output` | moves to the subfolder `old` next to it: `old/<name> <YYYY.MM.DD>.<ext>`, with the day it was last written |
  | `<file> as output replacing old` | is replaced, no copy is kept |
  | `<file>` | is replaced after the question of 12.2, no copy is kept |

  If that name is taken, the copy is `<name> <YYYY.MM.DD> (2).<ext>`, then `(3)` and so on. An old copy is never written over and never deleted.
- The old file gets its name in `old` first, and then the new file takes its place in one step. So the old result is complete at every moment, under its own name or in `old`.
  If the copy or the writing fails, it is K503, the old file keeps its name, no copy stays in `old`, and the message says where the old result is.
  If the program is stopped when the new file has already taken its place, the copy in `old` stays.
- `try`, `debug`, the question and the approval screen say what will become of an old file; `explain` says it for every file `as output`.
- The driver receives typed values. Text is never written as a formula, even if it starts with `=`.
- If writing or sending fails, K503 (the file may be open in Excel); the remaining effects are not applied and the completed ones are listed.
- If the receiving side rejects just one record, the driver reports B04: that record is skipped, is not written to the history, and sending continues.

### 12.4 Waiting effects

A task can be prepared while nobody is there and approved later.

**Preparing** (`prepare`)

- Compute runs as in 12.1. Then, in queue order: a `Save` that would not ask (12.2) is written; every other effect **waits**. Nothing is asked,
  nothing is sent, `prepare` (16.6) is not called and the send history does not change. A send step without records does not wait.
- What waits is stored complete: for a send step the word, driver name, identity, `every n days`, and for each record its fields, key and origin; for a `Save`
  the file name, the rows as the screen shows them, what becomes of an old file (12.3) and the bytes to write; for both the filters, warnings and numbers that the approval screen needs (12.5). Approval therefore applies what was computed, even if the data files have changed since.
- The file is `.kostur/pending/<task file name>.json`. It also holds the date, the **planned day** (13.3), the notices and the **digest**: SHA-256 over the task file and the `lib/`
  files it loaded. It is written on every preparation, even if nothing waits or the preparation failed; a failure is stored with its messages.
- A new preparation stands **beside** what still waits from older ones; each keeps its own date, planned day and digest. Only this leaves an older preparation, and only if the new one did not fail:
  - with `once per`, a record whose key is also in the new preparation of the same step, compared as in 13.3. The new record waits in its place;
  - a `Save` whose file the new preparation writes or holds: of one file only the newest version waits.

  Everything else keeps waiting: a record with another key, and with `every time` every record, because nobody can know which ones are the same. An older preparation of which nothing waits any more is gone.
- The file is written in one step (12.3), so an interruption leaves the old or the new content, never a part. If it cannot be read, a preparation does not write over it: it stays as `<name>.json.damaged`
  (`.damaged-2` and so on) next to the new one, and a notice says so.

**Approving** (`approve`)

- An unreadable waiting file is K511. If the digest of the last preparation differs from the present files, K510: the user would approve something that no longer matches the task.
  In both cases nothing is applied and the file stays.
- Records found in the send history are dropped first and reported as B05, by the rule of 13.2 and the planned day of the preparation, not the day of the approval.
- `prepare` is called as in 12.2, for each preparation before its first question. Then the approval screen of each effect is shown, the same as in `run`, with the date of the preparation below its first line,
  and approval is asked.
- The last preparation comes first, then the older ones, the newest of them first. The screen of an older one begins its warnings with the date and the remark that the situation may have changed since.
  If one of them fails (K503), the rest is not asked about.
- An older preparation whose digest differs cannot be approved. Instead of the screens it says how many records wait in their old form and asks whether to delete them; `list` shows them. Without a yes they stay.
- If the last preparation failed, its messages come first; what waits from older ones can still be approved.
- After each record the waiting file is rewritten without it, also after B04. The record is noted in the history before it is handed over (13.3), so an
  interruption between two writes loses nothing. After K503 the remaining records still wait, with the one that failed.
- If the answer is not yes, a second question asks whether to delete the effect. Only `y` or `yes` deletes it; otherwise it keeps waiting.
- When the command ends, records dropped as B05 have left the waiting file.
- Without an answer to a question (no terminal) nothing is applied or deleted and the file stays as it is.

**One at a time:** `run`, `prepare` and `approve` hold a lock on the task folder (`.kostur/lock`) that the system releases when the process ends. If it is taken: K512,
nothing is done.

### 12.5 The approval screen

Before each question of 12.2, `run` and `approve` show the same screen, in this order:

1. **What will happen**, with the number of records; for a send step also the note of the driver's session, for a `Save` what becomes of an old file.
2. **Warnings**, under `Look at this first:`. Without a warning this part is missing. Of each kind at most five are written, then how many more there are:
   - the notices B01, B02, B04, B08, B09, B10, B11, B12, U03 and U05 of the steps that made this table, and of the sending step itself;
   - of a send step, the addresses that this step of this task never sent to (13.3), counted together; not for records that may have arrived already;
   - every **unusual** number: more than 10 times the median of its column among the records, both taken without their sign. A median of 0 gives no warning.
     The columns are those used in the fields of a send step, or all columns of a `Save`.
3. **Who is included** (for a `Save`: what): one sentence for every `Keep` and `Remove` that the table went through, also before a `Call it` and inside library steps.
   `Open` starts again, with the sentences of a given name if it opens one. Without such a step it says that no condition leaves a row out.
4. **One full example** with all its fields, and why it was chosen: the record with the most unusual number; without one the first whose address never got anything, if others did; without one the
   record with the number furthest from its median; then the longest; if all are alike, the first.
5. **The question.**

`list` writes every record with all its fields, also its address, and asks the same question again. Numbers and dates are written in the format of the task.

### 12.6 Sending without a question

`Send without asking   email, at most 20` names channels, written without `Send`, or send steps of a library with a word of their own, and after `at most` the most records that one run may
send without a question. A line without a limit, or with 0, is K104; `Save` and `Send <channel>` on it are K107. The line means the same in `run` and in `prepare`.

A record of a named step goes out without a question only if all of this holds:

1. The run has at most as many records to send as the line allows. All steps on the line are counted together, also the records that will be asked about. Above the limit **no** record goes without a question.
2. A person has said yes to its address in this step (13.3, the same identity), for this version of the task: the same digest (12.4) over the task file and its `lib/` files. So the first run asks, and
   so does the first run after every change. Addresses are compared as in 13.3.
3. It is not unclear (13.3).
4. It belongs to this run. A record of an older preparation is asked about, also if its address was approved since.

- Everything else is asked about: in `run` at once, in `prepare` it waits (12.4). The screen (12.5) says first why: the limit, no approval yet, or the addresses that nobody has approved. That is the warning B14.
- Every yes to a send step on this line, in `run` or `approve`, approves the addresses of its records. What was approved is in `.kostur/approved/<task file name>.json`. If the file is missing, cannot be
  read or belongs to another version, nothing is approved.
- **`prepare` stores everything as waiting first and then sends**, in the way of 12.2 and 13.3; each record leaves the waiting file when it was sent. So an interruption loses nothing and sends nothing twice.
  If the sending stops (K503), the rest waits and the exit code is 1.
- **The person is told after every run:** `run` and `prepare` write how many records each step sent and to whom, what waits and why, and why the sending stopped. The waiting file keeps this until the next
  preparation, and `pending` shows it. The notification (14.1) has the numbers only.

## 13. Send steps

Steps defined with `Native send`, such as `Send email`. 13.4 is about `Draft`. The rules below belong to the core; a library cannot change them.

### 13.1 Checking

- Each field is an expression evaluated per row. Its type must fit the parameter type (K303, K304). A column of another type cannot be
  given to a `text` field; use a template: `"{Tutar}"`.
- The `once per` column must be in the input schema of the send step (K301).
- `if empty  skip and tell me` or `if empty  stop` is a line below the step, next to its fields, in any place among them and at most once (K207). Anything else after `if empty` is K203, and the
  message shows the two forms. It belongs to the `Send` or `Draft` above it, also in the body of a library step. Under any other step, also under a library step that sends in its body, it is K203.
- The section `Problem` of 0.1.0 is K104, and the message shows the line `if empty  skip and tell me`.

### 13.2 Eliminating rows

1. A row is **incomplete** if a column that is used in a field or stands after `once per` is Empty in it, or if a field comes out Empty although no column is.
2. With `if empty  skip and tell me` every incomplete row is left out (B01); the notice names the row and every such column. With `if empty  stop`, and without an `if empty`, the first incomplete
   row is K504: the task stops before anything is written or sent. The message names the row and the columns, and without an `if empty` it shows the line that would skip.
3. If the driver's `validate` finds a row invalid (such as a bad address), the row is skipped (B04).
4. With `once per`: if a key occurs twice among the rest, compared as in 13.3: K505. If the two are written differently, the message
   asks for one spelling, because `Total` would keep them apart.
5. With `once per`: rows found in the history are skipped and reported together as B05. With `every n days` only if fewer than `n` days
   lie between the planned day of the last send and the planned day of this run (13.3). With `every time` steps 4 and 5 do not apply: every run sends again.

One send per remaining row enters the queue. The output schema is `S`; the result is the rows that are left after step 4, so **it also holds the rows of B05**: who got the e-mail of this step before still
gets that of the next step, also after an interruption between the two. The rows left out by steps 2 and 3 are not in it.

### 13.3 History

- `.kostur/sent.json` in the task folder. The **identity** of a send step is: task title, step word, the written form of the first
  field and the `once per` column. A draft (13.4) is not recorded, so it never counts as sent.
- For each identity the file holds two lists: the **key** of `once per` with the planned day of its last send (none with `every time`), and the **address**, the value of the first field, with
  the real date of its last send. Both are written independently of the `Format`, Number with a decimal dot, Date as `YYYY-MM-DD`, Bool as `yes`/`no`, and folded (6.3). Changing the
  `Format` or writing an address in capital letters therefore sends nothing again.
- **The planned day** is the day on which the `When` line last asked for a run: today, if the line names today, otherwise the latest day before it. The time of day does not count. A computer that
  slept on Monday and prepared on Tuesday, or an approval on Thursday, therefore does not move the next Monday. The same holds for a `run` by hand. Without a `When` line it is the day of the
  preparation, or of the `run`.
- **A record is noted before it is handed over** to the driver, as *unclear*: its key, or with `every time` its address, with the date and the planned day. Afterwards:
  - it was sent: the note goes, and the record enters the two lists;
  - the driver says that it was refused (16.6): the note goes, and the record does not count as sent, so the next run tries it again;
  - anything else, such as a dropped connection or a program that was ended: the note stays. Nobody knows whether the record arrived.
- **An unclear record is never sent by itself.** When a later `run` or `approve` has a record with such a note, it is asked about separately, after the others of its step: the question names the
  addresses and the date, and says that they may have arrived. After a yes they are sent again. After any other answer a second question asks whether they arrived: after a yes they enter the
  history as sent at the first attempt, otherwise the note stays and the next run asks again.
- With `every time` a record that was sent is no reason to ask: every run sends again, as the task says.
- A corrupt file stops with K506; it is not treated as empty, because everyone would be sent to again. The same holds for the history file of 0.1.0, which had another name: the
  message names it and says to look in it who was sent to, and to delete it then. A step that sends or drafts reads the history before anything is sent, also with `every time`.
- If a part of the identity changes, the history starts over, and the old one is not taken over. U05 says so and names the old form, for a step without any history of its own, if the history holds
  the same step word
  - with the same title, but another first field or `once per` column, and no step of the task has that identity; or
  - with the same first field or the same `once per` column, and a title that no `.task` file in the folder has.

  With `every time` only unclear records count as an old history, because nothing else is asked of it. U05 is a warning of the check, so `check`, `try` and `run` show it, and `approve` shows it with
  the notices of the preparation, before the question.

### 13.4 Draft

`Draft <channel>` prepares the same records as `Send <channel>` and shows them instead of sending.

- Checking is that of 13.1. Rows are eliminated by steps 1-3 of 13.2, so what a draft shows is what would be sent. The output schema is `S`, the result the remaining rows.
- **Without a file** the records are shown on the screen, each with all its fields. This is not an effect: like `Show` it needs no approval.
- **With `as <file>`** the records are written as a table: one column for each field of the channel and the column `last sent`, one row for each record. This is the effect of `Save` (12.3) with all its
  rules: the file is in `Use`, its extension needs a `write` driver (K401), and for an existing file the role in `Use` decides.
- **Sent before:** if a step `Send <channel>` of a task with the same title really sent to the address of a record, the draft says on which day, the latest one: on the screen as a line
  below the record, in the file in the column `last sent`, a Date, otherwise Empty. Nobody is left out for it.
- A `Draft` calls no `prepare` and no `send`, reads no settings, and does not change the history. A second run therefore gives the same drafts.
- A step of a library may draft, but names no file (K612).

## 14. Commands

| Command | Behaviour |
|---|---|
| `kostur check <task>` | section 10; says so if nothing is wrong |
| `kostur check <x.lib>` | checks a library on its own: syntax, imports, drivers, parameters (16.7) |
| `kostur explain <task>` | parses, loads the libraries and describes each step in one English sentence; expands `Step` bodies, indented. A period is shown with its real first and last day of today, as in `try` and `debug`. For every file of `Use` it says whether the task reads or writes it. Needs no data files |
| `kostur try <task>` | check + compute; row count of each step, effects, notices; `Step` bodies are shown indented |
| `kostur debug <task> [--watch <value>]` | like `try`; after each step shows the table and the number of dropped rows, and waits |
| `kostur run <task>` | check + compute + effects |
| `kostur prepare <task> [--notify]` | check + compute; writes what needs no approval, stores the rest (12.4). `--notify` also shows a system notification |
| `kostur approve <task>` | shows the waiting effects, asks, applies them (12.4) |
| `kostur pending [<folder>]` | for each task prepared in the folder: date, what waits, or the stored failure. Default: current folder |
| `kostur schedule <task>` | the system runs `prepare --notify` at the time in `When` (14.1) |
| `kostur schedule --remove <task>`, `kostur schedule --list` | removes the schedule; lists the schedules |
| `kostur columns <file> [--format <library>]` | row count, columns, types, number of empty cells; knows the file types of the standard libraries |

- `--watch <value>` follows the source rows having any cell whose rendering equals the value (folded); at each step it says whether the row
  stayed, was dropped or joined a group. If the value is never found, it says so.
- Without a terminal `debug` prints all steps without waiting.
- Exit code: 0 success (including warnings, notices and refused approvals), 1 task error, 2 wrong command usage.
- Results go to standard output, errors to standard error.

### 14.1 Schedule

- The schedule belongs to the scheduler of the system, for this user only; no Koştur process stays open. macOS: a `launchd` agent. Linux: a `systemd`
  user timer. On any other system, or on Linux without a `systemd` user session, `schedule` says so and exits with 1; all other commands work.
- A scheduled run only **prepares** and never asks. It sends nothing, except what 12.6 allows if the task has the line `Send without asking`.
- `schedule` requires a task without errors (section 10) that has a `When` line. Scheduling the same file again replaces the schedule.
- If the computer sleeps at that time, the run happens when it wakes. If it is off or the user is not logged in: on macOS the run is missed; on Linux
  it happens once at the next login, however many were missed. Scheduling a task never makes up for a time before it was scheduled.
- The notification gives the task title, how many records were sent without a question and how many effects wait, or that the sending stopped, or that the preparation failed or could not start (K512, task file missing). It contains no data from the table.
- `schedule` warns on macOS if the task is in Desktop, Documents, Downloads or iCloud Drive (the system may refuse access to a background run), and on
  Linux if `notify-send` is missing (no notification; `pending` shows the result).
- `--remove` also works when the task file no longer exists.

## 15. Diagnostic codes

Format: `Line <n>: <message> [<code>]`. If the error is inside a `Step` body, the call line in the task comes first, then the place in the library:
`Line 12 (collection.lib, line 8): ...`. Which situation yields which code is normative; the wording may change, but a message must
contain the line, the offending text and, where there is one, the fix.

| Code | Situation |
|---|---|
| **1xx** | **Syntax** |
| K101 | file is not UTF-8 |
| K102 | task title missing |
| K103 | section out of order or repeated |
| K104 | line not understood, or section content missing |
| K105 | `Do` missing or empty |
| K106 | quote or square bracket not closed |
| K107 | invalid or empty name |
| K108 | invalid `\` or `{ }` in a string |
| K109 | Turkish number format; the dotted spelling is suggested |
| K110 | not a calendar date |
| K111 | empty string in a condition |
| K112 | value with a comma, a parenthesis, `and`, `or` or an operator needs quotes |
| K113 | `When` not understood; the valid forms are listed |
| K114 | `and` and `or` mixed without parentheses; both ways to write it are shown |
| **2xx** | **Step pattern** |
| K201 | unknown verb or step; `Import` is suggested where it applies |
| K202 | word only valid in `.lib` files |
| K203 | does not fit the pattern |
| K204 | the task does not start with `Open` |
| K205 | `otherwise` missing, misplaced or repeated in `Choose` |
| K207 | the step has no such field, or the field is repeated |
| K208 | field missing |
| K209 | invalid `pattern` |
| **3xx** | **Meaning, permission, approval** |
| K301 | no such column |
| K302 | given name not defined |
| K303 | type mismatch |
| K304 | column of mixed type |
| K305 | these types cannot be calculated with |
| K306 | given name used a second time |
| K307 | column already exists |
| K308 | invalid column list |
| K309 | two send steps with the same identity |
| K310 | no permission in `Use` |
| K311 | `Ask me before` missing for a send step |
| K312 | `Save` writes to a source file |
| K313 | `Save` target repeated |
| K314 | condition that every row meets |
| K315 | bare word that is a value and the name of a column; brackets or quotes are asked for |
| K316 | file used against its role in `Use`, or with two roles |
| K317 | the same file twice in one `Open` |
| K318 | `Draft` without a file in a task with `When` |
| K319 | a send step on both lines, `Ask me` and `Send without asking` |
| **4xx** | **Files** |
| K401 | no library knows this file type, or writing is not supported |
| K402 | path not allowed |
| K403 | file or folder not found, or no file of the type in the folder |
| K404 | file cannot be opened |
| K405 | header row not found |
| K406 | repeated header |
| K407 | formula without a computed value; open and save it in Excel |
| K408 | Excel error in a cell |
| K409 | files opened together have different columns |
| **5xx** | **Runtime** |
| K501 | division by zero |
| K502 | `Match` key repeated in the other table |
| K503 | file could not be written, sending failed, or the schedule could not be installed |
| K504 | a value used by a send step is empty, and no `if empty  skip and tell me` is there |
| K505 | `once per` key repeated within one run; `Total` is suggested |
| K506 | send history unreadable, or a history of 0.1.0 is there |
| K507 | `calculate` driver failed or returned the wrong type |
| K510 | task or library changed after the preparation; prepare again |
| K511 | waiting file unreadable |
| K512 | another `kostur` is working in this folder |
| **6xx** | **Libraries** |
| K601 | library not found |
| K602 | syntax error in a library file |
| K603 | cycle: an import or a `Step` leads back to itself |
| K604 | the same step word or file type is defined twice, or two `Format`s are in effect |
| K605 | driver not installed |
| K606 | driver does not do this job, or its parameters do not fit |
| K607 | two libraries with the same name |
| K608 | invalid parameter definition |
| K609 | invalid `Format` definition |
| K610 | `Import` of a library that brings only file types or channels; the message shows what to write instead |
| K611 | a library uses a column that it was not given and did not make |
| K612 | a library opens, matches or saves a file, or drafts into one |
| **Warnings** | |
| U01 | unused name in `Use`, `Ask me` or `Send without asking`, or unused library |
| U02 | `every time` in a step that is sent without a question |
| U03 | a number with three decimals may have been meant as thousands |
| U04 | with this `When` line a condition leaves out days that no run ever looks at |
| U05 | the send history starts from zero, because the name of the task, `once per` or the first field changed |
| **Notices** | |
| B01 | row skipped because of an empty value |
| B02 | no counterpart found in `Match` |
| B03 | `Match` did not bring a shared column |
| B04 | driver found the value invalid, row skipped |
| B05 | already sent, skipped |
| B06 | not approved, effect not applied |
| B07 | column without a header not read |
| B08 | an empty cell decided whether a row stays, or which text it gets |
| B09 | a value could not be calculated because of an empty cell |
| B10 | rows with the same value, the one higher in the table was taken |
| B11 | an empty cell was left out of a total, an average or another result of a group |
| B12 | two files opened together give the same value to `file name as` |
| B13 | the files that `Open every` opened |
| B14 | why a record on the line `Send without asking` is asked about; only on the approval screen and in `pending` |

## 16. Libraries

A library is a reusable piece of automation. It defines four things: **`Step`** (a new step word), **`File`** (a new file type),
**`Channel`** (a way to send, used with `Send` and `Draft`) and **`Format`** (how a region writes numbers, dates and yes/no).

### 16.1 File and grammar

The file is `<name>.lib`; encoding and line rules are those of section 1. The name on the `Library` line equals the file name (K602).
`Library`, `Import`, `Step`, `File`, `Channel`, `Format`, `Do` and `Native` are written at column 0, parameters, format fields and steps indented.

```ebnf
library       = "Library" , library-name , [ import ] , definition , { definition } ;
definition    = step-def | file-def | channel-def | format-def ;
step-def      = "Step" , step-word , { parameter } , ( do | native-job ) ;
parameter     = field-name , type ;
type          = "text" | "number" | "date" | "yes/no" | "column" | "new column" | "pattern" ;
native-job    = "Native" , ( "send with" , driver
                           | "calculate with" , driver , "," , "gives" , result-type ) ;
result-type   = "text" | "number" | "date" | "yes/no" ;
file-def      = "File" , "." , extension , "Native" , file-job , { "," , file-job } ;
channel-def   = "Channel" , channel , { parameter } , native-job ;                       (* native-job: only `send with` *)
file-job      = ( "read" | "write" ) , "with" , driver ;
format-def    = "Format" , format-field , { format-field } ;
format-field  = ( "decimal" | "thousands" | "date" | "yes" | "no" ) , string ;
```

Every syntax error in a `.lib` file is K602; its message also gives the original code.

Outside quoted texts and comments a library has only ASCII letters, so names and bare values are ASCII; any other letter is K602 (K107). `hayır` is
written `no`, and a text such as `"İzmir"` stands in quotes. The names of the data belong to the task, which gives them to the library as parameters.

### 16.2 Finding and loading

- `Import x` looks for `lib/x.lib` in the task folder, then in the standard library folder. Found in both: K607;
  neither silently hides the other. Found in neither: K601.
- A standard library that defines **only** file types or channels is never imported: it is loaded when a file with its extension, or `Send` or `Draft` with its
  channel, is used. Naming it on an `Import` line is K610, and the message shows what to write instead. So is the name of such a channel (`Import email`), unless `lib/` has a library of that name. A file type or a channel of your own, in `lib/`,
  is imported like every library; for the files that import it, it comes before the standard one of the same name.
- Libraries may import each other. A cycle is K603. A library is loaded once per run.
- Across **all** loaded libraries, step words, channels and extensions must be unique, and a core verb, `Send` or `Draft` cannot be redefined (K604).

### 16.3 Visibility

A file can use only the steps and file types of the libraries **it imports itself**; a library can also use its own `Step`s.
Indirect imports are not visible. `Use` and `Ask me` are the exception: they may name a send step that arrives indirectly.

### 16.4 Parameters

| Type | Written at the call | Note |
|---|---|---|
| `text`, `number`, `date`, `yes/no` | a literal for steps with a `Do` body; an expression per row for `Native` steps | wrong type is K303 |
| `column` | a column of the input schema | missing is K301; this is how to pass a value that varies by row |
| `new column` | a name not in the input schema | existing is K307 |
| `pattern` | a raw quoted string; only `""` means a quote, `\` and `{}` are not special | constant; K209 if the driver rejects it. Only for `Native` steps, or to be passed on to one |

- In a step with a `Do` body a string literal is plain text, not a `{}` template. If a template is needed, the task builds a column with `Add` and passes it as `column`.
- Parameter names are unique within a `Step`. In a step with a `Do` body a parameter name cannot be a reserved word of 3.2 or a literal of
  forms 1-2 of 3.4. `send` steps cannot have `column` or `new column` parameters. Violations are K608.

### 16.5 Steps with a `Do` body

- A call means the same as expanding the body in its place: the input table enters the first step of the body, and the table of the last step is the result.
- In the body, a bare name, a bare value in a condition or in `Fill`, or a `{name}` that is **exactly** a parameter name stands for the parameter's value.
  `[name]` is the same parameter, so `Keep left is [right]` compares two `column` parameters (4.1); a real column of that name is never meant.
- **A body knows only the columns it is given or makes itself.** Any other column, also one in a `{name}`, is K611, even if the data of the task has
  it; the message suggests a parameter. A column that was given or made and is no longer there, for example after `Total`, is K301.
- **A body names no file.** `Open` and `Match` with a file, `Open every` and `Save` are K612; the message says to write them in the task, where the
  reader sees every file. `Draft ... as <file>` is K612 too. A table that the body itself named with `Call it` can be opened and matched. A library step cannot be the first step of a task (K204).
- A name given with `Call it` is visible only inside that call, and outside names are not visible inside.
- **Only the columns named by the task leave the step.** A column that the body makes under a name of its own ends with the step, so the same step can
  be called twice. Such a column never meets a column of the task with the same name: that one stays as it is, and it is no error. To give a column to the
  task, use a `new column` parameter. A bare value in a body is likewise never taken for a column of the task (K315).
- A `Step` cannot call itself directly or indirectly (K603). Every task therefore terminates.

### 16.6 Drivers (`Native`)

| Job | Signature | Meaning |
|---|---|---|
| `read` | `read(source) -> [(row_number, [raw cell])]` | 7.1 |
| `write` | `write(target, columns, rows)` | 12.3 |
| `send` | `validate(fields) -> error text or none`, `send(fields, context)` | once per row; `context` holds the task folder, title, `today` and `session` |
| `send` (optional) | `prepare(context) -> session` | once per send step, before any effect; reads settings, does not connect. A session has `note` and `close()` |
| `calculate` | `check(constants) -> error text or none`, `calculate(fields) -> value` | `check` once while checking, `calculate` once per row; no side effects |

- A driver is a Python object registered by name; it declares its jobs and the names and types of its parameters. They are compared with
  the `.lib` file at load time (K605, K606).
- Registration is through the `kostur.drivers` entry point of an installed Python package. **A `.lib` file cannot contain Python code, a module path or a URL.**
  An installed driver is trusted code; the language does not restrict it.
- **How `send` fails:** a `DriverFault` says that the record was certainly not delivered; with the code B04 only this record is skipped, with another one the step stops (K503). `Unclear`, or any
  other exception, says that it may have arrived (13.3).
- `read`, `calculate`, `check` and `validate` change nothing, because they are also called during `try`. `write` and `send` are only called in the effects phase.
- A `calculate` step has exactly one `new column` parameter; the result is written there with the `gives` type. If any other parameter is Empty
  the driver is not called and the result is Empty. A text without `{...}` written in the task is given to the driver exactly as written, so `""` is an empty text here, not Empty. For a `column` parameter the driver receives that row's value. An error or a wrong type is K507.

### 16.7 Checking a library on its own

The input schema of each step has its `column` parameters, with the type `unknown`, and nothing else. Syntax, imports, drivers, parameters, literal
types, step words and columns (K611) are checked. A task that calls the step gets the same K611, once per step.

### 16.8 Not in 0.1

Optional parameters, table parameters, version numbers and downloading libraries do not exist. Once there is a scheduler, a library that
changes after approval will have to send the task back for approval.

Until 1.0 a new version may change the language. What a task has to change is in the release note of that version.

### 16.9 `Format`

- A `Format` is data only: no driver and no Python. It is used for reading text cells (7.3) and for rendering (6.4). Task literals (3.4),
  folding (6.3) and sorting (11.7) do not depend on it.
- The `Format` in effect is the one in a library the **task** imports directly. Without one, `tr` applies. Two are K604.
  A `Format` that arrives indirectly has no effect.
- All five fields are given exactly once, as plain strings. `decimal` is `.` or `,`. `thousands` is `.`, `,`, `'`, a space or empty, and differs from
  `decimal`. `date` contains `DD`, `MM` and `YYYY` once each, with the same separator (`.`, `/` or `-`) in both places. `yes` and `no` are not empty,
  differ when folded, and do not swap the meaning of `yes` and `no`. Violations are K609.

## 17. Conformance tests

An implementation includes at least these tables as tests.

### 17.1 Task literals (3.4)

| Written | Result |
|---|---|
| `1250.50` | Number 1250.50 |
| `-5` | Number -5 |
| `1.250` | Number 1.250 |
| `1.250,50` | K109 |
| `1,5` | K109 |
| `1.250.000` | K109 |
| `001` | Text 001 |
| `31.12.2026` | Date 2026-12-31 |
| `2026-12-31` | Date 2026-12-31 |
| `31.02.2026` | K110 |
| `HAYIR` | Bool no |
| `Aydın` | `Text Aydın` |

### 17.2 Cell texts (7.3)

With the `tr` format; 17.6 has the same for `en-us`.

| Cell | Result |
|---|---|
| `1.250,50` | Number 1250.50 |
| `1.250` | Number 1250 |
| `1.25` | Number 1.25 |
| `0.250` | Number 0.250 |
| `0,5` | Number 0.5 |
| `1250` | Number 1250 |
| `0` | Number 0 |
| `001` | Text 001 |
| `05321234567` | Text 05321234567 |
| `1234567890123456` | Text 1234567890123456 |
| `5.1.2026` | Date 2026-01-05 |
| `31.02.2026` | Text 31.02.2026 |
| `Evet` | Bool yes |
| `F-201` | Text F-201 |

### 17.3 Parsing conditions (4.1)

| Condition | Column | Operator | Value |
|---|---|---|---|
| `Son Ödeme before today` | `Son Ödeme` | before | today |
| `şehir is not empty` | `şehir` | is not empty | - |
| `şehir is empty` | `şehir` | is empty | - |
| `şehir is not Aydın` | `şehir` | is not | `Aydın` |
| `ad is empty shop` | ad | is | empty shop |
| `[Paid by] is Ali` | Paid by | is | Ali |
| `E-posta contains @firma` | E-posta | contains | @firma |
| `not is "a or b"` | not | is | a or b |
| `Tutar at least 500` | Tutar | at least | 500 |
| `Tutar at most 1250.50` | Tutar | at most | 1250.50 |
| `şehir is any of Aydın, İzmir` | `şehir` | is any of | `Aydın, İzmir` |
| `şehir is none of "a, b", c` | `şehir` | is none of | a, b, c |
| `Ödenen under Tutar` | `Ödenen` | under | `Tutar` |
| `a is [b c]` | a | is | [b c] |
| `Tarih in last month` | `Tarih` | in | last month |
| `Tarih from 30 days ago` | `Tarih` | from | 30 days ago |

### 17.4 Behaviour

`today` = 2026-12-31. The task is example 3 in [examples.md](examples.md); the Excel files are in `samples/email/`.

| Situation | Expected |
|---|---|
| weekly collection, `try` | row counts 7, 6, 5, 5, 5, 5, 5, 5, 5, 5, 3, 3, 2; two drafts: demir@example.com 12.500,50 TL, ayse@example.com 4.800 TL; B02 for M5; one B01 |
| same task, `try` | no file in the folder is created or changed |
| same task, `run` twice, approved | nothing sent the second time, B05 with 2 records |
| two steps `Send email  once per` one after the other, `run` ended between them, then `run` again | the first step sends nothing (B05), the second sends to everyone |
| again 7 days later | two sends |
| the same task with `Draft email as drafts.xlsx`, `run` twice | the same two drafts both times; nothing asked the first time, the second time the file is asked about |
| the same with `Draft email` and a `When` line | K318 |
| `Save as faturalar.xlsx` | K312, file unchanged |
| syntax, column and type errors on three different lines | all three listed together |
| typo on the last line | no step is executed |
| `Save`, then a division by zero | K501, no file written |
| `once per Müşteri`, same customer on two rows | K505, nothing sent |
| `once per E-posta`, `a@x.com` and `A@X.com` on two rows | K505, one spelling is asked for |
| `Send email` without `once per` and without `every time` | K203, the three forms are shown |
| a question answered with `list`, then with an empty Enter | every record is shown, the question comes again, nothing is sent (B06) |
| ten records of about 100 and one of 5000 in a column used in `body` | the screen warns about 5000 and shows that record as the example |
| `Send email` with `if empty  skip and tell me`, `Tutar` of the body is Empty in one row | that row is left out, B01 names `Tutar`; the others are sent |
| the same with `if empty  stop`, or without the line | K504, nothing sent or written |
| `Send email every time`, `run` twice | sent both times; the history holds the addresses |
| a history file of 0.1.0 in the folder | K506, nothing sent or written |
| `once per Customer` prepared on Monday with A and B, on the next Monday with A and C, never approved between | the last one is asked about with A and C, then the first one with B, with its date and the remark |
| the same with `every time` | both preparations are asked about, each with all its records |
| the task changed between two preparations | the last one is asked about; for the first one only whether to delete it |
| the last preparation failed | its messages, then the question about what waits from before |
| `Send without asking`, at most 5: first run with A and B, approved; prepared the next day with A, B and C | A and B get it without a question, C waits |
| the same with at most 2 | nothing is sent, A, B and C wait |
| the same, and the task was changed in between | nothing is sent, A, B and C wait |
| `When every Monday`, `every 7 days`: prepared on Tuesday 5 January 2027, approved on Thursday 7 January; prepared on Monday 11 January | sent both times |
| the same without `When`, prepared on 5 January, approved on 7 January; prepared on 11 and on 12 January | the record is B05 on the 11th and is sent on the 12th |
| the title `Reminder` becomes `Reminders` after a sending | U05, names `Reminder`; not if another `.task` file is still called `Reminder` |
| `once per E-posta` becomes `once per Fatura No` after a sending | U05, names `once per E-posta` |
| the connection drops at the second of three records; the task runs again | the third is asked about first, then the second, which may have arrived |
| the server answers the second of three with 550 after the text | K503; at the next run both are asked about together, without a remark |
| `Draft email` to somebody the task sent to on 4 January | the draft says so |
| row with Empty city, `Keep şehir is not Aydın` | row stays |
| row with Empty city, `Keep şehir is none of Aydın, İzmir` | row stays |
| `Keep şehir is not Aydın or şehir is not İzmir` | K314 |
| `Keep Ödenen under Tutar`, `Ödenen` is Empty in one row | that row is left out |
| a column `Van`, `Keep şehir is Van` | K315 |
| row with Empty `Ödendi`, `Keep Ödendi is no` | the row is left out, B08 |
| the same with `Keep Ödendi is no or Ödendi is empty`; with `Keep Ödendi is no and Ödendi is not empty` | the row stays; it is left out. No notice |
| row with Empty city, `Keep şehir is not Aydın` | the row stays, B08 |
| `Add Kalan: Tutar - Ödenen`, `Ödenen` is Empty in one row | Empty, B09 |
| `Fill Ödenen with 0` on the cells Empty, `40` | `0`, `40` |
| `Fill Ödenen with "0"`, `Ödenen` is Number | K303 |
| `Choose oran` with `0.05 when Tutar over 100`, `0 otherwise`; `Add pay: Tutar * oran` | `pay` is a Number |
| `Choose oran` with `0.05 when Tutar over 100`, `"yok" otherwise` | K303 |
| `Add Ay: month of Vade`, `Vade` is 05.03.2027 | `2027-03` |
| `Add Hatırlatma: Vade - 3 days`, `Vade` is 01.03.2027 | 26.02.2027 |
| `Add Hatırlatma: Vade - 3` | K305, `Vade - 3 days` is shown |
| `Tutar` 10, 30, 30 for one customer, `Keep highest Tutar per Müşteri` | the second row, B10 |
| the same with `Keep 2 highest Tutar per Müşteri` | the second and the third row, no notice |
| `Keep highest Vade per Müşteri`, `Vade` is a Date | K303, `latest` is shown |
| `Keep first per E-posta`, one row without `E-posta` | the top row of each address; that row is left out, B08 |
| `Keep Tarih in last month` on 1 January 2027 | 1-31 December 2026 |
| `Keep Tarih in last week` on Friday 1 January 2027 | 21-27 December 2026 |
| `Keep Tarih in next 7 days` on 1 January 2027 | 1-7 January 2027 |
| column `001, 002, 123`, `Keep Kod is 123` | one row |
| text `=1+1`, `Save` to xlsx | the cell is text |
| `Tutar` 10, Empty, 20 for one customer, `Total Tutar by Müşteri as Borç` | `Borç` 30, B11 |
| the same with `Average Tutar by Müşteri as Ortalama` | 15, B11 |
| the same with `Count by Müşteri as Adet` | 3, no notice |
| `Total Ödenen by Müşteri as Ödenen`, all cells of a customer Empty | 0, B11; with `Average` Empty, B11 |
| a table without rows, `Total Tutar as Toplam`; `Average Tutar as Ortalama`; `Count as Adet` | one row: 0; Empty; 0 |
| `Total Tutar by Müşteri` | K203, `Total Tutar by Müşteri as Tutar` is shown |
| `Total Tutar by Müşteri as Müşteri` | K308 |
| `Tutar` 10, Empty, 20 for one customer, `Summarize by Müşteri` with `count as Adet`, `total Tutar as Borç`, `highest Tutar as En Büyük` | 3, 30, 20; B11 on the two last lines |
| `Summarize by Müşteri` and no line below it | K203 |
| two lines of `Summarize` with `as Borç` | K308 on the second line |
| `highest Vade as Son`, `Vade` is a Date | K303 on that line, `latest` is shown |
| using a column dropped by `Total` | K301 |
| `Join` of a column with two lines per customer | one row per customer, the values on separate lines |
| `Join` of a column whose cells are all Empty | Empty |

### 17.5 Libraries

| Situation | Expected |
|---|---|
| `Open a.xlsx` without an `Import` line | opens the file |
| `Import excel, tr` | K610, `Import tr` shown |
| `Import excel` | K610, "Delete the Import line." |
| `Open a.pdf`, a type that no library defines | K401, the known types in the message |
| `Import email` | K610, `Draft email` and `Send email` shown |
| `Email` | K201, `Draft email` and `Send email` suggested |
| `Import smtp` | K610, `Send email` shown |
| `Send pigeon` or `Draft pigeon`, a channel that no library defines | K201, the known channels in the message |
| the core package on its own | contains no `xlsx`, `csv` or `email`; its tests run with in-memory test drivers |
| calling `Overdue` vs. writing its body by hand | the same table |
| `Draft email` inside a library | nothing is missing from `Use`; with `as <file>` K612 |
| `Send email` inside a library, missing from the task's `Use` | K310 |
| imports `a` → `b` → `a` | K603 |
| `Step Notify` in two libraries | K604 |
| `Step Keep`, `Step Send`, `Step Draft` | K604 |
| `Import tr, en-us` | K604 |
| `Format` changed between two runs with `once per` | nothing sent again |
| `lib/smtp.lib` in the task folder | K607 |
| driver not installed | K605 |
| field missing; field name wrong | K208; K207 |
| type error in a body | the message has both the task line and the `.lib` line |
| parameter `days` and a real column `days` | `days` and `[days]` are both the parameter |
| `Keep left is [right]` with two `column` parameters | the rows where the two columns are equal |
| `Keep Paid is no` in a library without such a parameter | K611, `paid  column` suggested; also when the data has the column `Paid` |
| a library adds a column `sum` for itself, and the task has a column `sum` | that of the task is unchanged, that of the library is gone after the step |
| the same library step twice, with two names for the `new column` | both columns are in the table |
| `Open a.xlsx`, `Match with a.xlsx by c` or `Save as b.xlsx` in a library | K612 |
| `Call it all`, then `Open all` in a library | the table is opened |
| a library step as the first step of a task | K204, `Open <file>` suggested |
| a letter outside ASCII in a name of a library | K602 (K107); in a quoted text or a comment no error |
| `Mask`, value no longer than `first + last` | all `*` |
| `pattern "\d{4}"` | passed raw; no K108 |
| `pattern "("` | K209 while checking |
| `Save` after `Only` | the dropped columns are not in the file |

### 17.6 Cell texts with `en-us`

| Cell | Result |
|---|---|
| `1,250.50` | Number 1250.50 |
| `1,250` | Number 1250 |
| `1.250` | Number 1.250 |
| `1,25` | Text 1,25 |
| `12/31/2026` | Date 2026-12-31 |
| `31/12/2026` | Text 31/12/2026 |
| `31.12.2026` | Text 31.12.2026 |
| `2026-12-31` | Date 2026-12-31 |
| `Yes` | Bool yes |
| `evet` | Text evet |

### 17.7 Conditions with several parts (4.1)

| Condition | Result |
|---|---|
| `a is 1 and b is 2 and c is 3` | one `and` with three parts |
| `(a is 1 or b is 2) and c is 3` | an `and` whose first part is an `or` |
| `a is 1 or b is 2 and c is 3` | K114 |
| `a is x or y` | K112 |
| `a is any of 1250,50` | K109 |
| `Check in is x` | K107 |

## 18. Standard libraries

They ship with Koştur but are not part of the core. `csv` and `excel` need no `Import` (16.2), the others do. Each listing is the complete `.lib` file.

### 18.1 csv

```lib
Library csv

File     .csv
Native   read with csv, write with csv
```

- **Separator when reading:** `;`, tab or `,`. For each, the first 10 non-blank records are split; the separator giving the same number of
  fields (at least 2) in the most records wins, on a tie in the order above. Tab and `,` only count if they split the first record. If none splits, `;`.
- **Read:** quoting per RFC 4180. UTF-8 (BOM allowed), falling back to Windows-1254. Every cell is text.
- **Write:** separator `;` if the `decimal` of the `Format` is `,`, otherwise `,`. UTF-8 with BOM, CRLF, canonical text (6.4).

### 18.2 excel

```lib
Library excel

File     .xlsx
Native   read with xlsx, write with xlsx
```

- **Read:** the first sheet. Hidden rows and columns are read too. In a merged range the value is in the top-left cell, the others are empty.
  A formula without a stored value is K407, an error cell (`#N/A`, `#REF!` ...) K408, even in an unused column.
- **Write:** one sheet, header in the first row. Number as number, Date as date (format `DD.MM.YYYY`), Bool as the text `evet`/`hayır`, Empty as an empty cell, Text as a text cell.
  A text with a line break is shown line by line (the cell wraps). A text of more than 32,767 characters does not fit one cell:
  K503, the message names the column and the row, and the file is not written (an existing file stays as it was). The text is never cut.

### 18.3 smtp

```lib
Library smtp

Channel  email
  to       text
  subject  text
  body     text
Native   send with smtp
```

`Send email` **really sends**; `Draft email` shows the same e-mails and sends nothing (13.4). Neither needs an `Import` line; the step itself says what it does.
Only `Send email` needs the settings below.

- Settings are in `email.toml` in the task folder:

```toml
server   = "smtp.example.com"
port     = 587
security = "starttls"
user     = "report@example.com"
sender   = "Accounting <report@example.com>"
```

- `security` is `starttls` (default, port 587) or `ssl` (port 465). There is no unencrypted option; the server certificate is verified.
  Without `user` there is no login. An unknown field, a missing `server` or `sender`, or a `password` field is an error.
- **The password is never in a file.** It is read from the environment variable `KOSTUR_SMTP_PASSWORD`, otherwise on macOS from the Keychain item with
  service `kostur-<server>` and account `<user>`. The item is bound to the server name, so changing `server` in the settings does not send the password elsewhere.
- One message per row, one recipient per message, plain text, UTF-8. `validate`: the address is ASCII and has exactly one `@` with text on both sides, and no whitespace, comma,
  semicolon or control character. The subject has no line break.
- A recipient refused by the server is B04. Any other failure is K503. A message that the server answers with a
  code of 400 or more is refused, so it did not arrive. If the connection drops while a message is being handed over, or the answer cannot be understood, it may or
  may not have arrived: it is `Unclear` (16.6), and the message names its recipient.

### 18.4 regex

```lib
Library regex

Step     Rewrite
  from     column
  pattern  pattern
  with     text
  into     new column
Native   calculate with regex-replace, gives text

Step     Extract
  from     column
  pattern  pattern
  into     new column
Native   calculate with regex-extract, gives text
```

- The syntax is that of Python's `re` module. The canonical text (6.4) of `from` is searched.
- `Rewrite` replaces every match with `with`, which is plain text without group references. **If nothing matches, the text stays as it is.** `with ""` deletes the matches.
- `Extract` gives the first match: the first group if the pattern has one, otherwise the whole match. With no match, Empty.
- Do not show patterns to everyday users; wrap them in a `Step` with a meaningful name.

### 18.5 masking

```lib
Library masking

Step     Mask
  from     column
  first    number
  last     number
  into     new column
Native   calculate with mask, gives text
```

- The first `first` and last `last` characters of the canonical text stay, every character between becomes `*`. If the text is not longer than
  `first + last`, **all** of it becomes `*`. A negative or fractional number is K507.
- It does not depend on a pattern, so data in an unexpected format is hidden too.
- The original column stays in the table. Drop it with `Only` before saving.

### 18.6 tr, en-us

```lib
Library tr

Format
  decimal    ","
  thousands  "."
  date       "DD.MM.YYYY"
  yes        "evet"
  no         "hayır"
```

```lib
Library en-us

Format
  decimal    "."
  thousands  ","
  date       "MM/DD/YYYY"
  yes        "yes"
  no         "no"
```

Other regions are added the same way, as a new `.lib` file.
