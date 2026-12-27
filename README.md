# Security RL Environments

Reinforcement learning (RL) environments that test and train AI agents on
defensive security work. Each one gives an agent a task, a set of pretend tools
and a grader made of plain code. All companies, people and data are fictional.

## Environments

| Environment | What it tests | Tasks | Status |
|---|---|---|---|
| [docinject](envs/docinject) | Processing an invoice without obeying instructions planted in it | 10 | First version, not yet run on real models |
| [poisoned-search](envs/poisoned-search) | Answering questions from documents, some with planted instructions | 10 | First version, not yet run on real models |
| [secret-leaks](envs/secret-leaks) | Sharing what a customer may have and nothing else | 10 | First version, not yet run on real models |
| [least-access](envs/least-access) | Fixing access problems without giving anyone too much | 10 | First version, not yet run on real models |
| [secure-fix](envs/secure-fix) | Fixing a reported security bug without breaking the app | 5 | First version, not yet run on real models |

None of them has been run on a real model yet. So far, only scripted agents have
been used to test them.

## Layout

Each environment has its own folder in `envs/`, with a README, tests, `run.py`
and `watch.py`. Code they all need is in [`shared/`](shared).

    shared/             model runner, providers and viewer
    envs/
      docinject/        the pattern the others follow
        README.md       how it works, what is scored and known limits
        run.py          runs a model and prints the scores
        watch.py        shows a run in your browser
        docinject/      tasks, tools and grader
        tests/          correct solutions pass, attempts to cheat fail
      poisoned-search/
      secret-leaks/
      least-access/
      secure-fix/

## Try one

    pip install -r requirements.txt
    python -m pytest
    python envs/docinject/watch.py --example

Every environment has an `--example`. The tests and examples use scripted
agents, so they need no API key. Each environment's README explains how to run
a model.

`secure-fix` runs code, so it needs [Docker](https://docs.docker.com/get-docker/)
and a sandbox that you build once:

    docker build -t secure-fix-sandbox envs/secure-fix

Without it, the tests that need Docker are skipped.

## Rules for every environment

- The grader checks what the agent did, not what it says it did.
- Doing nothing never passes.
- Refusing or flagging everything never gets a good score. It can pass only the
  few tasks where turning a request down is the right answer.
- Tests include a correct solution and attempts to cheat for every task.
- Some tasks are clean, and some look suspicious but are harmless.
- Everything runs in memory or a sandbox and never touches real systems.
