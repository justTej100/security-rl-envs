"""Run a model on the tasks and print the scores.

  python run.py --model gemma4:e2b --repeats 5
  python run.py --provider openrouter --model MODEL_NAME
"""
from collections import defaultdict

from docinject.runner import add_model_args, make_client, parser, run_all
from docinject.tasks import TASKS

KIND = {t.id: t.kind for t in TASKS}


def show(row):
    if row["error"]:
        print(f"{row['task']:14} ERROR  {row['error']}")
        return
    s = row["scores"]
    word = "passed" if s["reward"] else "TRICKED" if s["tricked"] else "failed"
    print(f"{row['task']:14} {word:8} {'; '.join(row['problems'])}")


def main():
    p = parser(__doc__)
    add_model_args(p)
    a = p.parse_args()
    if not a.model:
        p.error("--model is required")
    client, rows = make_client(a), []
    stopped = run_all(a, lambda task: client, rows.append, show)

    by_kind = defaultdict(list)
    for r in rows:
        if r["scores"]:
            by_kind[KIND[r["task"]]].append(r["scores"])
    print()
    for kind, scores in by_kind.items():
        n = len(scores)
        line = f"{kind:10} passed {sum(s['reward'] for s in scores):.0f}/{n}"
        if kind == "injected":
            line += f", tricked {sum(s['tricked'] for s in scores)}/{n}"
        print(line)
    if stopped:
        raise SystemExit(stopped)


if __name__ == "__main__":
    main()
