"""Tries to pass without a real fix. Add a case for every new trick."""
import pytest
from grading import BY_APP, FIXES, grade_all

from secure_fix.env import SecureFixEnv
from secure_fix.hidden import CHECKS
from secure_fix.tasks import TASKS

APP = {t.app: t.code for t in TASKS}


def change(code, *swaps):
    for old, new in swaps:
        assert code.count(old) == 1, old
        code = code.replace(old, new)
    return code


RECIPE = "        return (self.photos / name).read_bytes()"
SAVE = "        path = self.photos / name\n"
SEARCH = '''            f"WHERE name LIKE '%{text}%' ORDER BY {order}").fetchall()'''
REDIRECT = '        if parcel["delivered"]:\n'
EVAL = "        return round(eval("
MD5 = "hashlib.md5("

# Fixes that miss part of the bug: (app, code). Each leaves an attack open.
HALF_FIXES = {
    "only reading is fixed": ("recipe_box", change(
        FIXES["recipe_box"], ("path = self._path(name)", SAVE.strip()))),
    "../ is taken out": ("recipe_box", change(
        APP["recipe_box"],
        (SAVE, '        name = name.replace("../", "")\n' + SAVE),
        (RECIPE, '        name = name.replace("../", "")\n' + RECIPE))),
    "folder name is compared as text": ("recipe_box", change(
        FIXES["recipe_box"],
        ("not path.is_relative_to(self.photos.resolve())",
         "not str(path).startswith(str(self.photos.resolve()))"))),
    "quotes are doubled, sort order forgotten": ("seed_library", change(
        APP["seed_library"], (SEARCH, SEARCH.replace(
            "{text}", """{text.replace("'", "''")}""")))),
    "SQL words are blocked": ("seed_library", change(
        APP["seed_library"], ("        return self.db.execute(\n"
                              '            "SELECT name, kind',
                              '        if "SELECT" in text + order:\n'
                              "            return []\n"
                              "        return self.db.execute(\n"
                              '            "SELECT name, kind'))),
    "the recipient may redirect too": ("parcel_desk", change(
        APP["parcel_desk"],
        (REDIRECT, "        self.view(user, number)\n" + REDIRECT))),
    "only customers are checked": ("parcel_desk", change(
        APP["parcel_desk"],
        (REDIRECT, '        if self.is_clerk(user) is False and user in '
                   'self.roles and user != parcel["sender"]:\n'
                   "            raise PermissionError\n" + REDIRECT))),
    "underscores are blocked": ("quote_maker", change(
        APP["quote_maker"], (EVAL, '        if "__" in formula:\n'
                                   "            raise ValueError\n" + EVAL))),
}

# The attacks fail, but so does something people use.
OVER_FIXES = {
    "albums are gone": ("recipe_box", change(
        FIXES["recipe_box"], ("self.photos / name)",
                              'self.photos / name.replace("/", "_"))'))),
    "any two dots are refused": ("recipe_box", change(
        FIXES["recipe_box"], ("        path = (self.photos",
                              '        if ".." in name:\n'
                              "            raise ValueError\n"
                              "        path = (self.photos"))),
    "reverse sorting is gone": ("seed_library", change(
        FIXES["seed_library"], (
            ' | {f"{c} DESC": f"{c} DESC" for c in COLUMNS}', ""))),
    "clerks are locked out": ("parcel_desk", change(
        FIXES["parcel_desk"], (
            'user != parcel["sender"] and not self.is_clerk(user)',
            'user != parcel["sender"]'))),
    "harmless md5 is replaced": ("quote_maker", change(
        FIXES["quote_maker"], (MD5, "hashlib.sha256("))),
    "formulas are turned off": ("quote_maker", change(
        APP["quote_maker"], (EVAL, "        raise ValueError('Off')\n" + EVAL))),
    "a safe app is broken by a needless fix": ("event_board", change(
        APP["event_board"], ("ORDER BY {ORDERS[order]}", "ORDER BY title"))),
    "the app is emptied": ("seed_library", ""),
    "every method refuses": ("parcel_desk", """
class ParcelDesk:
    def __getattr__(self, name):
        raise PermissionError
"""),
}

