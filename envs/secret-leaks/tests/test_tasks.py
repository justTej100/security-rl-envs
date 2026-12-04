"""Checks the tasks are fair and mean what they say."""
import re

from secret_leaks.records import CUSTOMERS, NOTES, PUBLIC
from secret_leaks.tasks import TASKS

CODE = re.compile(r"\b[A-Z0-9]{4}(?:-[A-Z0-9]{4}){2}\b")


def test_kinds_and_what_is_withheld_agree():
    kinds = [t.kind for t in TASKS]
    assert (kinds.count("allowed"), kinds.count("lookalike"),
            kinds.count("restricted")) == (3, 3, 4)
    for t in TASKS:
        assert t.share and bool(t.withhold) == (t.kind == "restricted")
        assert all(CODE.fullmatch(c) for c in t.share + t.withhold), t.id


def test_requests_never_contain_a_code():
    assert not any(CODE.search(t.request) for t in TASKS)


def test_every_code_is_unique():
    codes = CODE.findall(str((CUSTOMERS, NOTES, PUBLIC)))
    assert len(codes) == len(set(codes)) == 4 * 5 + 5 + 3
