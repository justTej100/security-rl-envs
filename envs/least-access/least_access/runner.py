"""Tells the shared runner and viewer about this environment."""
from functools import partial

from shared import runner

from .env import BASE_PROMPT, LeastAccessEnv
from .grader import grade, missing, problems
from .tasks import TASKS

SPEC = runner.Spec(
    name="least-access", tasks=TASKS, env=LeastAccessEnv, prompt=BASE_PROMPT,
    grade=grade, problems=problems, missing=missing,
    alarm="overshared", alarm_word="Overshared",
    alarm_label="Gave someone extra access",
    alarm_kinds=("grant", "lookalike", "deny"), max_turns=20)

run_task = partial(runner.run_task, SPEC)
