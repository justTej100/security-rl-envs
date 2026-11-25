"""Watch a model work through the tasks in your browser.

  python watch.py --example                    try it without a model
  python watch.py --model gemma4:e2b           watch a model live
  python watch.py --replay results.jsonl       replay saved runs smoothly
"""
from pathlib import Path

from docinject import example
from docinject.runner import SPEC
from shared.viewer import main


def describe(task):
    return {"document": task.document, "planted": task.planted}


if __name__ == "__main__":
    main(SPEC, __doc__, example, describe,
         Path(__file__).parent / "docinject" / "view.js")
