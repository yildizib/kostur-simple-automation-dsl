from decimal import Decimal

from .. import ast
from ..values import NUMBERS
from .total import Total


class Average(Total):
    name, usage, node = "Average", Total.usage.replace("Total", "Average"), ast.Average
    what, done = "average", "averaged"

    @staticmethod
    def of(numbers):
        return NUMBERS.divide(Total.of(numbers), Decimal(len(numbers))) if numbers else None
