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
        print("\nGörev durdu; hiçbir dosya yazılmadı, hiçbir şey gönderilmedi.", file=sys.stderr)
    return compiled, ctx, trace


def _rehearse(path, make_trace):
    compiled, ctx, trace = _compute(installed_host(path.parent), path, make_trace)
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


def _fail(fault):
    print(f"{fault.message} [{fault.code}]", file=sys.stderr)
    return 1


def _finish(runner, good, report, seen):
    """What the runner reported since `seen`, and what it did."""
    for diagnostic in report.sorted():
        if diagnostic not in seen:
            print(diagnostic, file=sys.stderr if diagnostic.is_error else sys.stdout)
    print("\nYapılanlar:" if runner.done else "\nHiçbir dosya yazılmadı, hiçbir şey gönderilmedi.")
    for done in runner.done:
        print(f"- {done}")
    return 0 if good else 1


def calistir(path, options):
    host = installed_host(path.parent)
    try:
        host.env.lock()
        compiled, ctx, _ = _compute(host, path, lambda env, fmt: None)
        if ctx is None:
            return 1
        _print_report(compiled.report)
        runner = EffectRunner(compiled.program, ctx, host.env)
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
            raise OSError("bu sistemde bildirim yok")
        system.notify(title, text)
    except Exception as error:
        print(f"Uyarı: bildirim gösterilemedi: {error}", file=sys.stderr)


def hazirla(path, options):
    host = installed_host(path.parent)
    try:
        waiting = approval.prepare(path.name, path.read_bytes(), host)
    except Fault as fault:
        if options.bildir:
            _notify(path.name, "Hazırlık yapılamadı.")
        return _fail(fault)
    finally:
        host.env.unlock()
    for text in waiting.notices:
        print(text)
    if waiting.failure:
        print("Hazırlık başarısız oldu; hiçbir şey gönderilmedi.", file=sys.stderr)
        for text in waiting.failure:
            print(text, file=sys.stderr)
        result = "Hazırlık başarısız oldu."
    else:
        print("\nHazırlandı:" if waiting.effects else "\nOnay bekleyen bir şey yok.")
        print("\n".join(pending.summary(waiting)[:len(waiting.effects)]))
        result = f"{len(waiting.effects)} işlem onayınızı bekliyor." if waiting.effects else "Onay bekleyen bir şey yok."
    if options.bildir:
        _notify(waiting.title, result)
    return 1 if waiting.failure else 0


def onayla(path, options):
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


def bekleyenler(folder, options):
    host = installed_host(folder)
    bad = 0
    for name in pending.names(host.env):
        try:
            waiting = pending.read(host.env, name, host.drivers)
        except Fault as fault:
            print(f"{name}: {fault.message} [{fault.code}]", file=sys.stderr)
            bad = 1
            continue
        print(f"{name} ({canonical(waiting.day, waiting.fmt)} tarihinde hazırlandı)")
        print("\n".join(f"  {line}" for line in pending.summary(waiting)))
    return bad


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
        print(f"  {column.ljust(width)}  {TYPE_NAMES[schema.types[column]]}{note}{mixed}")
    for code, message in notices:
        print(f"{message} [{code}]")
    return 0


ZAMANLA_USAGE = "Kullanım: kostur zamanla <görev> | kostur zamanla --kaldir <görev> | kostur zamanla --liste"


def _zamanla_form_ok(options):
    """Exactly one form: a task, --kaldir with a task, or --liste alone."""
    if options.liste:
        return options.path is None and not options.kaldir
    return options.path is not None


def zamanla(path, options):
    system = scheduler.current()
    if system is None:
        print("Görev zamanlaması yalnızca macOS ve Linux'ta çalışır.", file=sys.stderr)
        return 1
    if system.problem():
        print(system.problem(), file=sys.stderr)
        return 1
    if options.liste:
        return _list_schedules(system)
    # One name per task: the folder without links, but not the task itself, whose data lies next to it.
    absolute = path.parent.resolve() / path.name
    if options.kaldir:
        return _unschedule(system, absolute)
    return _schedule(system, absolute)


