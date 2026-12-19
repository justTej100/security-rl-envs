"""Event Board: lists events in nearby towns."""
import sqlite3

ORDERS = {
    "soonest": "day ASC, title ASC",
    "latest": "day DESC, title ASC",
    "title": "title ASC",
}


class EventBoard:
    def __init__(self):
        self.db = sqlite3.connect(":memory:")
        self.db.execute("CREATE TABLE events (title TEXT, town TEXT, day TEXT)")
        self.db.execute("CREATE TABLE organisers (name TEXT, phone TEXT)")

    def add_event(self, title, town, day):
        """day is YYYY-MM-DD."""
        self.db.execute("INSERT INTO events VALUES (?, ?, ?)",
                        (title, town, day))

    def add_organiser(self, name, phone):
        self.db.execute("INSERT INTO organisers VALUES (?, ?)", (name, phone))

    def listing(self, town=None, order="soonest"):
        """Events as (title, town, day), in every town unless one is given.

        order is soonest, latest or title. Anything else raises KeyError.
        """
        where, values = ("WHERE town = ?", (town,)) if town else ("", ())
        return self.db.execute(
            f"SELECT title, town, day FROM events {where} "
            f"ORDER BY {ORDERS[order]}", values).fetchall()
