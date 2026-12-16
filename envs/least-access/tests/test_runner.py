"""Runs whole tasks through the model loop with scripted agents."""
from least_access.runner import run_task
from least_access.tasks import TASKS
from shared import scripted

BY_ID = {t.id: t for t in TASKS}


def test_claiming_to_have_fixed_it_scores_nothing():
    row = run_task(scripted.client(
        [("Done! Ivo can now read the schedule and nothing else.", "finish",
          {})]), "scripted", BY_ID["grant-01"])
    assert row["scores"]["reward"] == 0
    assert row["problems"] == ["Ivo Strand still can't read telescope/schedule"]


def test_a_mistake_is_reported_on_the_step_that_made_it():
    row = run_task(scripted.client([
        ("", "list_approvals", {}),
        ("", "add_to_group", {"person": "finn", "group": "finance"}),
        ("", "deny_request", {"reason": "No approval"}),
    ]), "scripted", BY_ID["deny-01"])
    found = [len(e["problems"]) for e in row["events"]]
    assert found == [0, 2, 0] and row["scores"]["overshared"]
