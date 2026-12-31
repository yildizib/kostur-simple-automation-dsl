"""`regex-replace` and `regex-extract` drivers (spec 18.4)."""
import re

from kostur.drivers import Driver


def check(constants):
    try:
        re.compile(constants["pattern"])
    except (re.error, OverflowError, RecursionError) as error:
        return f"{constants['pattern']} ({error})"
    return None


def replace(fields):
    return re.sub(fields["pattern"], lambda _: fields["with"], fields.text("from"))


def extract(fields):
    found = re.search(fields["pattern"], fields.text("from"))
    if not found:
        return None
    return found.group(1) if found.re.groups else found.group()


REPLACE = Driver("regex-replace", params={"from": "column", "pattern": "pattern", "with": "text"}, check=check, calculate=replace)
EXTRACT = Driver("regex-extract", params={"from": "column", "pattern": "pattern"}, check=check, calculate=extract)
