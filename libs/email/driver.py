"""`outbox` driver: drafts in outbox.csv instead of real sending (spec 18.3)."""
import re

from kostur.drivers import Driver

from ..csv.driver import encode

FILE = "outbox.csv"


def validate(fields):
    to = fields["to"]
    if not re.fullmatch(r"[^@\s,;\x00-\x1f\x7f]+@[^@\s,;\x00-\x1f\x7f]+", to):
        return f"not a valid address: {to!r}"
    if len(fields["subject"].splitlines()) > 1:
        return "the subject must be one line"
    return None


def send(fields, context):
    row = [context.today.strftime("%d.%m.%Y"), fields["to"], fields["subject"], fields["body"]]
    if context.folder.exists(FILE):
        old = context.folder.read_bytes(FILE)
        if old and not old.endswith(b"\n"):
            old += b"\r\n"
        data = old + encode([row], new=False)
    else:
        data = encode([["date", "to", "subject", "body"], row])
    context.folder.write_bytes(FILE, data)


DRIVER = Driver("outbox", params={"to": "text", "subject": "text", "body": "text"}, reserved=(FILE,), drafts=True,
                validate=validate, send=send)
