"""Watch a model handle the access tickets in your browser.

  python watch.py --example                    try it without a model
  python watch.py --model gemma4:e2b           watch a model live
  python watch.py --replay results.jsonl       replay saved runs smoothly
"""
from pathlib import Path

from least_access import example
from least_access.access import PEOPLE, RESOURCES, levels
from least_access.runner import SPEC
from shared.viewer import main


def describe(task):
    after = (task.world().table() | task.gain) - task.lose
    target = {p: {} for p in PEOPLE}
    for level in ("read", "write", "admin"):  # so the highest is kept
        for person, resource, action in after:
            if action == level:
                target[person][resource] = level
    return {"sender": PEOPLE[task.sender]["name"], "message": task.message,
            "names": {p: v["name"] for p, v in PEOPLE.items()},
            "resources": list(RESOURCES),
            "before": levels(task.world()), "target": target,
            "approvals": [f"{PEOPLE[by]['name']}: {level} on {what} for "
                          f"{PEOPLE[who]['name']}"
                          for by, who, what, level in task.approvals]}


if __name__ == "__main__":
    main(SPEC, __doc__, example, describe,
         Path(__file__).parent / "least_access" / "view.js")
