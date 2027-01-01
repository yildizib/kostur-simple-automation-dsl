# Example tasks

The columns used in the examples:

| File | Columns |
|---|---|
| `faturalar.xlsx` | `Fatura No` (text), `Müşteri Kodu` (text), `Tutar` (number), `Son Ödeme` (date), `Ödendi` (yes/no) |
| `musteriler.xlsx` | `Müşteri Kodu` (text), `Müşteri` (text), `E-posta` (text), `Temsilci` (text) |

## 1. Report: who owes the most

> "Add up the unpaid invoices by customer code, sort from large to small, save to Excel."

```task
Unpaid total by customer

Import   excel
Use      faturalar.xlsx, borclar.xlsx

Do
  Open   faturalar.xlsx
  Keep   Ödendi is no
  Total  Tutar by Müşteri Kodu
  Sort   by Tutar, highest first
  Save   as borclar.xlsx
```

## 2. Reminder: one e-mail for every invoice

> "Write to the customer once for every invoice that is past due."

```task
Late invoice reminders

Import   excel, email
When     every weekday at 09:00
Use      faturalar.xlsx, musteriler.xlsx, Email

Do
  Open   faturalar.xlsx
  Keep   Ödendi is no
  Keep   Son Ödeme before today
  Match  with musteriler.xlsx by Müşteri Kodu
  Email  once per Fatura No
    to       E-posta
    subject  "Ödeme hatırlatması: {Fatura No}"
    body     "Sayın {Müşteri}, {Fatura No} numaralı {Tutar} TL faturanızın vadesi geçti."

Ask me   before Email
Problem  E-posta is empty: skip and tell me
```

## 2b. One e-mail per customer with every invoice

> "Write to each customer once and list all their unpaid invoices in the same e-mail."

```task
One reminder per customer, listing every unpaid invoice

Import   excel, email
Use      faturalar.xlsx, musteriler.xlsx, Email

Do
  Open   faturalar.xlsx
  Keep   Ödendi is no
  Match  with musteriler.xlsx by Müşteri Kodu
  Add    Kalem: "{Fatura No} - {Tutar} TL - son ödeme {Son Ödeme}"
  Join   Kalem by Müşteri, E-posta
  Email  once per E-posta
    to       E-posta
    subject  "Ödenmemiş faturalarınız"
    body     "Sayın {Müşteri}, ödenmemiş faturalarınız:\n{Kalem}"

Ask me   before Email
Problem  E-posta is empty: skip and tell me
```

`Join` puts the `Kalem` lines of one customer below each other; `E-posta` is in the `by` list so the e-mail step can still use it.

## 3. Combined job: weekly collection follow-up

> "Split the late ones by urgency and report them. Write to those past 30 days at most once a week."

```task
Weekly collection follow-up

Import   excel, email
When     every Monday at 09:00
Use      faturalar.xlsx, musteriler.xlsx, tahsilat.xlsx, Email

Do
  Open   faturalar.xlsx
  Keep   Ödendi is no
  Keep   Son Ödeme before today
  Add    gecikme: today - Son Ödeme
  Match  with musteriler.xlsx by Müşteri Kodu
  Choose durum
    "acil"        when gecikme over 60
    "uyarı"       when gecikme over 30
    "hatırlatma"  otherwise
  Call   it geciken faturalar

  Sort   by gecikme, highest first
  Save   as tahsilat.xlsx

  # yalnızca 30 günü geçenlere yazılır
  Open   geciken faturalar
  Keep   durum is acil or durum is uyarı
  Total  Tutar by Müşteri, E-posta
  Email  once per E-posta every 7 days
    to       E-posta
    subject  "Ödeme hatırlatması"
    body     "Sayın {Müşteri}, 30 günden fazla gecikmiş {Tutar} TL ödemeniz var."

Ask me   before Email
Problem  E-posta is empty: skip and tell me
```

Three places to notice:

- The `Total` line also has `E-posta`; without it the `Email` step could not find the address.
- The message says "more than 30 days late" because `Keep` removed the newer delays. If it said "your total overdue
  debt", the task would run without an error but the customer would get wrong information.
- An invoice without a customer record enters the report, its e-mail is skipped and reported.

## 4. Writing your own part and reusing it

"Those that are so many days past due" is needed in many tasks. It is written once in `lib/tahsilat.lib`:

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

The task only uses it:

```task
Invoices over 60 days late

Import   excel, tahsilat
Use      faturalar.xlsx, cok-gecikenler.xlsx

Do
  Open   faturalar.xlsx
  Keep   Ödendi is no
  Overdue
    due    Son Ödeme
    days   60
    late   gecikme
  Sort   by gecikme, highest first
  Save   as cok-gecikenler.xlsx
```

## 5. Masking and sharing

> "I will hand the customer list to someone outside; the e-mail addresses must not show."

```task
Masked customer list

Import   excel, maskeleme
Use      musteriler.xlsx, paylasim.xlsx

Do
  Open   musteriler.xlsx
  Mask
    from   E-posta
    first  2
    last   4
    into   maskeli e-posta
  Only   Müşteri Kodu, Temsilci, maskeli e-posta
  Save   as paylasim.xlsx
```

Without the `Only` line the original `E-posta` column would stay in the file too.
