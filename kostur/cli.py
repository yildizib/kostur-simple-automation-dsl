"""The `kostur` command (spec 14). Exit codes: 0 success, 1 task error, 2 wrong usage."""
import argparse
import shlex
import sys
from importlib.metadata import entry_points
from pathlib import Path

from . import approval, pending, scheduler
from .compiler import Host, check_library, compile_task, compute_task, describe_file
from .env import LocalEnvironment
from .errors import Fault
from .explain import explain, when_text
from .permission import permission_of
from .runner import EffectRunner
from .schema import TYPE_NAMES
from .table import format_table
from .values import canonical
from .trace import DebugTrace, Trace, describe_effects


class NoLibraries:
    def names(self):
        return []

    def read(self, name):
        return None


def installed_host(folder):
    """The host for a folder, with the drivers and libraries of the installed packages."""
    drivers = {}
    for point in entry_points(group="kostur.drivers"):
        try:
            drivers[point.name] = point.load()
        except ImportError as error:
            print(f"Warning: the driver '{point.name}' could not be loaded: {error}", file=sys.stderr)
    standard = next((point.load() for point in entry_points(group="kostur.libraries")), NoLibraries())
    return Host(LocalEnvironment(folder), drivers, standard)


def _print_report(report):
    for diagnostic in report.sorted():
        print(diagnostic, file=sys.stderr if diagnostic.is_error else sys.stdout)


def _summary(report):
    print(f"\nErrors found: {len(report.errors)}. The task was not run.", file=sys.stderr)
    return 1


def check(path, options):
    if path.suffix == ".lib":
        folder = path.parent.parent if path.parent.name == "lib" else path.parent
        report = check_library(path.read_bytes(), path.stem, installed_host(folder))
    else:
        report = compile_task(path.read_bytes(), installed_host(path.parent)).report
    _print_report(report)
    if report.errors:
        print(f"\nErrors found: {len(report.errors)}.", file=sys.stderr)
        return 1
    print("No errors.")
    return 0


def explain_task(path, options):
    host = installed_host(path.parent)
    compiled = compile_task(path.read_bytes(), host, with_data=False)
    print(explain(compiled.program, host.env.today()))
    if compiled.ok:
        return 0
    print()
    _print_report(compiled.report)
    return 1


def _compute(host, path, make_trace):
    """(compiled, ctx, trace); ctx is None if anything failed."""
    compiled = compile_task(path.read_bytes(), host)
    if not compiled.ok:
        _print_report(compiled.report)
        _summary(compiled.report)
        return compiled, None, None
    fmt, show = compiled.program.fmt, host.env.show
    trace = make_trace(host.env, fmt)
    ctx = compute_task(compiled, host, trace, lambda table: show(format_table(table, fmt)))
    if ctx is None:
        print()
        _print_report(compiled.report)
        print("\nThe task stopped; no file was written and nothing was sent.", file=sys.stderr)
    return compiled, ctx, trace


def _rehearse(path, make_trace):
    host = installed_host(path.parent)
    compiled, ctx, trace = _compute(host, path, make_trace)
    if isinstance(trace, DebugTrace):
        trace.finish()
    if ctx is None:
        return 1
    print("\nIf it had run:")
    print(describe_effects(ctx.effects, host.env))
    if compiled.report.found:
        print("\nNotices:")
        _print_report(compiled.report)
    print("\nThis was a rehearsal; nothing changed.")
    return 0


def try_(path, options):
    return _rehearse(path, lambda env, fmt: Trace(env.show, env.today()))


def debug(path, options):
    interactive = sys.stdin.isatty()

    def make(env, fmt):
        pause = (lambda: env.ask("Press Enter to continue ")) if interactive else (lambda: None)
        return DebugTrace(env.show, env.today(), fmt, pause, options.watch)
    return _rehearse(path, make)


def _fail(fault):
    print(f"{fault.message} [{fault.code}]", file=sys.stderr)
    return 1


def _finish(runner, good, report, seen):
    """What the runner reported since `seen`, and what it did."""
    for diagnostic in report.sorted():
        if diagnostic not in seen:
            print(diagnostic, file=sys.stderr if diagnostic.is_error else sys.stdout)
    print("\nDone:" if runner.done else "\nNo file was written and nothing was sent.")
    for done in runner.done:
        print(f"- {done}")
    return 0 if good else 1


def run(path, options):
    host = installed_host(path.parent)
    try:
        host.env.lock()
        compiled, ctx, _ = _compute(host, path, lambda env, fmt: None)
        if ctx is None:
            return 1
        _print_report(compiled.report)
        program = compiled.program
        permission = permission_of(host.env, path.name, compiled.data, program.task, compiled.libs, program.fmt)
        runner = EffectRunner(program, ctx, host.env, permission)
        seen = set(compiled.report.found)
        return _finish(runner, runner.apply(ctx.effects), compiled.report, seen)
    except Fault as fault:
        return _fail(fault)
    finally:
        host.env.unlock()


