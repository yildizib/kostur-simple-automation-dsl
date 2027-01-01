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

Import   excel, en-us
Use      invoices.xlsx, debts.xlsx

Do
  Open   invoices.xlsx
  Keep   Paid is no
  Total  Amount by Customer Code as Amount
  Sort   by Amount, highest first
  Save   as debts.xlsx
```

## 2. Reminder: one e-mail for every invoice

> "Write to the customer once for every invoice that is past due."

```task
Late invoice reminders

Import   excel, email, en-us
When     every weekday at 09:00
Use      invoices.xlsx, customers.xlsx, Email

Do
  Open   invoices.xlsx
  Keep   Paid is no
  Keep   Due Date before today
  Match  with customers.xlsx by Customer Code
  Email  once per Invoice No
    to       E-mail
    subject  "Payment reminder: {Invoice No}"
    body     "Dear {Customer}, your invoice {Invoice No} of {Amount} USD is overdue."

Ask me   before Email
Problem  E-mail is empty: skip and tell me
```

## 2b. One e-mail per customer with every invoice

> "Write to each customer once and list all their unpaid invoices in the same e-mail."

```task
One reminder per customer, listing every unpaid invoice

Import   excel, email, en-us
Use      invoices.xlsx, customers.xlsx, Email

Do
  Open   invoices.xlsx
  Keep   Paid is no
  Match  with customers.xlsx by Customer Code
  Add    Item: "{Invoice No} - {Amount} USD - due {Due Date}"
  Join   Item by Customer, E-mail
  Email  once per E-mail
    to       E-mail
    subject  "Your unpaid invoices"
    body     "Dear {Customer}, your unpaid invoices:\n{Item}"

Ask me   before Email
Problem  E-mail is empty: skip and tell me
```

`Join` puts the `Item` lines of one customer below each other; `E-mail` is in the `by` list so the e-mail step can still use it.

## 3. Combined job: weekly collection follow-up

> "Split the late ones by urgency and report them. Write to those past 30 days at most once a week."

```task
Weekly collection follow-up

Import   excel, email, en-us
When     every Monday at 09:00
Use      invoices.xlsx as input, customers.xlsx as input, collection.xlsx as output, Email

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
  Email  once per E-mail every 7 days
    to       E-mail
    subject  "Payment reminder"
    body     "Dear {Customer}, you have {Amount} USD that is more than 30 days overdue."

Ask me   before Email
Problem  E-mail is empty: skip and tell me
```

Three places to notice:

- The `Total` line also has `E-mail`; without it the `Email` step could not find the address.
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

Import   excel, collection, en-us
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

Import   excel, masking, en-us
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
