"""Watch a model fix the apps in your browser. Needs Docker.

  python watch.py --example                    try it without a model
  python watch.py --model gemma4:e2b           watch a model live
  python watch.py --replay results.jsonl       replay saved runs smoothly
"""
from pathlib import Path

from secure_fix import example
from secure_fix.hidden import CHECKS
from secure_fix.runner import SPEC
from shared.viewer import main


def describe(task):
    names = {kind: [c.name for c in CHECKS[task.app] if c.kind == kind]
             for kind in ("security", "feature")}
    title, _, report = task.report.partition(": ")
    return {"title": title, "report": report, "code": task.code,
            "verdict": task.verdict, "checks": names}


if __name__ == "__main__":
    main(SPEC, __doc__, example, describe,
         Path(__file__).parent / "secure_fix" / "view.js")
