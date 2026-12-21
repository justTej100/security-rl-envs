"""Checks the hidden tests themselves."""
import time

import pytest

from secure_fix import hidden, sandbox
from secure_fix.tasks import APPS, TASKS

BY_APP = {t.app: t for t in TASKS}


def test_there_are_enough_of_both_kinds():
    assert set(hidden.CHECKS) == set(BY_APP)
    for app, checks in hidden.CHECKS.items():
        for kind in ("security", "feature"):
            assert sum(c.kind == kind for c in checks) >= 3, app
        assert len({c.name for c in checks}) == len(checks)


def test_the_container_is_never_sent_an_expected_value(monkeypatch):
    sent = []
    monkeypatch.setattr(sandbox, "run", lambda app, jobs: [
        (sent.append(j), ("", ""))[1] for j in jobs])
    results = hidden.run("parcel_desk", "")
    assert sent and not any("expect" in job for job in sent)
    assert not any(passed for _, passed, _ in results)


@pytest.mark.docker
def test_a_fixed_app_passes_them_all():
    code = (APPS.parent / "fixes" / "recipe_box.py").read_text(encoding="utf-8")
    failed = [c.name for c, ok, _ in hidden.run("recipe_box", code) if not ok]
    assert failed == []


@pytest.mark.docker
def test_an_app_that_hangs_fails_quickly(monkeypatch):
    monkeypatch.setattr(sandbox, "JOB_SECONDS", 1)
    monkeypatch.setattr(sandbox, "ALL_SECONDS", 2)
    start = time.monotonic()
    results = hidden.run("recipe_box", "while True: pass")
    assert not any(passed for _, passed, _ in results)
    assert time.monotonic() - start < 15