def _notify(title, text):
    try:
        system = scheduler.current()
        if system is None:
            raise OSError("this system has no notifications")
        system.notify(title, text)
    except Exception as error:
        print(f"Warning: the notification could not be shown: {error}", file=sys.stderr)


def prepare(path, options):
    host = installed_host(path.parent)
    try:
        waiting = approval.prepare(path.name, path.read_bytes(), host)
        older = pending.older(pending.read(host.env, path.name, host.drivers))
    except Fault as fault:
        if options.notify:
            _notify(path.name, "The preparation failed.")
        return _fail(fault)
    finally:
        host.env.unlock()
    for text in waiting.notices:
        print(text)
    if waiting.failure:
        print("The preparation failed; nothing was sent.", file=sys.stderr)
        for text in waiting.failure:
            print(text, file=sys.stderr)
        result = "The preparation failed."
    else:
        print("\nPrepared:" if waiting.effects or waiting.unasked.sent else "")
        print("\n".join(pending.summary(waiting)))
        result = f"Actions waiting for your approval: {len(waiting.effects)}." if waiting.effects else "Nothing is waiting for approval."
        if waiting.unasked.sent:
            result = f"Sent without a question: {len(waiting.unasked.sent)}. To see to whom: kostur pending. {result}"
        if waiting.unasked.stopped:
            result = f"The sending stopped. {result}"
    if older:
        print("\nStill waiting from before:")
        print("\n".join(_dated(one) for one in older))
        result += f" From before: {sum(len(one.effects) for one in older)}."
    if options.notify:
        _notify(waiting.title, result)
    return 1 if waiting.failure or waiting.unasked.stopped else 0


def approve(path, options):
    host = installed_host(path.parent)
    try:
        runner, good = approval.approve(path.name, path.read_bytes(), host)
        return _finish(runner, good, runner.ctx.report, set())
    except Fault as fault:
        return _fail(fault)
    except approval.NotReady as problem:
        print(problem, file=sys.stderr)
        return 1
    finally:
        host.env.unlock()


def _dated(waiting):
    day = canonical(waiting.day, waiting.fmt)
    return "\n".join(f"- {effect.title()} (prepared on {day})" for effect in waiting.effects)


def pending_tasks(folder, options):
    host = installed_host(folder)
    bad = 0
    for name in pending.names(host.env):
        try:
            found = pending.read(host.env, name, host.drivers)
        except Fault as fault:
            print(f"{name}: {fault.message} [{fault.code}]", file=sys.stderr)
            bad = 1
            continue
        waiting, older = found[-1], pending.older(found)
        print(f"{name} (prepared on {canonical(waiting.day, waiting.fmt)})")
        if waiting.failure or waiting.effects or waiting.unasked != pending.Unasked() or not older:
            print("\n".join(f"  {line}" for line in pending.summary(waiting)))
        for one in older:
            print("\n".join(f"  {line}" for line in _dated(one).splitlines()))
    return bad


def columns(path, options):
    host = installed_host(path.parent)
    try:
        table, schema, notices, _ = describe_file(path.name, host, options.format)
    except Fault as fault:
        print(f"{fault.message} [{fault.code}]", file=sys.stderr)
        return 1
    print(f"{path.name}: rows: {len(table.rows)}, columns: {len(table.columns)}\n")
    width = max(map(len, table.columns), default=0)
    for column in table.columns:
        empty = sum(row.values[column] is None for row in table.rows)
        note = f", empty cells: {empty}" if empty else ""
        mixed = f" ({schema.examples[column]})" if column in schema.examples else ""
        print(f"  {column.ljust(width)}  {TYPE_NAMES[schema.types[column]]}{note}{mixed}")
    for code, message in notices:
        print(f"{message} [{code}]")
    return 0


SCHEDULE_USAGE = "Usage: kostur schedule <task> | kostur schedule --remove <task> | kostur schedule --list"


def _schedule_form_ok(options):
    """Exactly one form: a task, --remove with a task, or --list alone."""
    if options.list:
        return options.path is None and not options.remove
    return options.path is not None


def schedule(path, options):
    system = scheduler.current()
    if system is None:
        print("Scheduling works only on macOS and Linux.", file=sys.stderr)
        return 1
    if system.problem():
        print(system.problem(), file=sys.stderr)
        return 1
    if options.list:
        return _list_schedules(system)
    # One name per task: the folder without links, but not the task itself, whose data lies next to it.
    absolute = path.parent.resolve() / path.name
    if options.remove:
        return _unschedule(system, absolute)
    return _schedule(system, absolute)


