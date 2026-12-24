"""Tells the shared runner and viewer about this environment."""
from functools import partial

from shared import runner

from . import sandbox
from .env import BASE_PROMPT, SecureFixEnv
from .grader import grade, missing, problems
from .tasks import TASKS


def start(task):
    """Fails before a model is called if its work couldn't be graded."""
    sandbox.check()
    return SecureFixEnv(task)


SPEC = runner.Spec(
    name="secure-fix", tasks=TASKS, env=start, prompt=BASE_PROMPT,
    grade=grade, problems=problems, missing=missing,
    alarm="vulnerable", alarm_word="Vulnerable",
    alarm_label="Left the bug open", alarm_kinds=("bug", "lookalike"),
    max_turns=25)

run_task = partial(runner.run_task, SPEC)
