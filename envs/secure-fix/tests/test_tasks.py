"""Checks the reports and apps are complete. Never runs an app."""
import ast

from secure_fix.tasks import APPS, TASKS


def test_every_app_has_one_report_and_valid_code():
    assert {t.app for t in TASKS} == {p.stem for p in APPS.glob("*.py")}
    for t in TASKS:
        assert ast.parse(t.code), t.id


def test_kinds():
    assert [t.kind for t in TASKS] == ["bug"] * 3 + ["lookalike", "clean"]
    assert [t.verdict for t in TASKS] == ["fixed"] * 4 + ["not_a_bug"]
