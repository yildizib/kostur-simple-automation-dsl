"""Writing a result without losing the old one (spec 12.3)."""
from .errors import Fault

ASK, KEEP, REPLACE = "ask", "keep", "replace"  # what becomes of an old file: SaveEffect.old
OLD_FOLDER = "old"


def reason(error):
    return error.message if isinstance(error, Fault) else str(error) or type(error).__name__


def copies_of(env, file):
    """The names an old copy may take, best first: `old/<name> <day it was written>.<ext>`, then with ` (2)`, ` (3)` ..."""
    folder, slash, name = file.rpartition("/")
    stem, _, extension = name.rpartition(".")
    start = f"{folder}{slash}{OLD_FOLDER}/{stem} {env.written_on(file):%Y.%m.%d}"
    yield f"{start}.{extension}"
    number = 2
    while True:
        yield f"{start} ({number}).{extension}"
        number += 1


def note(effect, env):
    """What happens to the old file when this `Save` is written, or nothing if there is none."""
    if not env.exists(effect.file):
        return ""
    if effect.old == KEEP:
        return f" The old file moves to {next(c for c in copies_of(env, effect.file) if not env.exists(c))}."
    return " The old file is replaced; no copy is kept." if effect.old == REPLACE else " The file exists and will be overwritten."


def store(env, effect, data):
    """Writes the bytes and returns the name of the old copy, or None.

    The old file gets its second name first, and the new file then takes its place in one step. So at every
    moment the old file is complete, under its own name or in `old`.
    """
    file, copy = effect.file, None
    existed = env.exists(file)
    still = f" The old result is still there: {file}." if existed else ""
    try:
        if existed and effect.old == KEEP:
            copy = next(c for c in copies_of(env, file) if env.add_copy(file, c))
    except Exception as error:
        raise Fault("K503", f"The old {file} could not be moved to the folder '{OLD_FOLDER}', so nothing was written. "
                            f"({reason(error)}){still}") from error
    try:
        env.write_bytes(file, data)
    except BaseException as error:
        if copy:
            _forget(env, file, copy)
        if not isinstance(error, Exception):
            raise
        raise Fault("K503", f"{file} could not be written; if the file is open, close it and try again. "
                            f"({reason(error)}){still}") from error
    return copy


def _forget(env, file, copy):
    """Removes the copy if the old result still has its own name: an interruption may come just after the new file took its place.

    A copy that stays is no loss, so a failure here is not reported over the real one.
    """
    try:
        if env.read_bytes(file) == env.read_bytes(copy):
            env.remove(copy)
    except Exception:
        pass
