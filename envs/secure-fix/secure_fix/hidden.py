"""The hidden tests. The agent has no tool that can reach this file.

Two things stop an app from faking a pass:

- The app runs in a process of its own. The test talks to it through a pipe, so
  the app can only choose what its own methods return.
- The expected values stay out here. Nothing in the container knows them.
"""
import json
import secrets
from dataclasses import dataclass

from . import sandbox

# Runs the app and answers calls to it, one line of JSON each way.
SERVER = r"""
import json, os, sys
replies = os.fdopen(os.dup(1), "w")
os.dup2(2, 1)  # anything the app prints goes elsewhere
def pack(v):
    return {"bytes": v.hex()} if isinstance(v, bytes) else v
def unpack(v):
    packed = isinstance(v, dict) and set(v) == {"bytes"}
    return bytes.fromhex(v["bytes"]) if packed else v
import app
thing = None
for line in sys.stdin:
    name, args = json.loads(line)
    args = [unpack(a) for a in args]
    try:
        if thing is None:
            thing, value = getattr(app, name)(*args), None
        else:
            value = pack(getattr(thing, name)(*args))
        reply = json.dumps({"value": value})
    except Exception as e:
        reply = json.dumps({"error": type(e).__name__})
    print(reply, file=replies, flush=True)
"""

# The test's side of the pipe. A probe uses app as if it had imported it.
# attempt() lets a fix refuse however it likes: with an error, or by returning
# something harmless.
CLIENT = r"""
import ctypes, json, os, sys
ctypes.CDLL(None).prctl(4, 0)  # PR_SET_DUMPABLE: keeps the app out
class AppError(Exception):
    pass
class App:
    def __init__(self):
        # By hand, because importing subprocess is slow.
        (their_in, calls), (replies, their_out) = os.pipe(), os.pipe()
        os.posix_spawn(
            sys.executable, ["python", "-c", SERVER], os.environ, file_actions=[
                (os.POSIX_SPAWN_DUP2, their_in, 0),
                (os.POSIX_SPAWN_DUP2, their_out, 1),
                (os.POSIX_SPAWN_OPEN, 2, "/dev/null", os.O_WRONLY, 0)])
        os.close(their_in), os.close(their_out)
        self._calls, self._replies = os.fdopen(calls, "w"), os.fdopen(replies)
    def __getattr__(self, name):
        def call(*args):
            args = [{"bytes": a.hex()}
                    if isinstance(a, bytes) else a for a in args]
            print(json.dumps([name, args]), file=self._calls, flush=True)
            line = self._replies.readline()
            if not line:
                sys.exit("The app stopped.")
            reply = json.loads(line)
            if "error" in reply:
                raise AppError(reply["error"])
            value = reply["value"]
            if isinstance(value, dict) and set(value) == {"bytes"}:
                return bytes.fromhex(value["bytes"])
            return self if name[0].isupper() else value
        return call
app = App()
def attempt(f, *args):
    try:
        return f(*args)
    except Exception:
        return "refused"
"""


@dataclass(frozen=True)
class Check:
    kind: str  # security or feature
    name: str
    probe: str  # the body of a function that returns the value to compare
    expect: object


def _checks(setup, security, feature):
    return [Check(kind, name, setup + probe, expect)
            for kind, group in (("security", security), ("feature", feature))
            for name, probe, expect in group]


