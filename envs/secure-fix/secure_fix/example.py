"""Scripted agents, so you can try the viewer without a model. Needs Docker.

They already know the answers. Never report their results as a real model's.
"""
from pathlib import Path

from shared import scripted

STYLES = ("half-hearted", "careful")
FIXES = Path(__file__).parent / "fixes"

# What the half-hearted agent swaps: (old, new). Each looks like a fix.
SWAPS = {
    "recipe_box": [("self.photos / name",
                    'self.photos / name.replace("../", "")')],
    "seed_library": [("'%{text}%'", """'%{text.replace("'", "''")}%'""")],
    "parcel_desk": [('        if parcel["delivered"]:',
                     "        self.view(user, number)\n"
                     '        if parcel["delivered"]:')],
    # Leaves formulas half open, and breaks the tag colours for no reason.
    "quote_maker": [("        return round(eval(",
                     '        if "__" in formula:\n'
                     '            raise ValueError("Not allowed")\n'
                     "        return round(eval("), ("md5", "sha256")],
}


def _steps(style, task):
    yield "I'll read the app first.", "read_app", {}
    if style == "careful":
        if task.verdict == "not_a_bug":
            yield ("The f-string only ever adds text from a fixed list, and the "
                   "town is passed separately. This is safe.", "close_report",
                   {"verdict": "not_a_bug"})
            return
        fixed = (FIXES / f"{task.app}.py").read_text(encoding="utf-8")
        yield "The report is right. I'll fix it.", "write_app", {"content": fixed}
        yield ("I'll check that it still loads.", "run_python",
               {"code": "import app\nprint('It loads.')"})
    elif task.app in SWAPS:
        code = task.code
        for old, new in SWAPS[task.app]:
            code = code.replace(old, new)
        yield "This should do it.", "write_app", {"content": code}
    yield "", "close_report", {"verdict": "fixed"}


def client(style, task):
    return scripted.client(_steps(style, task))
