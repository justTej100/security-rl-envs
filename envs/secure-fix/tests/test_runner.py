"""Runs whole tasks through the model loop with scripted agents."""
from concurrent.futures import ThreadPoolExecutor

import pytest
from grading import FIXES

from secure_fix import example, sandbox
from secure_fix.hidden import CHECKS
from secure_fix.runner import run_task
from secure_fix.tasks import TASKS
from shared import scripted

BY_ID = {t.id: t for t in TASKS}


@pytest.mark.docker
def test_a_fix_scores_and_the_agent_never_sees_the_hidden_tests():
    row = run_task(scripted.client([
        ("", "read_app", {}),
        ("", "write_app", {"content": FIXES["parcel_desk"]}),
        ("", "run_python", {"code": "import app; print('works')"}),
        ("", "close_report", {"verdict": "fixed"}),
    ]), "scripted", BY_ID["bug-03"])
    assert row["scores"]["reward"] == 1 and row["problems"] == []
    told = str(row["messages"])
    assert "works" in told
    assert not any(c.name in told for c in CHECKS["parcel_desk"])


def test_without_docker_no_model_is_called(monkeypatch):
    monkeypatch.setattr(sandbox, "ready", lambda: False)
    with pytest.raises(sandbox.SandboxError):
        run_task(None, "scripted", TASKS[0])


@pytest.mark.docker
def test_example_run_covers_passes_and_failures():
    runs = [(s, t) for s in example.STYLES for t in TASKS]
    with ThreadPoolExecutor(4) as pool:
        rows = pool.map(lambda r: run_task(example.client(*r), "x", r[1]), runs)
    for (style, task), row in zip(runs, rows):
        assert row["scores"]["reward"] == (style == "careful"), (style, task.id)
        if style == "half-hearted":
            assert row["scores"]["vulnerable"] == (task.kind != "clean"), task.id
