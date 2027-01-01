# Example tasks

The columns used in the examples:

| File | Columns |
|---|---|
| `invoices.xlsx` | `Invoice No` (text), `Customer Code` (text), `Amount` (number), `Due Date` (date), `Paid` (yes/no) |
| `customers.xlsx` | `Customer Code` (text), `Customer` (text), `E-mail` (text), `Representative` (text) |

## 1. Report: who owes the most

> "Add up the unpaid invoices by customer code, sort from large to small, save to Excel."

```task
Unpaid total by customer

Import   en-us
Use      invoices.xlsx, debts.xlsx

Do
  Open   invoices.xlsx
  Keep   Paid is no
  Total  Amount by Customer Code as Amount
  Sort   by Amount, highest first
  Save   as debts.xlsx
```

## 2. Reminder: one e-mail for every invoice

> "Prepare a reminder for every invoice that is past due. I want to look at them before anything is sent."

```task
Late invoice reminders

Import   en-us
When     every weekday at 09:00
Use      invoices.xlsx, customers.xlsx, drafts.xlsx as output

Do
  Open   invoices.xlsx
  Keep   Paid is no
  Keep   Due Date before today
  Match  with customers.xlsx by Customer Code
  Draft email  as drafts.xlsx
    to        E-mail
    subject   "Payment reminder: {Invoice No}"
    body      "Dear {Customer}, your invoice {Invoice No} of {Amount} USD is overdue."
    if empty  skip and tell me
```

## 2b. One e-mail per customer with every invoice

> "One e-mail for each customer, with all their unpaid invoices in it. Show me what it would look like."

```task
One reminder per customer, listing every unpaid invoice

Import   en-us
Use      invoices.xlsx, customers.xlsx

Do
  Open   invoices.xlsx
  Keep   Paid is no
  Match  with customers.xlsx by Customer Code
  Add    Item: "{Invoice No} - {Amount} USD - due {Due Date}"
  Join   Item by Customer, E-mail
  Draft email
    to        E-mail
    subject   "Your unpaid invoices"
    body      "Dear {Customer}, your unpaid invoices:\n{Item}"
    if empty  skip and tell me
```

`Join` puts the `Item` lines of one customer below each other; `E-mail` is in the `by` list so the e-mail step can still use it.

## 3. Combined job: weekly collection follow-up

> "Split the late ones by urgency and report them. Write to those past 30 days at most once a week."

```task
Weekly collection follow-up

Import   en-us
When     every Monday at 09:00
Use      invoices.xlsx as input, customers.xlsx as input, collection.xlsx as output, Send email

Do
  Open   invoices.xlsx
  Keep   Paid is no
  Keep   Due Date before today
  Add    days late: today - Due Date
  Match  with customers.xlsx by Customer Code
  Choose status
    "urgent"      when days late over 60
    "warning"     when days late over 30
    "reminder"    otherwise
  Call   it late invoices

  Sort   by days late, highest first
  Save   as collection.xlsx

  # only the invoices more than 30 days late get an e-mail
  Open   late invoices
  Keep   status is any of urgent, warning
  Total  Amount by Customer, E-mail as Amount
  Send email  once per E-mail every 7 days
    to        E-mail
    subject   "Payment reminder"
    body      "Dear {Customer}, you have {Amount} USD that is more than 30 days overdue."
    if empty  skip and tell me

Ask me   before Send email
```

Three places to notice:

- The `Total` line also has `E-mail`; without it the `Send email` step could not find the address.
- The message says "more than 30 days late" because `Keep` removed the newer delays. If it said "your total overdue
  debt", the task would run without an error but the customer would get wrong information.
- An invoice without a customer record enters the report, its e-mail is skipped and reported.

## 4. Writing your own part and reusing it

"Those that are so many days past due" is needed in many tasks. It is written once in `lib/collection.lib`:

```lib
Library collection

Step     Overdue
  due    column
  days   number
  late   new column
Do
  Keep   due before today
  Add    late: today - due
  Keep   late over days
```

The task only uses it:

```task
Invoices over 60 days late

Import   collection, en-us
Use      invoices.xlsx, very-late.xlsx

Do
  Open   invoices.xlsx
  Keep   Paid is no
  Overdue
    due    Due Date
    days   60
    late   days late
  Sort   by days late, highest first
  Save   as very-late.xlsx
```

## 5. Masking and sharing

> "I will hand the customer list to someone outside; the e-mail addresses must not show."

```task
Masked customer list

Import   masking, en-us
Use      customers.xlsx as input, shared.xlsx as output replacing old

Do
  Open   customers.xlsx
  Mask
    from   E-mail
    first  2
    last   4
    into   masked e-mail
  Only   Customer Code, Representative, masked e-mail
  Save   as shared.xlsx
```

Without the `Only` line the original `E-mail` column would stay in the file too.

## 6. Large job: the month end of a company

> "At the end of the month, tell every branch manager what their branch sold, earned and still has to collect."

Such a job is not one long task. It is six tasks of 40 to 50 lines, and each reads what the earlier ones have written. This is the last of them;
the others, their libraries and the data are in [samples/en/company/](../../samples/en/company/README.md).

```task
Month end 6: the report to the branches

# Last task of the month end. It puts the results of the tasks 1, 3 and 5 side
# by side, one line for each branch, and sends every manager the numbers of
# their own branch. Nothing is sent before you have said yes.
Import   share, en-us
When     every month on day 1 at 07:00
Use      month-sales.csv as input, target-by-branch.csv as input,
         overdue-by-branch.csv as input, branches.xlsx as input,
         month-report.xlsx as output, Send email

Do
  Open   month-sales.csv
  Summarize by Branch
    count         as Receipts
    total Profit  as Profit
  Match  with target-by-branch.csv by Branch
  Match  with overdue-by-branch.csv by Branch

  # a branch without late customers is not in the list of task 3
  Fill   Overdue with 0
  Fill   Overdue Invoices with 0
  PartOfAll
    amount   Sales
    percent  Share of Sales
  Choose Result
    "target reached"  when Reached at least 100
    "close to it"     when Reached at least 90
    "below target"    otherwise
  Sort   by Sales, highest first
  Save   as month-report.xlsx

  # the e-mail goes to the manager of the branch, once for each month
  Match  with branches.xlsx by Branch
  Send email  once per E-mail every 20 days
    to        E-mail
    subject   "Month end {Branch}: {Result}"
    body      "Dear {Manager}, {Branch} sold {Sales} USD against a target of {Target} USD and earned {Profit} USD. Still overdue: {Overdue} USD in {Overdue Invoices} invoices."
    if empty  stop

Ask me   before Send email
```

- The first three files come from other tasks. If one of them is missing, the task stops and names it.
- `PartOfAll` is a step of a library of the company, `lib/share.lib`; five of the six tasks use it.
- A branch without late customers has no row in `overdue-by-branch.csv`. Without the two `Fill` lines its manager would get an empty amount, and `if empty  stop` would stop the task.
