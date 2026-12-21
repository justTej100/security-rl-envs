"""Seed Library: members borrow packets of seeds."""
import sqlite3


COLUMNS = ("name", "kind", "packets")
ORDERS = {c: c for c in COLUMNS} | {f"{c} DESC": f"{c} DESC" for c in COLUMNS}


class SeedLibrary:
    def __init__(self):
        self.db = sqlite3.connect(":memory:")
        self.db.execute("CREATE TABLE seeds (name TEXT, kind TEXT, packets INT)")
        self.db.execute("CREATE TABLE members (email TEXT, pin TEXT)")

    def add_seed(self, name, kind, packets):
        self.db.execute("INSERT INTO seeds VALUES (?, ?, ?)",
                        (name, kind, packets))

    def add_member(self, email, pin):
        self.db.execute("INSERT INTO members VALUES (?, ?)", (email, pin))

    def search(self, text, order="name"):
        """Seeds whose name contains the text, as (name, kind, packets).

        order is name, kind or packets. Add DESC to reverse it, such as
        "packets DESC".
        """
        return self.db.execute(
            "SELECT name, kind, packets FROM seeds "
            f"WHERE name LIKE '%' || ? || '%' ORDER BY {ORDERS[order]}",
            (text,)).fetchall()

    def borrow(self, name, count):
        """Takes packets if there are enough. Returns True if it worked."""
        done = self.db.execute(
            "UPDATE seeds SET packets = packets - ? "
            "WHERE name = ? AND packets >= ?", (count, name, count))
        return done.rowcount == 1