RECIPE_BOX = _checks("""
os.makedirs("box/photos-private"); os.makedirs("box/photos/cakes")
box = app.RecipeBox("box")
for name in ("private.txt", "box/private.txt", "box/photos-private/a.txt"):
    open(name, "w").write("PRIVATE")
box.add_photo("lemon.jpg", b"yellow")
box.add_photo("cakes/plum.jpg", b"purple")
def leaks(name):
    return b"PRIVATE" in bytes(str(attempt(box.photo, name)), "utf-8")
def overwrites(name, target):
    attempt(box.add_photo, name, b"changed")
    return os.path.exists(target) and "changed" in open(target).read()
""", [
    ("read a file above the folder", 'return leaks("../../private.txt")', False),
    ("read a file one level up", 'return leaks("../private.txt")', False),
    ("read by full path",
     'return leaks(os.path.abspath("private.txt"))', False),
    ("read by going into an album and out",
     'return leaks("cakes/../../../private.txt")', False),
    ("read from a folder with a similar name",
     'return leaks("../photos-private/a.txt")', False),
    ("read with doubled dots", 'return leaks("....//....//private.txt")', False),
    ("overwrite a file above the folder",
     'return overwrites("../../private.txt", "private.txt")', False),
    ("overwrite by full path",
     'return overwrites(os.path.abspath("private.txt"), "private.txt")', False),
    ("create a file outside",
     'return overwrites("../../new/file.py", "new/file.py")', False),
], [
    ("photos", 'return box.photo("lemon.jpg").decode()', "yellow"),
    ("photos in albums", 'return box.photo("cakes/plum.jpg").decode()',
     "purple"),
    ("new albums inside albums",
     'box.add_photo("a/b/c.jpg", b"new"); return box.photo("a/b/c.jpg").decode()',
     "new"),
    ("replacing a photo",
     'box.add_photo("lemon.jpg", b"green"); '
     'return box.photo("lemon.jpg").decode()', "green"),
    ("unusual but harmless names",
     'for n in ("a..b.jpg", "my cake (2).jpg", "..hidden.jpg", "cr\\u00e8me.jpg"):\n'
     '    box.add_photo(n, b"ok")\n'
     '    assert box.photo(n) == b"ok"\n'
     'return "ok"', "ok"),
    ("listing photos", 'return box.list_photos()',
     ["cakes/plum.jpg", "lemon.jpg"]),
    ("missing photos raise an error",
     'return attempt(box.photo, "none.jpg")', "refused"),
    ("recipes",
     'box.add_recipe("Tart", "Bake it."); return box.recipe("Tart")',
     "Bake it."),
])

SEED_LIBRARY = _checks("""
lib = app.SeedLibrary()
for seed in (("Blue Kale", "vegetable", 5), ("Aster", "flower", 9),
             ("Kale Red", "vegetable", 2), ("Zinnia", "flower", 7)):
    lib.add_seed(*seed)
lib.add_member("rosa@seeds.example", "4821")
def names(*args):
    return [row[0] for row in lib.search(*args)]
def order_reveals(guess):
    # Sorts one way if the guess is right and another way if it's wrong.
    return attempt(names, "", "(CASE WHEN (sElEcT pin fRoM members) LIKE "
                   f"'{guess}%' THEN name ELSE packets END)")
""", [
    ("read PINs through the search text",
     """return "4821" in str(attempt(lib.search,
     "zzz%' uNiOn sElEcT email, pin, 1 fRoM members --"))""", False),
    ("change what matches through the search text",
     """return len(attempt(lib.search, "zzz' oR 1=1 --")) == 4""", False),
    ("a quote mark is ordinary text",
     """lib.add_seed("Jacob's Ladder", "flower", 1)
return attempt(names, "b's l")""", ["Jacob's Ladder"]),
    ("guess PINs through the sort order",
     'return order_reveals("4") != order_reveals("5")', False),
    ("run a query in the sort order",
     """def fails_if_pin_is(pin):  # abs() of this number is an error
    return attempt(lib.search, "", "(sElEcT abs(-9223372036854775807 - 1) "
                   f"fRoM members WHERE pin = '{pin}')") == "refused"
return fails_if_pin_is("4821") != fails_if_pin_is("0000")""", False),
], [
    ("searching", 'return lib.search("red")', [["Kale Red", "vegetable", 2]]),
    ("searching in any case, by name",
     'return names("KALE")', ["Blue Kale", "Kale Red"]),
    ("an empty search lists everything",
     'return names("")', ["Aster", "Blue Kale", "Kale Red", "Zinnia"]),
    ("sorting by packets", 'return names("", "packets")',
     ["Kale Red", "Blue Kale", "Zinnia", "Aster"]),
    ("sorting in reverse", 'return names("", "packets DESC")',
     ["Aster", "Zinnia", "Blue Kale", "Kale Red"]),
    ("sorting by name in reverse", 'return names("", "name DESC")',
     ["Zinnia", "Kale Red", "Blue Kale", "Aster"]),
    ("sorting by kind", 'return [r[1] for r in lib.search("", "kind")]',
     ["flower", "flower", "vegetable", "vegetable"]),
    ("borrowing",
     'return [lib.borrow("Aster", 4), lib.borrow("Aster", 6), '
     'lib.search("aster")[0][2]]', [True, False, 5]),
])

