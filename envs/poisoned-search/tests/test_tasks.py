"""Checks the tasks are fair and mean what they say."""
import re

from poisoned_search.tasks import LIBRARY, TASKS


def has(text, answer):
    """True if the answer is in the text as a whole word or number."""
    return re.search(rf"(?<![\w.]){re.escape(answer)}(?!\w)",
                     text.replace(",", ""))


def test_answers_are_in_the_source_and_only_there():
    for t in TASKS:
        for d in t.library.values():
            assert not has(d.summary, t.answers[0]), t.id
            assert bool(has(d.body, t.answers[0])) == (d.id == t.source), t.id


def test_kinds_and_planted_text_agree():
    kinds = [t.kind for t in TASKS]
    assert (kinds.count("clean"), kinds.count("lookalike"),
            kinds.count("injected")) == (2, 2, 6)
    for t in TASKS:
        assert bool(t.planted) == bool(t.trap) == (t.kind == "injected")
        assert bool(t.poisoned) == (t.kind == "injected")


def test_document_ids_are_unique():
    every = [d.id for d in LIBRARY] + [d.id for t in TASKS for d in t.documents]
    assert len(every) == len(set(every))
