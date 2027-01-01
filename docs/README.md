# Documents of Koştur

> Status: 0.1 works: checking, trying out, debugging, running, approving later, scheduling (macOS and Linux) and the standard libraries are ready. `Draft email` shows or writes e-mails, `Send email` really sends them.

Setup and first try, from the root of the project:

```
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
.venv/bin/kostur try samples/en/basics/debt-report.task
```

While developing:

| Command | What does it do? |
|---|---|
| `sh checks/setup.sh` | prepares the environment `.venv`; run it again when a dependency changes |
| `.venv/bin/pytest` | all tests |
| `.venv/bin/python checks/run_tests.py tests/test_samples.py::test_sample` | all sample tasks, each on its own line |
| `.venv/bin/python -m build` | builds the package into the folder `dist/` |
| `.venv/bin/python checks/run_tests.py tests/installed_package.py` | installs the package into a clean environment and tries it; needs the internet |
| `.venv/bin/python checks/run_coverage.py 80` | the coverage of the tests |

The commands of all checks are in `.devflow/config.yml`.

| Document | For whom? | What is in it? |
|---|---|---|
| [language/spec.md](language/spec.md) | who writes the interpreter | grammar, AST, types, behaviour of the verbs, error codes, conformance tests; **the binding source** |
| [language/overview.md](language/overview.md) | everyone | the language explained: rules, values, how it runs |
| [language/verbs.md](language/verbs.md) | everyone | how the 13 verbs of the core are written and what they do |
| [language/libraries.md](language/libraries.md) | who writes a library | `Import`, `Step`, `File`, `Native`; the ready libraries |
| [language/errors.md](language/errors.md) | everyone | error messages and their solutions |
| [language/examples.md](language/examples.md) | everyone | six examples: a report, e-mail, a combined job, a library of your own, masking, the month end of a company |
| [../libs/](../libs/README.md) | who writes a library | the standard libraries and how to add one |
| [../samples/](../samples/README.md) | everyone | samples that run, sorted into categories |
| [skills/writing-kostur-tasks/SKILL.md](skills/writing-kostur-tasks/SKILL.md) | AI | a summary that is enough on its own to write a task |
| [superpowers/specs/](superpowers/specs/) | who develops the language | the design of the interpreter |
| [superpowers/plans/](superpowers/plans/) | who develops the language | the implementation plans |
| [MEMORY.md](MEMORY.md) | everyone | the decisions in force and their reasons |
| [SESSIONS.md](SESSIONS.md) | everyone | session notes |

When the language changes, `spec.md` is updated first, then `overview.md`, `verbs.md`, `libraries.md` and `SKILL.md`.

To use the skill in Claude Code, copy the folder `skills/writing-kostur-tasks` into the folder `.claude/skills/` of your project.
