# Standard libraries

Every library is in its own folder: the definition `<name>/<name>.lib` and, if there is one, the Python driver `driver.py`. The name of the Python package is `kostur_libs`.

| Folder | What it adds | Driver |
|---|---|---|
| `csv` | `.csv` files; never imported | `csv` |
| `excel` | `.xlsx` files; never imported | `xlsx` |
| `email` | the `Email` step; writes a draft to the file `outbox.csv` | `outbox` |
| `smtp` | `Send email`; really sends; never imported | `smtp` |
| `regex` | `Rewrite`, `Extract` | `regex-replace`, `regex-extract` |
| `masking` | `Mask` | `mask` |
| `tr`, `en-us` | regional format | none |

**Adding a new library**

1. Write the file `libs/<name>/<name>.lib`. If it only uses steps that already exist, or if it is a `Format`, this is enough. A library with only `File` or `Channel` definitions needs no `Import` in a task.
2. If Python is needed, put `__init__.py` and `driver.py` in the same folder; add them to the `packages` list and the `kostur.drivers` section in `pyproject.toml`, then run `.venv/bin/pip install -e .`.
3. Add the definition to `docs/language/spec.md`, section 18; the tests check that the two are the same.

Libraries that belong to a single task do not go here but into the `lib/` folder next to the task (like `samples/en/library/lib/`).
