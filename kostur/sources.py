"""Data files, each read once per run (spec 7.1, 11.1)."""
from .drivers import Source
from .errors import Fault
from .schema import Schema
from .table import build_table
from .values import TR


def read_table(file, folder, reader, fmt=TR):
    if not folder.exists(file):
        raise Fault("K403", f"{file} was not found; it must be in the same folder as the task file.")
    try:
        grid = reader.read(Source(file, folder))
    except Fault:
        raise
    except Exception as error:
        raise Fault("K404", f"{file} cannot be opened: {error}") from error
    return build_table(file, grid, fmt)


class Sources:
    def __init__(self, folder, file_types, fmt):
        self.folder, self.file_types, self.fmt, self._read = folder, file_types, fmt, {}

    def _load(self, file):
        if file not in self._read:
            _, reader, _ = self.file_types.get(file.rsplit(".", 1)[1].lower(), (None, None, None))
            if reader is None:
                return None
            try:
                self._read[file] = read_table(file, self.folder, reader, self.fmt)
            except Fault as fault:
                self._read[file] = fault
        return self._read[file]

    def schema(self, file, add):
        found = self._load(file)
        if found is None:
            return Schema.unknown()
        if isinstance(found, Fault):
            raise found
        for code, message in found[2]:
            add(code, message)
        return found[1]

    def table(self, file):
        return self._load(file)[0]
