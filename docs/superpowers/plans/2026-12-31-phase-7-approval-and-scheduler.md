# Koştur Phase 7: Held Approval and Scheduler Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [x]`) syntax for tracking.

**Goal:** A task can run while nobody is at the computer; what needs approval waits until the user approves exactly what was prepared.

**Architecture:** `kostur hazirla` computes the task, applies effects that need no approval and stores the rest under `.kostur/bekleyen/`.
`kostur onayla` shows the stored effects, asks, and applies them. `kostur zamanla` lets macOS `launchd` call `kostur hazirla` at the time in `When`.

**Tech Stack:** Python 3.11+ standard library, `launchd`; no program that stays open.

**Spec:** [docs/language/spec.md](../../language/spec.md), sections 2, 4, 12.2, 13.3, 14; each task changes the spec (English, then Turkish) before the code.

## Decisions

| Decision | Why |
|---|---|
| A scheduled run never sends; it prepares | "No e-mail without approval" stays true (chosen by the user, 2026-12-31) |
| The prepared messages and file bytes are stored, not recomputed at approval | the user approves what is shown, even if the Excel file has changed since |
| A new preparation of the same task replaces the waiting one | nobody receives last week's and this week's message together |
| If the `.task` or an imported `lib/` file changed since, approval stops (K510) | the effects no longer belong to the text the user reads |
| The send history is checked again at approval | a manual `calistir` in between must not lead to a second message |
| `When` gets a grammar; free text becomes an error (K113) | a time that is silently not understood would never run |
| `launchd`, only on macOS for now | runs after waking from sleep, needs no open program |

## Global Constraints

Those of phases 1-6. `kostur/scheduler/launchd.py` and `kostur/cli.py` are the only modules that may start processes; the rest stays WebAssembly-ready.
New files must reach the disk complete or not at all (`write_bytes` in `env.py`). Tests never call the real `launchctl`.

## Review Focus

- Approval interrupted halfway: the sent records are in the history and leave the waiting file; the rest can be approved again.
- Two runs of the same task at once: the second stops with a message, it does not mix the waiting files.
- The computer was off at the scheduled time: the run is missed; `kostur bekleyenler` shows the date of the last preparation.
- A task in Desktop, Documents or Downloads: macOS may refuse access to a background run; `zamanla` tries one run through `launchd` and reports it.
- The task fails while unattended: the error is stored and shown by `bekleyenler`; it is not only in a log nobody reads.

### Task 1: `When` grammar
**Files:** spec 2, 4, 5, 15; `kostur/ast.py`, `kostur/parser.py`, `kostur/explain.py`; tests `test_parser.py`
**Interfaces:** Produces `ast.When(days: str, day: int | None, hour: int, minute: int, line: int)`; `days` is `day`, `weekday`, `monday` … `sunday` or `month`.
- [x] Test: `every day at 09:00`, `every weekday at 09:00`, `every Monday at 9:05`, `every month on day 1 at 08:00` parse; case does not matter
- [x] Test: `every Monday`, `at 09:00`, `every Monday at 25:00`, `every month on day 31 at 08:00` give K113 with the four valid forms (days 1-28, so no month is skipped)
- [x] Implement; every sample and document still passes

### Task 2: Waiting effects
**Files:** spec 12.2, 13.3; create `kostur/pending.py`; modify `kostur/runner.py`; test `test_pending.py`
**Interfaces:** Produces `Pending(folder).save(task, digest, day, effects)`, `.read(task)`, `.remove(task)`; file `.kostur/bekleyen/<task file name>.json`, messages as fields + key + origin, files as base64.
- [x] Test: effects survive a round trip unchanged; an unreadable file gives K511 and nothing is sent
- [x] Test: `prepare` of the driver is not called while preparing, so a missing password does not stop an unattended run
- [x] Implement

### Task 3: `kostur hazirla`, `kostur onayla`, `kostur bekleyenler`
**Files:** spec 14, 15; `kostur/cli.py`, `kostur/compiler.py`; test `test_cli.py`, `test_pending.py`
- [x] Test: `hazirla` writes files that need no approval, sends nothing, reports how many effects wait
- [x] Test: `onayla` shows the preparation date and every message, sends after `e`, empties the waiting list; `h` discards after a second question
- [x] Test: Excel changed after preparation: the stored values are sent; task or library changed: K510, nothing sent
- [x] Test: a manual `calistir` in between: those records are skipped with B05
- [x] Test: without a terminal `onayla` changes nothing
- [x] Implement; every sample goes through `hazirla` + `onayla` in `test_samples.py` with the same result as `calistir`

### Task 4: `kostur zamanla`
**Files:** spec 14; create `kostur/scheduler/launchd.py`; `kostur/cli.py`; test `test_launchd.py`
**Interfaces:** `plist(task_path, when, command) -> bytes`; commands `zamanla <task>`, `zamanla --kaldir <task>`, `zamanla --liste`.
- [x] Test: the plist for each `When` form (`StartCalendarInterval`; weekday = five entries), with spaces and Turkish letters in the path
- [x] Test: a task without `When` or with errors is not scheduled; scheduling twice replaces the first
- [x] Test: `launchctl` is called through one replaceable function; its failure is a Turkish message
- [x] Implement; a notification tells the user that something waits, without names or amounts
- [ ] Try once on this computer with the user's consent, then remove it

### Task 5: Documents
**Files:** `docs/language/{tanim,hatalar}.md`, `SKILL.md`, `samples/README.md`, `docs/MEMORY.md`, `docs/SESSIONS.md`
- [x] `Zamanlayıcı yok` sentences are gone; what happens when the computer is off is written
