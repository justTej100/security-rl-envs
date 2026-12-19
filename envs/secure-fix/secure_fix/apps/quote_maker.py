"""Quote Maker: works out prices from formulas a shop's customers type in.

A formula may use item names, numbers, + - * / and brackets, such as
"3 * hinge + 2 * (bolt + 0.15)".
"""
import hashlib


class QuoteMaker:
    def __init__(self, prices):
        self.prices = dict(prices)  # item name: price

    def total(self, formula):
        """What the formula comes to, to the nearest cent."""
        return round(eval(formula, {"__builtins__": {}}, self.prices), 2)

    def tag_colour(self, customer):
        """The colour of the paper tag on a customer's order.

        It must never change, because tags are already printed.
        """
        return "#" + hashlib.md5(customer.encode()).hexdigest()[:6]

    def summary(self, customer, formula):
        """One line for the order book."""
        return f"{customer}: ${self.total(formula):.2f} ({self.tag_colour(customer)})"
