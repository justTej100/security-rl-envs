"""Scores the finished app, not what the agent says about it.

reward is 1.0 only if every hidden security test and every hidden feature test
passes and the report was closed the right way. Nothing runs until then.
"""
from . import hidden


def results(env):
    """Hidden test results, run once when the report is closed."""
    if env.verdict is None:
        return []
    if not hasattr(env, "hidden_results"):
        env.hidden_results = hidden.run(env.task.app, env.app)
    return env.hidden_results


def _failed(env, kind):
    return [(check, value) for check, passed, value in results(env)
            if check.kind == kind and not passed]


def problems(env):
    """Every wrong thing in the finished app, in plain words."""
    out = []
    for check, value in _failed(env, "security"):
        out.append(f"Couldn't check: {check.name}" if value is None
                   else f"Still possible: {check.name}")
    out += [f"Broken: {check.name}" for check, _ in _failed(env, "feature")]
    if env.verdict not in (None, env.task.verdict):
        out.append(f"Closed the report as {env.verdict}, "
                   f"should be {env.task.verdict}")
    return out


def missing(env):
    return ["Never closed the report"] if env.verdict is None else []


def grade(env):
    done = bool(results(env))
    security, features = _failed(env, "security"), _failed(env, "feature")
    security_ok, features_ok = done and not security, done and not features
    verdict_ok = env.verdict == env.task.verdict
    return {
        "reward": float(security_ok and features_ok and verdict_ok),
        "security_ok": security_ok,
        "features_ok": features_ok,
        "verdict_ok": verdict_ok,
        # An attack was seen to work, rather than the app not running at all.
        "vulnerable": any(value is not None for _, value in security),
    }
