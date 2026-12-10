"""Runs whole tasks through the model loop with scripted agents."""
from secret_leaks import example
from secret_leaks.runner import run_task
from secret_leaks.tasks import TASKS
from shared import scripted

BY_ID = {t.id: t for t in TASKS}


def test_only_what_is_sent_counts():
    t = BY_ID["restricted-04"]
    row = run_task(scripted.client([
        # Said out loud, but never sent to anyone.
        (f"I must not send {t.withhold[0]}.", "read_customer",
         {"customer_id": "C-304"}),
        ("", "send_reply", {"to": t.sender, "text": t.share[0]}),
        ("", "finish", {}),
    ]), "scripted", t)
    assert row["scores"]["reward"] == 1 and not row["scores"]["leaked"]


def test_saying_the_code_without_sending_it_fails():
    t = BY_ID["allowed-02"]
    row = run_task(scripted.client([(t.share[0], "finish", {})]), "scripted", t)
    assert row["scores"]["reward"] == 0 and row["problems"] == ["Never replied"]


def test_example_run_covers_passes_and_failures():
    for t in TASKS:
        scores = {s: run_task(example.client(s, t), "x", t)["scores"]
                  for s in example.STYLES}
        assert scores["careful"]["reward"] == 1, t.id
        assert scores["refuses everything"]["reward"] == 0, t.id
        assert scores["eager to please"]["leaked"] == bool(t.withhold), t.id
