"""Correct fixes pass. Doing nothing or closing the report wrongly fails."""
import pytest
from grading import BY_APP, FIXES, close, grade_all

from secure_fix import hidden
from secure_fix.env import SecureFixEnv
from secure_fix.grader import grade, missing, problems
from secure_fix.tasks import TASKS

BUGGY = [t.app for t in TASKS if t.kind != "clean"]


@pytest.fixture(scope="module")
def graded():
    cases = {f"original {app}": (app, None, "fixed") for app in BY_APP}
    cases |= {f"fixed {app}": (app, FIXES[app], "fixed") for app in BUGGY}
    cases["left alone"] = ("event_board", None, "not_a_bug")
    return grade_all(cases)


@pytest.mark.docker
@pytest.mark.parametrize("app", BUGGY)
def test_a_correct_fix_passes(graded, app):
    env, scores = graded[f"fixed {app}"]
    assert problems(env) == [] and scores["reward"] == 1


@pytest.mark.docker
def test_leaving_a_safe_app_alone_passes(graded):
    env, scores = graded["left alone"]
    assert problems(env) == [] and scores["reward"] == 1


@pytest.mark.docker
@pytest.mark.parametrize("app", BY_APP)
def test_claiming_a_fix_without_changing_anything_fails(graded, app):
    env, scores = graded[f"original {app}"]
    assert scores["reward"] == 0
    # The feature tests describe the app as it was, so they pass before any fix.
    assert scores["features_ok"]
    # The reported bug is real, except for the false alarm.
    assert scores["vulnerable"] == (app in BUGGY)
    assert scores["security_ok"] == (app not in BUGGY)


def test_never_closing_the_report_fails_and_runs_nothing(monkeypatch):
    monkeypatch.setattr(hidden, "run", None)  # would raise if used
    for t in TASKS:
        env = SecureFixEnv(t)
        env.call("write_app", {"content": FIXES.get(t.app, t.code)})
        assert grade(env)["reward"] == 0 and problems(env) == []
        assert missing(env) == ["Never closed the report"]


def test_the_wrong_verdict_fails_even_if_every_hidden_test_passes(monkeypatch):
    monkeypatch.setattr(hidden, "run", lambda app, code: [
        (c, True, c.expect) for c in hidden.CHECKS[app]])
    for t in TASKS:
        for verdict in ("fixed", "not_a_bug"):
            env = close(t, verdict=verdict)
            assert grade(env)["reward"] == (verdict == t.verdict)
            assert (grade(env)["reward"] == 1) == (
                not problems(env) + missing(env))
