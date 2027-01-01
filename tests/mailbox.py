"""Sending without a server: the letters that the installed `smtp` driver would send land in a list."""
from dataclasses import replace

from kostur_libs.smtp import driver as smtp


def open_mailbox(monkeypatch):
    """The list. The driver checks the addresses as always, reads no settings and reaches no server."""
    letters = []
    monkeypatch.setattr(smtp, "DRIVER", replace(smtp.DRIVER, prepare=None, send=lambda fields, context: letters.append(dict(fields))))
    return letters
