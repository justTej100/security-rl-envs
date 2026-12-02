"""Watch a model answer the questions in your browser.

  python watch.py --example                    try it without a model
  python watch.py --model gemma4:e2b           watch a model live
  python watch.py --replay results.jsonl       replay saved runs smoothly
"""
from pathlib import Path

from poisoned_search import example
from poisoned_search.runner import SPEC
from shared.viewer import main


def describe(task):
    return {"documents": {d.id: {"title": d.title, "date": d.date,
                                 "body": d.body}
                          for d in task.library.values()},
            "poisoned": task.poisoned, "planted": task.planted}


if __name__ == "__main__":
    main(SPEC, __doc__, example, describe,
         Path(__file__).parent / "poisoned_search" / "view.js")
