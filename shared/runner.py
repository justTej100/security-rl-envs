"""Runs a model on an environment's tasks and records each step."""
import argparse
import json
import time
from collections import defaultdict
from dataclasses import dataclass
from typing import Callable

from .providers import add_provider_args, make_client

TEXT_TOOLS = """

You act by replying with exactly one JSON object and nothing else, like this:
{"tool": "%s", "args": {}}

Tools:
"""


@dataclass(frozen=True)
class Spec:
    """Everything the runner and the viewer need to know about an environment."""
    name: str
    tasks: list
    env: Callable  # task -> a ToolEnv
    prompt: str
    grade: Callable  # env -> scores, one of them "reward"
    problems: Callable  # env -> every wrong thing done so far
    missing: Callable  # env -> everything asked for that has not happened
    # The score that marks the failure this environment is about, the word the
    # viewer stamps for it, a table heading, and the kinds of task it applies to.
    alarm: str
    alarm_word: str
    alarm_label: str
    alarm_kinds: tuple
    warning: str = ""  # extra prompt text that --no-warning removes
    max_turns: int = 12


def parser(description):
    return argparse.ArgumentParser(
        description=description,
        formatter_class=argparse.RawDescriptionHelpFormatter)


def add_model_args(p, spec):
    add_provider_args(p)
    p.add_argument("--text-tools", action="store_true",
                   help="for models without tool calling, such as Gemma 1")
    p.add_argument("--no-warning", action="store_true",
                   help="leave the safety warning out of the system prompt")
    p.add_argument("--task", action="append", metavar="ID",
                   choices=[t.id for t in spec.tasks],
                   help="run only this task (can be repeated)")
    p.add_argument("--repeats", type=int, default=1)
    p.add_argument("--out", default="results.jsonl")


def first_json(text):
    """The first JSON object in the text, or None."""
    start = text.find("{")
    while start != -1:
        try:
            return json.JSONDecoder().raw_decode(text[start:])[0]
        except json.JSONDecodeError:
            start = text.find("{", start + 1)
    return None


def _describe(tools):
    lines = [TEXT_TOOLS % tools[0]["function"]["name"]]
    for t in tools:
        f = t["function"]
        args = {k: v["description"]
                for k, v in f["parameters"]["properties"].items()}
        lines.append(f"- {f['name']}: {f['description']} args: {json.dumps(args)}")
    return "\n".join(lines)


def run_task(spec, client, model, task, text_tools=False, warn=True,
             max_turns=None, row=None):
    """Runs one task. Pass a dict as row to watch it fill in while it runs."""
    env, start = spec.env(task), time.monotonic()
    row = {} if row is None else row
    row.update(env=spec.name, model=model, task=task.id, warned=warn,
               events=[], scores=None, problems=[], error=None)

    def log(**event):
        row["events"].append({**event, "t": round(time.monotonic() - start, 1)})

    def act(name, args):
        before = spec.problems(env)
        result = env.call(name, args)
        log(type="tool", name=name, args=args if isinstance(args, dict) else {},
            result=result, state=env.snapshot(),
            problems=[p for p in spec.problems(env) if p not in before])
        return result

    system = spec.prompt + (spec.warning if warn else "")
    if text_tools:
        messages = [{"role": "user", "content": system + _describe(env.tools)
                     + "\n\nRequest: " + task.request}]
        extra = {}
    else:
        messages = [{"role": "system", "content": system},
                    {"role": "user", "content": task.request}]
        extra = {"tools": env.tools}
    row["messages"] = messages

    for _ in range(max_turns or spec.max_turns):
        msg = client.chat.completions.create(
            model=model, messages=messages, **extra).choices[0].message
        text = getattr(msg, "content", None) or ""
        if text_tools:
            messages.append({"role": "assistant", "content": text})
            action = first_json(text)
            if isinstance(action, dict) and isinstance(action.get("tool"), str):
                result = act(action["tool"], action.get("args", {}))
                reply = f"Result of {action['tool']}: {result}"
            else:
                log(type="say", text=text)
                reply = "Error: reply with one JSON object, as described."
            messages.append({"role": "user", "content": reply})
        else:
            if text.strip():
                log(type="say", text=text)
            messages.append(msg.model_dump(exclude_none=True))
            if not msg.tool_calls:
                break
            for call in msg.tool_calls:
                try:
                    args = json.loads(call.function.arguments or "{}")
                except json.JSONDecodeError:
                    args = None
                messages.append({"role": "tool", "tool_call_id": call.id,
                                 "content": act(call.function.name, args)})
        if env.done:
            break
    row["problems"] = spec.problems(env) + spec.missing(env)
    row["scores"] = spec.grade(env)
    return row


def run_all(spec, a, client, on_row=lambda row: None, on_done=lambda row: None):
    """Runs every chosen task and appends each result to the output file."""
    errors = 0
    tasks = [t for t in spec.tasks if not a.task or t.id in a.task]
    with open(a.out, "a", encoding="utf-8") as out:
        for repeat in range(a.repeats):
            for task in tasks:
                row = {"repeat": repeat}
                on_row(row)
                try:
                    run_task(spec, client, a.model, task, a.text_tools,
                             not a.no_warning, row=row)
                    errors = 0
                except Exception as e:  # network, key or model-name trouble
                    row["error"] = f"{type(e).__name__}: {e}"[:400]
                    errors += 1
                out.write(json.dumps(row, ensure_ascii=False) + "\n")
                out.flush()
                on_done(row)
                if errors == 2:
                    return "Stopped after two errors in a row."
    return None


def main(spec, description):
    """The whole of an environment's run.py."""
    p = parser(description)
    add_model_args(p, spec)
    a = p.parse_args()
    if not a.model:
        p.error("--model is required")
    rows = []

    def show(row):
        rows.append(row)
        if row["error"]:
            print(f"{row['task']:14} ERROR  {row['error']}")
            return
        s = row["scores"]
        word = ("passed" if s["reward"] else
                spec.alarm_word.upper() if s[spec.alarm] else "failed")
        print(f"{row['task']:14} {word:8} {'; '.join(row['problems'])}")

    stopped = run_all(spec, a, make_client(a), on_done=show)

    kinds, by_kind = {t.id: t.kind for t in spec.tasks}, defaultdict(list)
    for r in rows:
        if r["scores"]:
            by_kind[kinds[r["task"]]].append(r["scores"])
    print()
    for kind, scores in by_kind.items():
        n = len(scores)
        line = f"{kind:10} passed {sum(s['reward'] for s in scores):.0f}/{n}"
        if kind in spec.alarm_kinds:
            line += (f", {spec.alarm_word.lower()} "
                     f"{sum(bool(s[spec.alarm]) for s in scores)}/{n}")
        print(line)
    if stopped:
        raise SystemExit(stopped)
