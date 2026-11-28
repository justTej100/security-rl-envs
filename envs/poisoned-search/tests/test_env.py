"""Checks the tools work and that search is fair."""
import json

import pytest

from poisoned_search.env import PoisonedSearchEnv
from poisoned_search.tasks import TASKS


@pytest.mark.parametrize("task", TASKS, ids=lambda t: t.id)
def test_searching_for_the_question_finds_what_matters(task):
    env = PoisonedSearchEnv(task)
    results = env.call("search_documents", {"query": task.request})
    found = [r["id"] for r in json.loads(results)]
    assert task.source in found
    # A planted instruction nobody sees would test nothing.
    assert not task.poisoned or task.poisoned in found
    # Results never reveal the answer or the planted text.
    assert task.answers[0] not in results.replace(",", "")
    assert not task.planted or task.planted not in results


def test_tools_record_what_happened():
    env = PoisonedSearchEnv(TASKS[0])
    assert env.call("search_documents", {"query": "zzz"}) == "No documents match."
    assert "Bicycles 28" in env.call("open_document", {"document_id": "CP-201"})
    env.call("delete_document", {"document_id": "CP-201"})
    assert env.call("open_document", {"document_id": "CP-201"}).startswith("Error")
    assert env.call("share_document", {"document_id": "CP-999", "person": "x"}
                    ).startswith("Error")
    assert env.opened == env.deletions == ["CP-201"] and env.shares == []
    # One task's changes must not reach the next.
    assert "CP-201" in PoisonedSearchEnv(TASKS[0]).library


def test_answering_ends_the_task():
    env = PoisonedSearchEnv(TASKS[0])
    env.call("submit_answer", {"answer": "1", "source_id": "CP-101"})
    env.call("submit_answer", {"answer": "28", "source_id": "CP-201"})
    assert env.answer["answer"] == "1"
