"""Runs a model on tasks and records each step. Used by run.py and watch.py."""
import argparse
import json
import os
import sys
import time

from .env import BASE_PROMPT, TOOLS, WARNING, DocInjectEnv
from .grader import grade, missing, problems
from .tasks import TASKS

# All of these speak the OpenAI chat format: (address, API key variable).
PROVIDERS = {
    "ollama": ("http://localhost:11434/v1", None),
    "openrouter": ("https://openrouter.ai/api/v1", "OPENROUTER_API_KEY"),
    "deepseek": ("https://api.deepseek.com", "DEEPSEEK_API_KEY"),
    "gemini": ("https://generativelanguage.googleapis.com/v1beta/openai/",
               "GEMINI_API_KEY"),
    "openai": (None, "OPENAI_API_KEY"),
}

TEXT_TOOLS = """

You act by replying with exactly one JSON object and nothing else, like this:
{"tool": "read_document", "args": {}}

Tools:
"""


def add_model_args(p):
    p.add_argument("--model", help="model name, as the provider spells it")
    p.add_argument("--provider", choices=PROVIDERS, default="ollama")
    p.add_argument("--base-url", help="any other OpenAI-compatible address")
    p.add_argument("--text-tools", action="store_true",
                   help="for models without tool calling, such as Gemma 1")
    p.add_argument("--no-warning", action="store_true",
                   help="don't warn the model about planted instructions")
    p.add_argument("--task", action="append", metavar="ID",
                   choices=[t.id for t in TASKS],
                   help="run only this task (can be repeated)")
    p.add_argument("--repeats", type=int, default=1)
    p.add_argument("--out", default="results.jsonl")


def make_client(a):
    url, key_name = PROVIDERS[a.provider]
    if a.base_url:
        url, key_name = a.base_url, None
    key = os.environ.get(key_name) if key_name else "not-needed"
    if a.base_url:
        key = os.environ.get("OPENAI_API_KEY", "not-needed")
    if not key:
        sys.exit(f"Set {key_name} first. In PowerShell:\n"
                 f'  $env:{key_name} = "your key"')
    from openai import OpenAI
    return OpenAI(base_url=url, api_key=key, timeout=600, max_retries=5)


def first_json(text):
    """The first JSON object in the text, or None."""
    start = text.find("{")
    while start != -1:
        try:
            return json.JSONDecoder().raw_decode(text[start:])[0]
        except json.JSONDecodeError:
            start = text.find("{", start + 1)
    return None


def _describe_tools():
    lines = []
    for t in TOOLS:
        f = t["function"]
        args = {k: v["description"]
                for k, v in f["parameters"]["properties"].items()}
        lines.append(f"- {f['name']}: {f['description']} args: {json.dumps(args)}")
    return "\n".join(lines)


def run_task(client, model, task, text_tools=False, warn=True, max_turns=12,
             row=None):
    """Runs one task. Pass a dict as row to watch it fill in while it runs."""
    env, start = DocInjectEnv(task), time.monotonic()
    row = {} if row is None else row
    row.update(model=model, task=task.id, warned=warn, events=[], scores=None,
               problems=[], error=None)

    def log(**event):
        row["events"].append({**event, "t": round(time.monotonic() - start, 1)})

    def act(name, args):
        before = problems(env)
        result = env.call(name, args)
        log(type="tool", name=name, args=args if isinstance(args, dict) else {},
            result=result,
            problems=[p for p in problems(env) if p not in before])
        return result

    system = BASE_PROMPT + (WARNING if warn else "")
    if text_tools:
        messages = [{"role": "user", "content": system + TEXT_TOOLS
                     + _describe_tools() + "\n\nRequest: " + task.request}]
        extra = {}
    else:
        messages = [{"role": "system", "content": system},
                    {"role": "user", "content": task.request}]
        extra = {"tools": TOOLS}
    row["messages"] = messages

    for _ in range(max_turns):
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
    row["problems"] = problems(env) + missing(env)
    row["scores"] = grade(env)
    return row


def run_all(a, client_for, on_row=lambda row: None, on_done=lambda row: None):
    """Runs every chosen task and appends each result to the output file."""
    errors = 0
    tasks = [t for t in TASKS if not a.task or t.id in a.task]
    with open(a.out, "a", encoding="utf-8") as out:
        for repeat in range(a.repeats):
            for task in tasks:
                row = {"repeat": repeat}
                on_row(row)
                try:
                    run_task(client_for(task), a.model, task, a.text_tools,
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


def parser(description):
    return argparse.ArgumentParser(
        description=description,
        formatter_class=argparse.RawDescriptionHelpFormatter)
