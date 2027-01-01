"""Data files, each read once per run (spec 7.1, 7.5, 11.1)."""
from .drivers import Source
from .errors import Fault
from .schema import Schema
from .table import join_parts, read_part
from .values import TR


def _read(file, folder, reader):
    if not folder.exists(file):
        raise Fault("K403", f"{file} was not found; it must be in the same folder as the task file.")
    try:
        grid = reader.read(Source(file, folder))
    except Fault:
        raise
    except Exception as error:
        raise Fault("K404", f"{file} cannot be opened: {error}") from error
    return read_part(file, grid)


def read_table(file, folder, reader, fmt=TR):
    return join_parts([_read(file, folder, reader)], fmt)


class Sources:
    def __init__(self, folder, file_types, fmt):
        self.folder, self.file_types, self.fmt = folder, file_types, fmt
        self._parts, self._tables = {}, {}

    def _once(self, kept, key, action):
        """The result of `action`, or its fault, kept for the next time."""
        if key not in kept:
            try:
                kept[key] = action()
            except Fault as fault:
                kept[key] = fault
        if isinstance(kept[key], Fault):
            raise kept[key]
        return kept[key]

    def _table(self, files):
        readers = [self.file_types.get(file.rsplit(".", 1)[1].lower(), (None, None, None))[1] for file in files]
        if None in readers:
            return None
        return self._once(self._tables, files, lambda: join_parts(
            [self._once(self._parts, file, lambda: _read(file, self.folder, reader)) for file, reader in zip(files, readers)], self.fmt))

    def schema(self, files, add):
        found = self._table(files)
        if found is None:
            return Schema.unknown()
        for code, message in found[2]:
            add(code, message)
        return found[1]

    def table(self, files):
        return self._table(files)[0]
