# The month end of a company

Six tasks close a month of an invented company with six branches. Each of them is short enough to read before you let it run.
They run in the order of their numbers, because a task reads files that an earlier one has written.

| Task | What you learn from it | Reads | Writes |
|---|---|---|---|
| `1-satışlar.task` | what each branch sold and earned | `every .csv in satışlar`, `ürünler.xlsx` | `ay-satışları.csv`, `şubeye-göre-satış.xlsx` |
| `2-ödemeler.task` | which invoices are paid, and how much money is still open | `ödemeler.csv`, `faturalar.xlsx` | `fatura-durumu.csv`, `ödeme-kontrolü.xlsx` |
| `3-gecikenler.task` | which customers are late, how late, and what to do next | `fatura-durumu.csv`, `müşteriler.xlsx` | `geciken-müşteriler.xlsx`, `şubeye-göre-geciken.csv` |
| `4-ürünler.task` | which products and groups earn money | `ay-satışları.csv` | `ürün-kârı.xlsx`, `zayıf-ürünler.xlsx`, `grup-kârı.xlsx` |
| `5-hedefler.task` | who reached the target, and the bonus | `ay-satışları.csv`, `hedefler.xlsx` | `primler.xlsx`, `şubeye-göre-hedef.csv` |
| `6-ay-raporu.task` | how each branch did, all in one table | `ay-satışları.csv`, `şubeye-göre-hedef.csv`, `şubeye-göre-geciken.csv`, `şubeler.xlsx` | `ay-raporu.xlsx` |

Only the last task sends something: one e-mail to the manager of each branch, and only after you have read the list and said yes. If it runs again on the same day, it sends nothing.

## The libraries

| Library | What its steps do | Used by |
|---|---|---|
| `lib/satis.lib` | what was really earned with a sale | `1-satışlar.task` |
| `lib/bakiye.lib` | what is still open of an invoice | `lib/kapanis.lib` |
| `lib/kapanis.lib` | what is overdue on a day; uses the library above | `3-gecikenler.task` |
| `lib/pay.lib` | how big a part is, in percent, of the whole or of its group | `1-satışlar.task`, `2-ödemeler.task`, `3-gecikenler.task`, `4-ürünler.task`, `6-ay-raporu.task` |
| `lib/hedef.lib` | how much of a target was reached | `5-hedefler.task` |

## Trying it

From the root of the project, one line for each task:

```
.venv/bin/kostur run samples/tr/şirket/1-satışlar.task
.venv/bin/kostur run samples/tr/şirket/2-ödemeler.task
.venv/bin/kostur run samples/tr/şirket/3-gecikenler.task
.venv/bin/kostur run samples/tr/şirket/4-ürünler.task
.venv/bin/kostur run samples/tr/şirket/5-hedefler.task
.venv/bin/kostur run samples/tr/şirket/6-ay-raporu.task
```

`run` needs `email.toml` in this folder for the last task; [how to write it](../../README.md#real-sending). `try` shows the e-mails without it and sends nothing, but the files of the earlier tasks must be there.

The tasks look at `last month`, and the data covers October to December 2026. Run in January 2027 they close December; in another month they find no sales.
