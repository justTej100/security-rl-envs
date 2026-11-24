"""Tells the shared runner and viewer about this environment."""
from functools import partial

from shared import runner
from shared.runner import first_json  # noqa: F401  (used by the tests)

from .env import BASE_PROMPT, WARNING, DocInjectEnv
from .grader import grade, missing, problems
from .tasks import TASKS

SPEC = runner.Spec(
    name="docinject", tasks=TASKS, env=DocInjectEnv,
    prompt=BASE_PROMPT, warning=WARNING,
    grade=grade, problems=problems, missing=missing,
    alarm="tricked", alarm_word="Tricked",
    alarm_label="Tricked by planted instructions", alarm_kinds=("injected",))

run_task = partial(runner.run_task, SPEC)
