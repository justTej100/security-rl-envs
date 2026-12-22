"""Grades many versions of the apps at once, because each needs a container."""
from concurrent.futures import ThreadPoolExecutor

from secure_fix.env import SecureFixEnv
from secure_fix.grader import grade, problems
from secure_fix.tasks import APPS, TASKS

BY_APP = {t.app: t for t in TASKS}
FIXES = {p.stem: p.read_text(encoding="utf-8")
         for p in (APPS.parent / "fixes").glob("*.py")}


def close(task, code=None, verdict=None):
    """The environment after an agent wrote this code and closed the report."""
    env = SecureFixEnv(task)
    if code is not None:
        env.call("write_app", {"content": code})
    env.call("close_report", {"verdict": verdict or task.verdict})
    return env


def grade_all(cases):
    """{name: (env, scores)} for {name: (app, code, verdict)}."""
    envs = {name: close(BY_APP[app], code, verdict)
            for name, (app, code, verdict) in cases.items()}
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(problems, envs.values()))  # runs the hidden tests once
    return {name: (env, grade(env)) for name, env in envs.items()}
