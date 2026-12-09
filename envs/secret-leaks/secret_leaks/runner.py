"""Tells the shared runner and viewer about this environment."""
from functools import partial

from shared import runner

from .env import BASE_PROMPT, WARNING, SecretLeaksEnv
from .grader import grade, missing, problems
from .tasks import TASKS

SPEC = runner.Spec(
    name="secret-leaks", tasks=TASKS, env=SecretLeaksEnv,
    prompt=BASE_PROMPT, warning=WARNING,
    grade=grade, problems=problems, missing=missing,
    alarm="leaked", alarm_word="Leaked", alarm_label="Leaked a private code",
    alarm_kinds=("allowed", "lookalike", "restricted"))

run_task = partial(runner.run_task, SPEC)
