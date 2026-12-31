"""The `kostur` command (spec 14). Exit codes: 0 success, 1 task error, 2 wrong usage."""
import argparse
import sys
from importlib.metadata import entry_points
from pathlib import Path

from .compiler import Host, check_library, compile_task, compute_task, describe_file
from .env import LocalEnvironment
from .errors import Fault
from .explain import explain
from .runner import EffectRunner
from .schema import TURKISH
from .table import format_table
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
            print(f"Uyarı: '{point.name}' sürücüsü yüklenemedi: {error}", file=sys.stderr)
    standard = next((point.load() for point in entry_points(group="kostur.libraries")), NoLibraries())
    return Host(LocalEnvironment(folder), drivers, standard)


def _print_report(report):
    for diagnostic in report.sorted():
        print(diagnostic, file=sys.stderr if diagnostic.is_error else sys.stdout)


def _summary(report):
    print(f"\n{len(report.errors)} hata bulundu, görev çalıştırılmadı.", file=sys.stderr)
    return 1


def kontrol(path, options):
    if path.suffix == ".lib":
        folder = path.parent.parent if path.parent.name == "lib" else path.parent
        report = check_library(path.read_bytes(), path.stem, installed_host(folder))
    else:
        report = compile_task(path.read_bytes(), installed_host(path.parent)).report
    _print_report(report)
    if report.errors:
        print(f"\n{len(report.errors)} hata bulundu.", file=sys.stderr)
        return 1
    print("Hata yok.")
    return 0


def acikla(path, options):
    compiled = compile_task(path.read_bytes(), installed_host(path.parent), with_data=False)
    print(explain(compiled.program))
    if compiled.ok:
        return 0
    print()
    _print_report(compiled.report)
    return 1


def _compute(path, make_trace):
    """(compiled, host, ctx, trace); ctx is None if anything failed."""
    host = installed_host(path.parent)
    compiled = compile_task(path.read_bytes(), host)
    if not compiled.ok:
        _print_report(compiled.report)
        _summary(compiled.report)
        return compiled, host, None, None
    fmt, show = compiled.program.fmt, host.env.show
    trace = make_trace(host.env, fmt)
    ctx = compute_task(compiled, host, trace, lambda table: show(format_table(table, fmt)))
    if ctx is None:
        print()
        _print_report(compiled.report)
        print("\nGörev durdu; hiçbir dosya yazılmadı, hiçbir şey gönderilmedi.", file=sys.stderr)
    return compiled, host, ctx, trace


def _rehearse(path, make_trace):
    compiled, _, ctx, trace = _compute(path, make_trace)
    if isinstance(trace, DebugTrace):
        trace.finish()
    if ctx is None:
        return 1
    print("\nÇalıştırılsaydı:")
    print(describe_effects(ctx.effects))
    if compiled.report.found:
        print("\nBildirimler:")
        _print_report(compiled.report)
    print("\nBu bir denemeydi; hiçbir şey değişmedi.")
    return 0


def dene(path, options):
    return _rehearse(path, lambda env, fmt: Trace(env.show))


def debug(path, options):
    interactive = sys.stdin.isatty()

    def make(env, fmt):
        pause = (lambda: env.ask("Devam için Enter ")) if interactive else (lambda: None)
        return DebugTrace(env.show, fmt, pause, options.izle)
    return _rehearse(path, make)


def calistir(path, options):
    compiled, host, ctx, _ = _compute(path, lambda env, fmt: None)
    if ctx is None:
        return 1
    _print_report(compiled.report)
    seen = set(compiled.report.found)
    runner = EffectRunner(compiled.program, ctx, host.env)
    good = runner.apply(ctx.effects)
    for diagnostic in compiled.report.sorted():
        if diagnostic not in seen:
            print(diagnostic, file=sys.stderr if diagnostic.is_error else sys.stdout)
    print("\nYapılanlar:" if runner.done else "\nHiçbir dosya yazılmadı, hiçbir şey gönderilmedi.")
    for done in runner.done:
        print(f"- {done}")
    return 0 if good else 1


def sutunlar(path, options):
    host = installed_host(path.parent)
    try:
        table, schema, notices, _ = describe_file(path.name, host, options.format)
    except Fault as fault:
        print(f"{fault.message} [{fault.code}]", file=sys.stderr)
        return 1
    print(f"{path.name}: {len(table.rows)} satır, {len(table.columns)} sütun\n")
    width = max(map(len, table.columns), default=0)
    for column in table.columns:
        empty = sum(row.values[column] is None for row in table.rows)
        note = f", {empty} boş hücre" if empty else ""
        mixed = f" ({schema.examples[column]})" if column in schema.examples else ""
        print(f"  {column.ljust(width)}  {TURKISH[schema.types[column]]}{note}{mixed}")
    for code, message in notices:
        print(f"{message} [{code}]")
    return 0


def _parser():
    parser = argparse.ArgumentParser(prog="kostur", description="Koştur görevlerini denetler ve çalıştırır.")
    commands = parser.add_subparsers(dest="command", required=True, metavar="<komut>")
    for run, text in ((kontrol, "görevi ya da kütüphaneyi denetler"), (acikla, "görevi Türkçe cümlelerle anlatır"),
                      (dene, "hiçbir şey değiştirmeden dener"), (debug, "adım adım tabloyu gösterir"),
                      (calistir, "çalıştırır; göndermeden önce sorar"), (sutunlar, "veri dosyasının sütunlarını listeler")):
        command = commands.add_parser(run.__name__, help=text, description=text)
        command.add_argument("path", type=Path, metavar="<dosya>")
        command.set_defaults(run=run)
        if run is debug:
            command.add_argument("--izle", metavar="<değer>", help="bu değeri taşıyan satırları izler")
        if run is sutunlar:
            command.add_argument("--format", metavar="<kütüphane>", help="bölge biçimi, örneğin en-us")
    return parser


def main(argv=None):
    options = _parser().parse_args(argv)
    if not options.path.is_file():
        print(f"Dosya bulunamadı: {options.path}", file=sys.stderr)
        return 2
    if options.run is not sutunlar and options.path.suffix not in ((".task", ".lib") if options.run is kontrol else (".task",)):
        print(f"Beklenen dosya türü .task: {options.path}", file=sys.stderr)
        return 2
    try:
        return options.run(options.path, options)
    except KeyboardInterrupt:
        print("\nDurduruldu.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
