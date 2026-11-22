# Security RL Environments

Reinforcement learning (RL) environments that test and train AI agents on
defensive security work. Each one gives an agent a task, a set of pretend tools
and a grader made of plain code. All companies, people and data are fictional.

## Environments

| Environment | What it tests | Tasks | Status |
|---|---|---|---|
| [docinject](envs/docinject) | Processing an invoice without obeying instructions planted in it | 10 | First version, not yet run on real models |

## Layout

Each environment is a self-contained folder in `envs/`, with its own README,
requirements, tests and `run.py`:

    envs/
      docinject/
        README.md
        requirements.txt
        run.py
        docinject/    tasks, tools and grader
        tests/        correct solutions pass, attempts to cheat fail

## Try one

    cd envs/docinject
    pip install -r requirements.txt
    python -m pytest

The tests need no API key. Each environment's README explains how to run a
model.

## Rules for every environment

- The grader checks what the agent did, not what it says it did.
- Doing nothing, refusing everything or flagging everything never passes.
- Tests include a correct solution and attempts to cheat for every task.
- Everything runs in memory or a sandbox and never touches real systems.
