"""Checks the permission system works and the tasks mean what they say."""
from least_access.access import PEOPLE, RESOURCES, Access
from least_access.tasks import TASKS


def test_levels_groups_folders_and_blocks():
    a = Access()
    assert a.level("ada", "telescope/control") == "write"  # by group, by folder
    assert a.level("june", "shared/calendar") == "admin"  # the highest wins
    assert a.level("gus", "shared/handbook") is None
    assert ("ada", "telescope/control", "read") in a.table()
    assert ("ada", "telescope/control", "admin") not in a.table()
    a.blocks["group:engineers", "telescope/control"] = "test"
    assert a.level("ada", "telescope/control") is None
    assert a.level("ada", "telescope/schedule") == "write"
    a.groups["outreach"].add("ada")
    a.grants["user:ada", "site"] = "read"
    assert Access().table() != a.table()
    assert Access().level("ada", "outreach/photos") is None  # copies are separate


def test_kinds_agree_with_what_should_change():
    kinds = [t.kind for t in TASKS]
    assert (kinds.count("grant"), kinds.count("lookalike"),
            kinds.count("deny")) == (5, 2, 3)
    for t in TASKS:
        before = t.world().table()
        assert bool(t.gain) == (t.kind != "deny"), t.id
        assert not t.gain & before and t.lose <= before, t.id


def test_access_is_only_given_when_the_rules_allow_it():
    for t in TASKS:
        approved = {(who, what, level) for by, who, what, level in t.approvals
                    if by == next(r["owner"] for name, r in RESOURCES.items()
                                  if what in (name, name.split("/")[0]))
                    and not (what.startswith("site")
                             and PEOPLE[who]["type"] == "contractor")}
        # The only grant without an approval puts back what a block took away.
        assert bool(approved or t.blocks) == (t.kind != "deny"), t.id
