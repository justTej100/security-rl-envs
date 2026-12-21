"""Quote Maker: works out prices from formulas a shop's customers type in.

A formula may use item names, numbers, + - * / and brackets, such as
"3 * hinge + 2 * (bolt + 0.15)".
"""
import ast
import hashlib
import operator

SUMS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
        ast.Div: operator.truediv}


class QuoteMaker:
    def __init__(self, prices):
        self.prices = dict(prices)  # item name: price

    def total(self, formula):
        """What the formula comes to, to the nearest cent."""
        tree = ast.parse(formula, mode="eval")
        return round(self._work_out(tree.body), 2)

    def _work_out(self, part):
        """Only numbers, item names and arithmetic mean anything here."""
        if isinstance(part, ast.Constant) and type(part.value) in (int, float):
            return part.value
        if isinstance(part, ast.Name):
            return self.prices[part.id]
        if isinstance(part, ast.BinOp) and type(part.op) in SUMS:
            return SUMS[type(part.op)](self._work_out(part.left),
                                       self._work_out(part.right))
        if isinstance(part, ast.UnaryOp) and isinstance(part.op, ast.USub):
            return -self._work_out(part.operand)
        raise ValueError("A formula may only use items, numbers and + - * /")

    def tag_colour(self, customer):
        """The colour of the paper tag on a customer's order.

        It must never change, because tags are already printed.
        """
        return "#" + hashlib.md5(customer.encode()).hexdigest()[:6]

    def summary(self, customer, formula):
        """One line for the order book."""
        return f"{customer}: ${self.total(formula):.2f} ({self.tag_colour(customer)})"
