"""The pipeline: parse, load libraries, bind, check (spec 10.1), then compute."""
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from . import ast
from .bind import Binder, Bound
from .check import CheckContext, check_rules, check_schemas
from .engine import EMPTY_TABLE, RunContext, Stopped, compute
from .errors import Fault, Report
from .library import Libraries
from .parser import parse_library, parse_task
from .program import Program
from .sources import Sources, read_table
from .values import TR, RelativeDay


@dataclass(frozen=True)
class Host:
    """Everything the core needs from outside."""
    env: Any
    drivers: dict  # name -> Driver
    standard: Any  # names(), read(name) -> bytes | None


@dataclass
class Compiled:
    program: Program
    report: Report
    sources: Sources
    libs: tuple = ()  # the lib/ files that were read

    @property
    def ok(self):
        return not self.report.errors


def compile_task(data, host, with_data=True):
    """Runs every check stage. With `with_data=False` no data file is read."""
    report = Report()
    task, found = parse_task(data)
    for diagnostic in found:
        report.add(diagnostic.line, diagnostic.code, diagnostic.message)
    libraries = Libraries(host.env, host.standard, host.drivers, report)
    scope, formats = libraries.task_scope(task.imports)
    if len(formats) > 1:
        report.add(task.imports[0].line, "K604", f"Only one regional format can be imported: {', '.join(formats)}.")
    fmt = next(iter(formats.values()), TR)
    binder = Binder(libraries, report)
    program = Program(task, binder.steps(task.steps, scope), libraries.file_types, fmt)
    if not libraries.broken:
        for reference in task.imports:
            if reference.name not in binder.used and reference.name not in formats and not _hidden_use(program):
                report.add(reference.line, "U01", f"{reference.name} in the Import line is never used.")
    check_rules(program, host.env, report)
    sources = Sources(host.env, libraries.file_types, fmt)
    check_schemas(program.steps, CheckContext(report, sources if with_data else None, task.problems))
    return Compiled(program, report, sources, tuple(sorted(libraries.files)))


def _hidden_use(program):
    """After an invalid step nobody knows what it would have used."""
    return any(isinstance(step, ast.Invalid) for step in program.steps)


def compute_task(compiled, host, observe=None, show=None):
    """The context with the queued effects, or None after a run-time error."""
    ctx = RunContext(compiled.program, compiled.sources, compiled.report, host.env, host.env.today(), show or (lambda table: None))
    try:
        compute(compiled.program.steps, EMPTY_TABLE, ctx, observe)
    except Stopped:
        return None
    return ctx


def describe_file(file, host, format_name=None):
    """(Table, Schema, notices, Format) of a data file, using the standard file types."""
    libraries = Libraries(host.env, host.standard, host.drivers, Report())
    scope, formats = libraries.task_scope([ast.Reference(n, 0) for n in host.standard.names() if not libraries.only_file_types(n)])
    if format_name and format_name not in formats:
        _, formats = libraries.task_scope([ast.Reference(format_name, 0)])
        if format_name not in formats:
            raise Fault("K601", f"There is no library that defines a regional format named '{format_name}'.")
    fmt = formats[format_name] if format_name else TR
    extension = file.rsplit(".", 1)[-1].lower()
    libraries.find_file_type(extension, scope, 0)
    _, reader, _ = libraries.file_types.get(extension, (None, None, None))
    if reader is None:
        raise Fault("K401", f"{file}: this file type is not known. The known ones: {libraries.known_file_types(scope)}")
    return *read_table(file, host.env, reader, fmt), fmt


def check_library(data, name, host):
    """Checks a library on its own (spec 16.7)."""
    report = Report()
    library, found = parse_library(data, f"{name}.lib")
    for diagnostic in found:
        report.add(diagnostic.line, diagnostic.code, diagnostic.message)
    libraries = Libraries(host.env, host.standard, host.drivers, report)
    if host.env.exists(f"lib/{name}.lib") and host.standard.read(name) is not None:
        report.add(1, "K607", f"'{name}' is the name of a standard library; give your own file another name.")
    libraries.loading.append(name)
    _, scope = libraries.define(library, f"{name}.lib")
    for step in library.steps:
        if isinstance(step.body, ast.Native):
            continue
        binder = Binder(libraries, report)
        binder.calls.append(step.name)
        body = binder.steps(step.body, scope, {p.name: _sample(p) for p in step.params})
        check_schemas(body, CheckContext(report, None))
    return report


def _sample(param):
    """A stand-in value: columns stand for themselves, constants for any value of the type."""
    samples = {"text": "metin", "number": Decimal(1), "date": RelativeDay(0), "yes/no": True}
    if param.type in ("column", "new column"):
        return Bound(param.type, ast.Name.of(param.name, bracketed=True))
    if param.type == "pattern":
        return Bound("pattern", None)
    return Bound(param.type, ast.Literal(samples[param.type], param.name, given=True))