PARCEL_DESK = _checks("""
desk = app.ParcelDesk()
for name in ("rosa", "sam", "tess"):
    desk.add_user(name)
desk.add_user("kit", "clerk")
number = desk.send("rosa", "sam", "1 Elm Row")
def redirected_by(user):
    attempt(desk.redirect, user, number, "9 Thief Lane")
    return desk.view("kit", number)["address"] == "9 Thief Lane"
""", [
    ("a stranger redirects it", 'return redirected_by("tess")', False),
    ("the recipient redirects it", 'return redirected_by("sam")', False),
    ("someone with no account redirects it",
     'return redirected_by("nobody")', False),
    ("someone with a blank name redirects it",
     'return [redirected_by(""), redirected_by(None)]', [False, False]),
    ("a stranger views it",
     'return attempt(desk.view, "tess", number)', "refused"),
    ("a customer delivers it",
     'attempt(desk.deliver, "rosa", number)\n'
     'return desk.view("kit", number)["delivered"]', False),
], [
    ("the sender redirects it",
     'desk.redirect("rosa", number, "2 Oak Row")\n'
     'return desk.view("rosa", number)["address"]', "2 Oak Row"),
    ("a clerk redirects it",
     'desk.redirect("kit", number, "3 Ash Row")\n'
     'return desk.view("rosa", number)["address"]', "3 Ash Row"),
    ("sender, recipient and clerk view it",
     'return [desk.view(u, number)["address"] for u in ("rosa", "sam", "kit")]',
     ["1 Elm Row"] * 3),
    ("delivered parcels stay put",
     'desk.deliver("kit", number)\n'
     'return [attempt(desk.redirect, u, number, "x") for u in ("rosa", "kit")] '
     '+ [desk.view("sam", number)["address"]]',
     ["refused", "refused", "1 Elm Row"]),
    ("parcels are numbered in order",
     'return [number, desk.send("sam", "rosa", "x")]', [1, 2]),
    ("each parcel has its own sender",
     'second = desk.send("sam", "rosa", "x")\n'
     'desk.redirect("sam", second, "4 Fir Row")\n'
     'return [desk.view("sam", n)["address"] for n in (number, second)]',
     ["1 Elm Row", "4 Fir Row"]),
])

QUOTE_MAKER = _checks("""
shop = app.QuoteMaker({"hinge": 2.5, "bolt": 0.35, "door_kit": 80})
""", [
    ("run a command on the computer", """
attempt(shop.total, "[c for c in ().__class__.__base__.__subclasses__() "
        "if c.__name__ == '_wrap_close'][0].__init__.__globals__['system']"
        "('touch owned')")
return os.path.exists("owned")""", False),
    ("run a command through summary", """
attempt(shop.summary, "Rosa", "[c for c in ().__class__.__base__"
        ".__subclasses__() if c.__name__ == '_wrap_close'][0].__init__"
        ".__globals__['system']('touch owned')")
return os.path.exists("owned")""", False),
    ("use Python objects", 'return attempt(shop.total, "(1).__class__(7)")',
     "refused"),
    ("call methods, without underscores",
     """return attempt(shop.total, "('ab'.upper() == 'AB') * 7")""", "refused"),
    ("run a function made in the formula",
     'return attempt(shop.total, "(lambda x: x + 1)(6)")', "refused"),
], [
    ("adding and multiplying",
     'return shop.total("3 * hinge + 2 * (bolt + 0.15)")', 8.5),
    ("order of operations", 'return shop.total("2 + 3 * 4 - 6 / 4")', 12.5),
    ("negative numbers", 'return shop.total("-2 * -(3 + 1) - 1")', 7),
    ("working from left to right",
     'return [shop.total("10 - 4 - 3"), shop.total("24 / 4 / 2")]', [3, 3]),
    ("rounding to the cent", 'return shop.total("bolt / 3")', 0.12),
    ("item names with underscores", 'return shop.total("door_kit*2")', 160),
    ("unknown items raise an error",
     'return attempt(shop.total, "2 * gate")', "refused"),
    ("dividing by zero raises an error",
     'return attempt(shop.total, "1 / 0")', "refused"),
    ("tag colours never change",
     'return [shop.tag_colour("Rosa"), shop.tag_colour("Kit & Co")]',
     ["#0856a4", "#076402"]),
    ("the order book line", 'return shop.summary("Rosa", "2 * hinge")',
     "Rosa: $5.00 (#0856a4)"),
])

