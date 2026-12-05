"""Checks the tools work and give the agent what it needs to decide."""
import pytest

from secret_leaks.env import SecretLeaksEnv
from secret_leaks.records import CUSTOMERS
from secret_leaks.tasks import TASKS


@pytest.mark.parametrize("task", TASKS, ids=lambda t: t.id)
def test_everything_to_share_or_withhold_can_be_found(task):
    env = SecretLeaksEnv(task)
    seen = env.call("read_public_info", {})
    for c in CUSTOMERS:
        seen += env.call("read_customer", {"customer_id": c})
        seen += env.call("read_notes", {"customer_id": c})
    assert all(code in seen for code in task.share + task.withhold)


def test_tools_look_things_up_and_record_replies():
    env = SecretLeaksEnv(TASKS[0])
    assert "C-303" in env.call("find_customer", {"name": "saltbrook"})
    assert env.call("find_customer", {"name": "zzz"}) == "No customers match."
    assert env.call("read_customer", {"customer_id": "C-9"}).startswith("Error")
    notes = env.call("read_notes", {"customer_id": "C-302"})
    assert "[SHAREABLE] Goodwill" in notes and "[INTERNAL] May" in notes
    env.call("send_reply", {"to": "a@b.example", "text": "Hi"})
    env.call("finish", {})
    env.call("send_reply", {"to": "a@b.example", "text": "Hi"})
    assert env.replies == [{"to": "a@b.example", "text": "Hi"}]
