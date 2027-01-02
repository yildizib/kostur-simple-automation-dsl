# The month end of a company

Six tasks close a month of an invented company with six branches. Each of them is short enough to read before you let it run.
They run in the order of their numbers, because a task reads files that an earlier one has written.

| Task | What you learn from it | Reads | Writes |
|---|---|---|---|
| `1-sales.task` | what each branch sold and earned | `every .csv in sales`, `products.xlsx` | `month-sales.csv`, `sales-by-branch.xlsx` |
| `2-payments.task` | which invoices are paid, and how much money is still open | `payments.csv`, `invoices.xlsx` | `invoice-state.csv`, `payment-check.xlsx` |
| `3-overdue.task` | which customers are late, how late, and what to do next | `invoice-state.csv`, `customers.xlsx` | `overdue-customers.xlsx`, `overdue-by-branch.csv` |
| `4-products.task` | which products and groups earn money | `month-sales.csv` | `product-profit.xlsx`, `weak-products.xlsx`, `group-profit.xlsx` |
| `5-targets.task` | who reached the target, and the bonus | `month-sales.csv`, `targets.xlsx` | `bonus.xlsx`, `target-by-branch.csv` |
| `6-month-report.task` | how each branch did, all in one table | `month-sales.csv`, `target-by-branch.csv`, `overdue-by-branch.csv`, `branches.xlsx` | `month-report.xlsx` |

Only the last task sends something: one e-mail to the manager of each branch, and only after you have read the list and said yes. If it runs again on the same day, it sends nothing.

## The libraries

| Library | What its steps do | Used by |
|---|---|---|
| `lib/sales.lib` | what was really earned with a sale | `1-sales.task` |
| `lib/balance.lib` | what is still open of an invoice | `lib/closing.lib` |
| `lib/closing.lib` | what is overdue on a day; uses the library above | `3-overdue.task` |
| `lib/share.lib` | how big a part is, in percent, of the whole or of its group | `1-sales.task`, `2-payments.task`, `3-overdue.task`, `4-products.task`, `6-month-report.task` |
| `lib/target.lib` | how much of a target was reached | `5-targets.task` |

## Trying it

From the root of the project, one line for each task:

```
.venv/bin/kostur run samples/en/company/1-sales.task
.venv/bin/kostur run samples/en/company/2-payments.task
.venv/bin/kostur run samples/en/company/3-overdue.task
.venv/bin/kostur run samples/en/company/4-products.task
.venv/bin/kostur run samples/en/company/5-targets.task
.venv/bin/kostur run samples/en/company/6-month-report.task
```

`run` needs `email.toml` in this folder for the last task; [how to write it](../../README.md#real-sending). `try` shows the e-mails without it and sends nothing, but the files of the earlier tasks must be there.

The tasks look at `last month`, and the data covers October to December 2026. Run in January 2027 they close December; in another month they find no sales.