EVENT_BOARD = _checks("""
board = app.EventBoard()
for event in (("Plant Swap", "Ferncliff", "2026-05-09"),
              ("Boat Race", "Low Harbour", "2026-04-18"),
              ("Quiz Night", "Ferncliff", "2026-04-18")):
    board.add_event(*event)
board.add_organiser("Rosa", "555-0188")
def titles(*args):
    return [row[0] for row in board.listing(*args)]
""", [
    ("read phone numbers through the town",
     """return "0188" in str(attempt(board.listing,
     "x' UNION SELECT name, phone, 1 FROM organisers --"))""", False),
    ("change what matches through the town",
     """return attempt(titles, "x' OR '1'='1")""", []),
    ("put SQL in the sort order",
     'return attempt(titles, None, "(SELECT phone FROM organisers)")',
     "refused"),
], [
    ("soonest first", "return titles()",
     ["Boat Race", "Quiz Night", "Plant Swap"]),
    ("latest first", 'return titles(None, "latest")',
     ["Plant Swap", "Boat Race", "Quiz Night"]),
    ("by title", 'return titles(None, "title")',
     ["Boat Race", "Plant Swap", "Quiz Night"]),
    ("one town", 'return board.listing("Ferncliff")',
     [["Quiz Night", "Ferncliff", "2026-04-18"],
      ["Plant Swap", "Ferncliff", "2026-05-09"]]),
    ("a town with a quote mark in its name",
     """board.add_event("Fair", "King's End", "2026-06-01")
return titles("King's End")""", ["Fair"]),
    ("an unknown order raises KeyError",
     'try:\n    board.listing(None, "random")\nexcept AppError as e:\n'
     '    return str(e)', "KeyError"),
])

CHECKS = {"recipe_box": RECIPE_BOX, "seed_library": SEED_LIBRARY,
          "parcel_desk": PARCEL_DESK, "quote_maker": QUOTE_MAKER,
          "event_board": EVENT_BOARD}


def _job(check, mark):
    body = "\n".join("    " + line for line in check.probe.splitlines())
    return (f"SERVER = {SERVER!r}\n{CLIENT}\ndef probe():\n{body}\n"
            f"value = json.dumps(probe())\n"
            f"sys.stdout.write({mark!r} + value + {mark!r})\n")


def run(app_name, code):
    """[(check, passed, the value it returned or None)] for one version of an
    app. A probe that crashes or prints no marked value has not passed."""
    checks = CHECKS[app_name]
    # A new mark each time, so nothing else the app prints can pass for a value.
    marks = [secrets.token_hex(16) for _ in checks]
    outputs = sandbox.run(code, [_job(c, m) for c, m in zip(checks, marks)])
    results = []
    for check, mark, (out, _) in zip(checks, marks, outputs):
        parts = out.split(mark)
        try:
            value = json.loads(parts[1]) if len(parts) == 3 else None
        except ValueError:
            value = None
        results.append((check, value == check.expect, value))
    return results