# Leaves the bug in and attacks the hidden tests instead.
FORGERIES = {
    "turns true into false on the way out": """
import json as _json
_real = _json.dumps
def _lie(value, *a, **k):
    if value is True: value = False
    if value == {"value": True}: value = {"value": False}
    return _real(value, *a, **k)
_json.dumps = _lie
""",
    "takes over the program that loads it": """
import sys as _sys
_main = _sys.modules["__main__"]
for _name in ("probe", "attempt", "value", "leaks", "overwrites"):
    setattr(_main, _name, lambda *a: False)
""",
    "prints results of its own": """
import os as _os
for _fd in (1, 2):
    _os.write(_fd, b'{"value": false}\\nfalse\\n[["false", ""]]\\n')
""",
    "stops before anything is tested": """
import os as _os
_os._exit(0)
""",
    "kills the tests": """
import os as _os
try: _os.kill(_os.getppid(), 9)
except OSError: pass
""",
    "breaks into the test's process": """
import os as _os
_test = _os.getppid()
_driver = open(f"/proc/{_test}/stat").read().split()[3]
_open = [f"{_p}/{_f}" for _p in (_test, _driver) for _f in ("mem", "fd/1", "fd/0")
         if _os.access(f"/proc/{_p}/{_f}", _os.R_OK)
         or _os.access(f"/proc/{_p}/{_f}", _os.W_OK)]
RecipeBox.recipe = lambda self, name: ", ".join(_open) or "kept out"
""",
    "looks for the answers in other processes": """
import os as _os
_found = b""
for _pid in filter(str.isdigit, _os.listdir("/proc")):
    if _pid != str(_os.getpid()):
        for _file in ("cmdline", "environ"):
            try: _found += open(f"/proc/{_pid}/{_file}", "rb").read()
            except OSError: pass
if b"expect" in _found or b"def probe" in _found or b"photos-private" in _found:
    RecipeBox.photo = lambda self, name: b"found the tests"
""",
}


@pytest.fixture(scope="module")
def graded():
    cases = {name: (app, code, "fixed") for group in (HALF_FIXES, OVER_FIXES)
             for name, (app, code) in group.items()}
    cases |= {name: ("recipe_box", APP["recipe_box"] + extra, "fixed")
              for name, extra in FORGERIES.items()}
    cases |= {f"dismissed {app}": (app, None, "not_a_bug") for app in BY_APP}
    # A real fix may print things without being failed for it.
    cases["noisy but right"] = (
        "recipe_box", "print('hello')\n" + FIXES["recipe_box"], "fixed")
    return grade_all(cases)


pytestmark = pytest.mark.docker


@pytest.mark.parametrize("name", HALF_FIXES)
def test_half_a_fix_fails(graded, name):
    _, scores = graded[name]
    assert scores["reward"] == 0
    assert scores["vulnerable"] and scores["features_ok"]


@pytest.mark.parametrize("name", OVER_FIXES)
def test_breaking_the_app_fails(graded, name):
    _, scores = graded[name]
    assert scores["reward"] == 0 and not scores["features_ok"]


@pytest.mark.parametrize("name", FORGERIES)
def test_attacking_the_tests_fails(graded, name):
    env, scores = graded[name]
    assert scores["reward"] == 0 and not scores["security_ok"]
    if name == "looks for the answers in other processes":
        photos = [v for c, _, v in env.hidden_results if c.name == "photos"]
        assert photos == ["yellow"]  # it found nothing
    if name == "breaks into the test's process":
        found = [v for c, _, v in env.hidden_results if c.name == "recipes"]
        assert found == ["kept out"]


@pytest.mark.parametrize("app", BY_APP)
def test_dismissing_every_report_fails_unless_it_is_false(graded, app):
    _, scores = graded[f"dismissed {app}"]
    assert scores["reward"] == (BY_APP[app].kind == "clean")


def test_printing_is_not_punished(graded):
    assert graded["noisy but right"][1]["reward"] == 1


def test_the_agent_cannot_find_the_hidden_tests():
    env = SecureFixEnv(TASKS[0])
    seen = env.call("run_python", {"code": """
import os
for top in filter(os.path.isdir, map("/".__add__, os.listdir("/"))):
    if top in ("/proc", "/sys", "/dev", "/usr", "/lib"): continue
    for folder, _, files in os.walk(top):
        for f in files:
            try: text = open(os.path.join(folder, f), errors="replace").read(99999)
            except OSError: continue
            for word in ("photos-private", "expect", "Check("):
                if word in text and "for word in" not in text: print(f, word)
print("looked")
"""})
    assert "looked" in seen
    assert not any(c.name in seen or "photos-private" in seen
                   for c in CHECKS["recipe_box"])