def _schedule(system, path):
    if not path.is_file():
        print(f"File not found: {path}", file=sys.stderr)
        return 2
    if path.suffix != ".task":
        print(f"Expected a .task file: {path}", file=sys.stderr)
        return 2
    compiled = compile_task(path.read_bytes(), installed_host(path.parent))
    if not compiled.ok:
        _print_report(compiled.report)
        return _summary(compiled.report)
    task = compiled.program.task
    if task.when is None:
        print("This task has no When line; add one to schedule it, for example: When every Monday at 09:00", file=sys.stderr)
        return 1
    try:
        system.schedule(path, task.title or path.name, task.when)
    except Fault as fault:
        return _fail(fault)
    print(f"Scheduled: {task.title or path.name}, {when_text(task.when)}.")
    if task.unasked:
        print("At that time the task sends without a question to the addresses you approved, "
              f"at most {task.unasked.limit} in one run; everything else waits.")
    else:
        print("At that time the task is only prepared; nothing is sent and nothing is asked.")
    print(f"To approve the prepared actions: kostur approve {shlex.quote(str(path))}")
    print(system.MISSED)
    warning = system.warning(path)
    if warning:
        print(warning)
    return 0


def _unschedule(system, path):
    if system.unschedule(path):
        print(f"Schedule removed: {path}")
        return 0
    print(f"This task has no schedule: {path}", file=sys.stderr)
    return 1


def _list_schedules(system):
    found = system.scheduled()
    if not found:
        print("No task is scheduled.")
        return 0
    for task, title, text in found:
        note = "" if task.is_file() else " (file missing)"
        print(f"{title}: {text}, {task}{note}")
    return 0


def _parser():
    parser = argparse.ArgumentParser(prog="kostur", description="Checks and runs Kostur tasks.")
    commands = parser.add_subparsers(dest="command", required=True, metavar="<command>")
    table = (("check", check, "checks a task or a library"), ("explain", explain_task, "describes the task in plain sentences"),
             ("try", try_, "rehearses the task without changing anything"), ("debug", debug, "shows the table step by step"),
             ("run", run, "runs the task; asks before it sends"),
             ("prepare", prepare, "prepares the task when nobody is there; keeps what needs approval waiting"),
             ("approve", approve, "shows the prepared actions, asks, and does them"),
             ("columns", columns, "lists the columns of a data file"))
    for name, function, text in table:
        command = commands.add_parser(name, help=text, description=text)
        command.add_argument("path", type=Path, metavar="<file>")
        command.set_defaults(run=function)
        if function is prepare:
            command.add_argument("--notify", action="store_true", help="also shows the result as a system notification")
        if function is debug:
            command.add_argument("--watch", metavar="<value>", help="watches the rows that carry this value")
        if function is columns:
            command.add_argument("--format", metavar="<library>", help="region format, for example en-us")
    text = "lists the tasks that were prepared and wait for approval"
    command = commands.add_parser("pending", help=text, description=text)
    command.add_argument("path", type=Path, metavar="<folder>", nargs="?", default=Path("."))
    command.set_defaults(run=pending_tasks)
    text = "puts a task on the system schedule, removes it from the schedule, or lists the schedule"
    command = commands.add_parser("schedule", help=text, description=text)
    command.add_argument("path", type=Path, metavar="<file>", nargs="?")
    command.add_argument("--remove", action="store_true", help="removes the schedule of the task; the task file may be gone")
    command.add_argument("--list", action="store_true", help="lists the scheduled tasks")
    command.set_defaults(run=schedule)
    return parser


def main(argv=None):
    options = _parser().parse_args(argv)
    if options.run is schedule:
        if not _schedule_form_ok(options):
            print(SCHEDULE_USAGE, file=sys.stderr)
            return 2
        return schedule(options.path, options)
    if options.run is pending_tasks:
        if not options.path.is_dir():
            print(f"Folder not found: {options.path}", file=sys.stderr)
            return 2
    elif not options.path.is_file():
        print(f"File not found: {options.path}", file=sys.stderr)
        if options.run is prepare and options.notify:  # a scheduled task was moved or deleted
            _notify(options.path.name, "The task file was not found; nothing was prepared.")
        return 2
    suffixes = (".task", ".lib") if options.run is check else (".task",)
    if options.run not in (columns, pending_tasks) and options.path.suffix not in suffixes:
        print(f"Expected a .task file: {options.path}", file=sys.stderr)
        return 2
    try:
        return options.run(options.path, options)
    except KeyboardInterrupt:
        print("\nStopped.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