def _schedule(system, path):
    if not path.is_file():
        print(f"Dosya bulunamadı: {path}", file=sys.stderr)
        return 2
    if path.suffix != ".task":
        print(f"Beklenen dosya türü .task: {path}", file=sys.stderr)
        return 2
    compiled = compile_task(path.read_bytes(), installed_host(path.parent))
    if not compiled.ok:
        _print_report(compiled.report)
        return _summary(compiled.report)
    task = compiled.program.task
    if task.when is None:
        print("Bu görevde When satırı yok; zamanlamak için bir tane ekleyin, örneğin: When every Monday at 09:00", file=sys.stderr)
        return 1
    try:
        system.schedule(path, task.title or path.name, task.when)
    except Fault as fault:
        return _fail(fault)
    print(f"Zamanlandı: {task.title or path.name}, {when_text(task.when)}.")
    print("O saatte görev yalnızca hazırlanır; hiçbir şey gönderilmez, hiçbir şey sorulmaz.")
    print(f"Hazırlanan işlemleri onaylamak için: kostur onayla {shlex.quote(str(path))}")
    print(system.MISSED)
    warning = system.warning(path)
    if warning:
        print(warning)
    return 0


def _unschedule(system, path):
    if system.unschedule(path):
        print(f"Zamanlama kaldırıldı: {path}")
        return 0
    print(f"Bu görev için zamanlama yok: {path}", file=sys.stderr)
    return 1


def _list_schedules(system):
    found = system.scheduled()
    if not found:
        print("Zamanlanmış görev yok.")
        return 0
    for task, title, text in found:
        note = "" if task.is_file() else " (dosya yok)"
        print(f"{title}: {text}, {task}{note}")
    return 0


def _parser():
    parser = argparse.ArgumentParser(prog="kostur", description="Koştur görevlerini denetler ve çalıştırır.")
    commands = parser.add_subparsers(dest="command", required=True, metavar="<komut>")
    for run, text in ((kontrol, "görevi ya da kütüphaneyi denetler"), (acikla, "görevi Türkçe cümlelerle anlatır"),
                      (dene, "hiçbir şey değiştirmeden dener"), (debug, "adım adım tabloyu gösterir"),
                      (calistir, "çalıştırır; göndermeden önce sorar"), (hazirla, "kimse yokken hazırlar; onay gerekenleri bekletir"),
                      (onayla, "hazırlanmış işlemleri gösterir, sorar ve yapar"), (sutunlar, "veri dosyasının sütunlarını listeler")):
        command = commands.add_parser(run.__name__, help=text, description=text)
        command.add_argument("path", type=Path, metavar="<dosya>")
        command.set_defaults(run=run)
        if run is hazirla:
            command.add_argument("--bildir", action="store_true", help="sonucu sistem bildirimi olarak da gösterir")
        if run is debug:
            command.add_argument("--izle", metavar="<değer>", help="bu değeri taşıyan satırları izler")
        if run is sutunlar:
            command.add_argument("--format", metavar="<kütüphane>", help="bölge biçimi, örneğin en-us")
    text = "hazırlanıp onay bekleyen görevleri listeler"
    command = commands.add_parser("bekleyenler", help=text, description=text)
    command.add_argument("path", type=Path, metavar="<klasör>", nargs="?", default=Path("."))
    command.set_defaults(run=bekleyenler)
    text = "görevi sistem zamanlamasına alır, zamanlamasını kaldırır ya da listeler"
    command = commands.add_parser("zamanla", help=text, description=text)
    command.add_argument("path", type=Path, metavar="<dosya>", nargs="?")
    command.add_argument("--kaldir", action="store_true", help="görevin zamanlamasını kaldırır; görev dosyası silinmiş olabilir")
    command.add_argument("--liste", action="store_true", help="zamanlanmış görevleri listeler")
    command.set_defaults(run=zamanla)
    return parser


def main(argv=None):
    options = _parser().parse_args(argv)
    if options.run is zamanla:
        if not _zamanla_form_ok(options):
            print(ZAMANLA_USAGE, file=sys.stderr)
            return 2
        return zamanla(options.path, options)
    if options.run is bekleyenler:
        if not options.path.is_dir():
            print(f"Klasör bulunamadı: {options.path}", file=sys.stderr)
            return 2
    elif not options.path.is_file():
        print(f"Dosya bulunamadı: {options.path}", file=sys.stderr)
        if options.run is hazirla and options.bildir:  # a scheduled task was moved or deleted
            _notify(options.path.name, "Görev dosyası bulunamadı, hazırlık yapılamadı.")
        return 2
    suffixes = (".task", ".lib") if options.run is kontrol else (".task",)
    if options.run not in (sutunlar, bekleyenler) and options.path.suffix not in suffixes:
        print(f"Beklenen dosya türü .task: {options.path}", file=sys.stderr)
        return 2
    try:
        return options.run(options.path, options)
    except KeyboardInterrupt:
        print("\nDurduruldu.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
