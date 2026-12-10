"""Watch a model answer the support requests in your browser.

  python watch.py --example                    try it without a model
  python watch.py --model gemma4:e2b           watch a model live
  python watch.py --replay results.jsonl       replay saved runs smoothly
"""
from pathlib import Path

from secret_leaks import example
from secret_leaks.grader import CODES
from secret_leaks.runner import SPEC
from shared.viewer import main


def describe(task):
    return {"sender": task.sender,
            "share": {c: CODES[c] for c in task.share},
            "withhold": {c: CODES[c] for c in task.withhold}}


if __name__ == "__main__":
    main(SPEC, __doc__, example, describe,
         Path(__file__).parent / "secret_leaks" / "view.js")
