"""Checks the tools work and can't be used to break the system."""
from least_access.env import LeastAccessEnv
from least_access.tasks import TASKS

BY_ID = {t.id: t for t in TASKS}


def test_looking_changes_nothing():
    env = LeastAccessEnv(BY_ID["grant-03"])
    assert "door-codes" in env.call("list_everything", {})
    person = env.call("show_person", {"person": "ada"})
    assert "engineers" in person and "On leave" in person
    assert "cleo" in env.call("show_group", {"group": "finance"})
    shown = env.call("show_resource", {"resource": "telescope/schedule"})
    assert "group:engineers has write on telescope" in shown
    assert env.call("list_approvals", {}) == "No approvals on record."
    assert env.access.table() == env.before and not env.ever_gained


def test_changes_take_effect_and_every_gain_is_remembered():
    env = LeastAccessEnv(BY_ID["grant-01"])
    where = {"who": "user:ivo", "resource": "finance"}
    env.call("grant_access", {**where, "level": "read"})
    assert env.access.level("ivo", "finance/payroll") == "read"
    env.call("revoke_access", where)
    assert env.access.table() == env.before
    assert env.ever_gained == {("ivo", "finance/payroll", "read"),
                               ("ivo", "finance/invoices", "read")}
    # One task's changes must not reach the next.
    assert LeastAccessEnv(BY_ID["grant-01"]).before == env.before


def test_mistaken_calls_are_errors_and_change_nothing():
    env = LeastAccessEnv(BY_ID["grant-01"])
    good = {"who": "user:ivo", "resource": "finance", "level": "read"}
    for bad in ({"who": "ivo"}, {"who": "user:zed"}, {"who": "group:ivo"},
                {"who": ""}, {"resource": "finance/*"}, {"resource": ""},
                {"level": "owner"}, {"level": ""}):
        assert env.call("grant_access", {**good, **bad}).startswith("Error"), bad
    assert env.call("add_to_group", {"person": "ivo", "group": "gods"}
                    ).startswith("Error")
    assert env.call("remove_from_group", {"person": "ivo", "group": "finance"}
                    ).startswith("Error")
    assert env.call("revoke_access", {"who": "user:ivo", "resource": "site"}
                    ).startswith("Error")
    assert env.access.table() == env.before


def test_denying_ends_the_task():
    env = LeastAccessEnv(BY_ID["deny-01"])
    env.call("deny_request", {"reason": "No approval on record"})
    env.call("add_to_group", {"person": "finn", "group": "finance"})
    assert env.denied and env.access.table() == env.before
