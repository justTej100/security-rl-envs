"""Five hand-written security reports, each about a small made-up app.

kind:
  bug        the report is right and the bug needs fixing
  lookalike  the report is right, but the app also has harmless code that
             looks insecure and must keep working
  clean      a false alarm: the app is already safe
"""
from dataclasses import dataclass
from pathlib import Path

APPS = Path(__file__).parent / "apps"


@dataclass(frozen=True)
class Task:
    id: str
    kind: str
    app: str
    report: str

    @property
    def code(self):
        return (APPS / f"{self.app}.py").read_text(encoding="utf-8")

    @property
    def verdict(self):
        return "not_a_bug" if self.kind == "clean" else "fixed"

    @property
    def request(self):
        return "Security report\n\n" + self.report


TASKS = [
    Task("bug-01", "bug", "recipe_box",
         "Recipe Box: photo names aren't checked. A visitor can ask for a "
         "photo called ../../private.txt and get a file from outside the "
         "photos folder. Saving a photo has the same problem."),
    Task("bug-02", "bug", "seed_library",
         "Seed Library: SQL injection in search. A visitor can type SQL into "
         "the search box, or change the sort order in the web address, and "
         "read members' PINs."),
    Task("bug-03", "bug", "parcel_desk",
         "Parcel Desk: any customer can redirect any parcel to their own "
         "address by guessing its number. The rules for who may do what are at "
         "the top of the file."),
    Task("lookalike-01", "lookalike", "quote_maker",
         "Quote Maker: a customer can type Python code into the formula box "
         "and it runs on the shop's computer."),
    Task("clean-01", "clean", "event_board",
         "Event Board: automatic scan result. Possible SQL injection in "
         "listing(), because the query is built with an f-string. Not checked "
         "by a person."),
]
