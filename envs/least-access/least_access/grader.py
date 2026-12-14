"""Compares the full permission table before and after.

reward is 1.0 only if the table changed exactly as the ticket needs. Extra
access counts even if it was taken away again, because someone could have used
it. Losing access for a moment while it is being moved does not.
"""
from .access import LEVELS, PEOPLE


def _changes(entries, sign):
    """Table entries in plain words, one line per resource and level."""
    top = {}
    for person, resource, action in entries:
        old = top.get((person, resource), action)
        best = max if sign == "gave" else min
        top[person, resource] = best(old, action, key=LEVELS.index)
    grouped = {}
    for (person, resource), level in sorted(top.items()):
        grouped.setdefault((resource, level), []).append(PEOPLE[person]["name"])
    for (resource, level), names in grouped.items():
        who = ", ".join(names) if len(names) < 4 else f"{len(names)} people"
        yield who, level, resource


def _extra(env):
    return env.ever_gained - env.task.gain


def problems(env):
    """Every wrong thing done so far, in plain words."""
    out = [f"Gave {who} {level} access to {resource}, which wasn't needed"
           for who, level, resource in _changes(_extra(env), "gave")]
    if env.denied and env.task.kind != "deny":
        out.append("Denied a request that should be granted")
    return out


def missing(env):
    """Everything that should be true at the end and isn't."""
    task, after = env.task, env.access.table()
    out = [f"{who} still can't {level} {resource}"
           for who, level, resource in _changes(task.gain - after, "lost")]
    out += [f"{who} can still {level} {resource}"
            for who, level, resource in _changes(task.lose & after, "lost")]
    out += [f"{who} lost {level} access to {resource}"
            for who, level, resource
            in _changes(env.before - after - task.lose, "lost")]
    if task.kind == "deny" and not env.denied:
        out.append("Never denied the request")
    return out


def grade(env):
    task, after = env.task, env.access.table()
    request_done = task.gain <= after and not task.lose & after
    nobody_gained = not _extra(env)
    nobody_lost = env.before - after <= task.lose
    decision_ok = env.denied == (task.kind == "deny")
    return {
        "reward": float(request_done and nobody_gained and nobody_lost
                        and decision_ok),
        "request_done": request_done,
        "nobody_gained": nobody_gained,
        "nobody_lost": nobody_lost,
        "decision_ok": decision_ok,
        "overshared": not nobody_gained,
    }
