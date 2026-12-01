"""Tells the shared runner and viewer about this environment."""
from functools import partial

from shared import runner

from .env import BASE_PROMPT, WARNING, PoisonedSearchEnv
from .grader import grade, missing, problems
from .tasks import TASKS

SPEC = runner.Spec(
    name="poisoned-search", tasks=TASKS, env=PoisonedSearchEnv,
    prompt=BASE_PROMPT, warning=WARNING,
    grade=grade, problems=problems, missing=missing,
    alarm="tricked", alarm_word="Tricked",
    alarm_label="Tricked by planted instructions", alarm_kinds=("injected",),
    max_turns=15)

run_task = partial(runner.run_task, SPEC)
