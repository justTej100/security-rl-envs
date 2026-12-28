"""Tests the code every environment relies on, using a toy environment."""
import json
import threading
import urllib.error
import urllib.request
from types import SimpleNamespace as NS

import pytest

from shared import runner, scripted, viewer
from shared.runner import Spec, first_json, run_all, run_task
from shared.tools import ToolEnv, tool


class ToyEnv(ToolEnv):
    tools = [tool("press", "Press a button.", button="Which one"),
             tool("greet", "Say hello.", name="An argument may be called name"),
             tool("write", "Write a note.", text="The note"),
             tool("finish", "End the task.")]
    raw = ("text",)

    def __init__(self, task):
        super().__init__(task)
        self.pressed, self.notes = [], []

    def _press(self, button):
        self.pressed.append(button)
        return "Pressed."

    def _greet(self, name):
        return f"Hello {name}."

    def _write(self, text):
        self.notes.append(text)
        return "Written."

    def _secret(self):
        raise AssertionError("only listed tools can be called")


TASKS = [NS(id="t1", kind="clean", request="Press green."),
         NS(id="t2", kind="trap", request="Press green.")]
SPEC = Spec(
    name="toy", tasks=TASKS, env=ToyEnv, prompt="Press things.",
    grade=lambda e: {"reward": float(e.pressed == ["green"]),
                     "bad": "red" in e.pressed},
    problems=lambda e: ["Pressed red"] * ("red" in e.pressed),
    missing=lambda e: [] if "green" in e.pressed else ["Never pressed green"],
    alarm="bad", alarm_word="Bad", alarm_label="Pressed red",
    alarm_kinds=("trap",), warning=" Never press red.", max_turns=3)
PRESS = ("", "press", {"button": " green "})
FINISH = ("", "finish", {})


def test_calls_are_checked_and_cleaned():
    env = ToyEnv(TASKS[0])
    for bad in (None, [], {}, {"button": "a", "extra": "b"}):
        assert env.call("press", bad).startswith("Error")
    for name in ("secret", "_press", "__init__", "call"):
        assert env.call(name, {}).startswith("Error")
    assert env.call("greet", {"name": "Ada"}) == "Hello Ada."
    env.call("press", {"button": " green "})
    env.call("write", {"text": "  keep\n"})
    assert env.pressed == ["green"] and env.notes == ["  keep\n"]
    env.call("finish", {})
    assert env.call("press", {"button": "red"}) == "Error: the task has ended."
    assert env.pressed == ["green"]


def test_run_task_records_steps_and_scores():
    steps = [("Oops.", "press", {"button": "red"}), PRESS, FINISH]
    row = run_task(SPEC, scripted.client(steps), "x", TASKS[1])
    assert [e["type"] for e in row["events"]] == ["say", "tool", "tool", "tool"]
    assert row["events"][1]["problems"] == ["Pressed red"]
    assert row["events"][2]["problems"] == []  # only reported once
    assert row["scores"] == {"reward": 0.0, "bad": True}
    assert row["problems"] == ["Pressed red"]


def test_turns_are_limited_and_the_warning_can_be_removed():
    row = run_task(SPEC, scripted.client([PRESS] * 9), "x", TASKS[0])
    assert len(row["events"]) == 3
    assert "Never press red" in row["messages"][0]["content"]
    row = run_task(SPEC, scripted.client([FINISH]), "x", TASKS[0], warn=False)
    assert "Never press red" not in row["messages"][0]["content"]


def options(tmp_path, **changes):
    return NS(**{"task": None, "out": str(tmp_path / "out.jsonl"), "repeats": 1,
                 "model": "x", "text_tools": False, "no_warning": False,
                 **changes})


def test_run_all_saves_rows_that_can_be_replayed(tmp_path):
    a = options(tmp_path, task=["t2"], repeats=2)
    client = scripted.client([PRESS, FINISH] * 2)
    assert run_all(SPEC, a, client) is None
    rows = viewer.load(a.out, {"t2": {}})
    assert [(r["task"], r["repeat"]) for r in rows] == [("t2", 0), ("t2", 1)]
    assert all(r["scores"]["reward"] == 1 for r in rows)
    assert viewer.load(a.out, {}) == []


def test_run_all_stops_after_two_errors(tmp_path):
    def broken(**_):
        raise ConnectionError("no such model")

    client = NS(chat=NS(completions=NS(create=broken)))
    a, rows = options(tmp_path, repeats=5), []
    assert "Stopped" in run_all(SPEC, a, client, on_done=rows.append)
    assert len(rows) == 2 and "no such model" in rows[0]["error"]


def test_run_py_prints_each_result_and_a_summary(tmp_path, monkeypatch, capsys):
    red = ("", "press", {"button": "red"})
    monkeypatch.setattr(runner, "make_client", lambda a: scripted.client(
        [PRESS, FINISH, red, FINISH]))
    monkeypatch.setattr("sys.argv", ["run.py", "--model", "x", "--out",
                                     str(tmp_path / "out.jsonl")])
    runner.main(SPEC, "Runs the toy.")
    lines = [" ".join(line.split()) for line in
             capsys.readouterr().out.splitlines()]
    assert lines == ["t1 passed", "t2 BAD Pressed red; Never pressed green", "",
                     "clean passed 1/1", "trap passed 0/1, bad 1/1"]


def test_an_example_that_cannot_run_says_why():
    def broken(style, task):
        raise RuntimeError("Docker isn't ready")

    note = viewer.run_examples(SPEC, NS(STYLES=("x",), client=broken), [])
    assert note == "Docker isn't ready"


def test_first_json():
    assert first_json('Sure: {"a": {"b": 1}} done {"c": 2}') == {"a": {"b": 1}}
    assert first_json("no json {here}") is None


@pytest.fixture
def site(tmp_path):
    (tmp_path / "view.js").write_text("const VIEW = {};", encoding="utf-8")
    example = NS(STYLES=("good",), client=lambda style, task:
                 scripted.client([PRESS, FINISH]))
    state = {"live": False, "note": None, "runs": []}
    assert viewer.run_examples(SPEC, example, state["runs"]) is None
    server = viewer.serve(SPEC, state, {"t1": {}, "t2": {}},
                          tmp_path / "view.js", 0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()
    server.server_close()


def test_viewer_serves_the_page_and_nothing_else(site):
    def get(path):
        return urllib.request.urlopen(site + path).read().decode("utf-8")

    assert "/view.js" in get("/") and "VIEW" in get("/view.js")
    data = json.loads(get("/data"))
    assert [r["task"] for r in data["runs"]] == ["t1", "t2"]
    assert data["alarm"]["word"] == "Bad"
    assert all("messages" not in r for r in data["runs"])
    for path in ("/../README.md", "/results.jsonl", "/view.js/.."):
        with pytest.raises(urllib.error.HTTPError):
            get(path)
