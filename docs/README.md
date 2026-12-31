# Documents of Koştur

> Status: 0.1 works: checking, trying out, debugging, running, approving later, scheduling (macOS and Linux) and the standard libraries are ready. Real e-mail is sent with `Import smtp`.

Setup and first try, from the root of the project:

```
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
.venv/bin/kostur dene samples/temel/borc-raporu.task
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
| [dil/spec.md](dil/spec.md) | who writes the interpreter | grammar, AST, types, behaviour of the verbs, error codes, conformance tests; **the binding source** |
| [dil/spec_tr.md](dil/spec_tr.md) | who writes the interpreter | the Turkish translation of `spec.md` |
| [dil/tanim.md](dil/tanim.md) | everyone | the language explained: rules, values, how it runs |
| [dil/fiiller.md](dil/fiiller.md) | everyone | how the 13 verbs of the core are written and what they do |
| [dil/kutuphaneler.md](dil/kutuphaneler.md) | who writes a library | `Import`, `Step`, `File`, `Native`; the ready libraries |
| [dil/hatalar.md](dil/hatalar.md) | everyone | error messages and their solutions |
| [dil/ornekler.md](dil/ornekler.md) | everyone | five examples: a report, e-mail, a combined job, a library of your own, masking |
| [../libs/](../libs/README.md) | who writes a library | the standard libraries and how to add one |
| [../samples/](../samples/README.md) | everyone | samples that run, sorted into categories |
| [skills/writing-kostur-tasks/SKILL.md](skills/writing-kostur-tasks/SKILL.md) | AI | a summary that is enough on its own to write a task |
| [superpowers/specs/](superpowers/specs/) | who develops the language | the design of the interpreter |
| [superpowers/plans/](superpowers/plans/) | who develops the language | the implementation plans |
| [MEMORY.md](MEMORY.md) | everyone | the decisions in force and their reasons |
| [SESSIONS.md](SESSIONS.md) | everyone | session notes |

When the language changes, `spec.md` is updated first, then `spec_tr.md`, `tanim.md`, `fiiller.md`, `kutuphaneler.md` and `SKILL.md`.

To use the skill in Claude Code, copy the folder `skills/writing-kostur-tasks` into the folder `.claude/skills/` of your project.
