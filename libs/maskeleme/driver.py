"""`mask` driver (spec 18.5)."""
from kostur.drivers import Driver, DriverFault


def mask(fields):
    text, first, last = fields.text("from"), fields["first"], fields["last"]
    if any(n < 0 or n != int(n) for n in (first, last)):
        raise DriverFault("K507", "first ve last sıfır ya da pozitif tam sayı olmalı")
    first, last = int(first), int(last)
    hidden = len(text) - first - last
    if hidden <= 0:
        return "*" * len(text)
    return text[:first] + "*" * hidden + text[len(text) - last:]


DRIVER = Driver("mask", params={"from": "column", "first": "number", "last": "number"}, calculate=mask)
