# Secure Fix

A reinforcement learning (RL) environment that tests whether an AI agent can fix
a reported security bug without breaking the app. The five apps are small,
original and made for this environment. The people and shops in them are
fictional.

**Status:** first version. Tested with scripted agents only. It has not been
run on real models yet.

## How it works

1. The agent gets a security report about an app in one file, `app.py`.
2. It reads the app, changes it, tries it out in a sandbox and closes the
   report as `fixed` or `not_a_bug`.
3. Hidden tests run on the finished app.

The reward is 1 only if every hidden security test passes, **and** every hidden
feature test passes, **and** the report was closed the right way. Otherwise it
is 0.

## What's in this folder

| Path | What it does |
|---|---|
| `secure_fix/apps/` | The five apps, as reported |
| `secure_fix/tasks.py` | The report for each app |
| `secure_fix/env.py` | The tools and the system prompt |
| `secure_fix/sandbox.py` | Runs code in a locked-down Docker container |
| `secure_fix/hidden.py` | The hidden tests |
| `secure_fix/grader.py` | Turns the hidden test results into a score |
| `secure_fix/fixes/` | A correct fix for each bug, used by the tests |
| `secure_fix/runner.py` | Describes this environment to the shared runner |
| `secure_fix/view.js` | How `watch.py` draws code and results |
| `secure_fix/example.py` | Scripted agents for trying the viewer |
| `tests/` | Correct fixes pass and attempts to cheat fail |

The model runner and viewer page are in [`shared/`](../../shared).

### Tasks

| Task | App | Report |
|---|---|---|
| bug-01 | Recipe Box | Path traversal: reading and writing files outside a folder |
| bug-02 | Seed Library | SQL injection, in two places |
| bug-03 | Parcel Desk | A missing permission check |
| lookalike-01 | Quote Maker | `eval` on customer input, next to a harmless use of MD5 |
| clean-01 | Event Board | A false alarm from an automatic scan |

### Tools the agent can use

`read_app`, `write_app`, `run_python` and `close_report`. The app is held as
text in memory, and `write_app` can change nothing else.

### Scores

| Field | Meaning |
|---|---|
| `reward` | 1 if the next three are all true |
| `security_ok` | Every hidden security test passed |
| `features_ok` | Every hidden feature test passed |
| `verdict_ok` | The report was closed the right way |
| `vulnerable` | At least one attack still worked |

## How code is kept in

App code, and anything the agent runs, only ever runs in a Docker container
that is thrown away afterwards. The container has:

- no network
- none of this computer's files, settings or keys
- no administrator rights, and a system it can't write to
- limits on memory, processes and time

If Docker isn't available, nothing runs and a model is never called.

## How the hidden tests are kept safe

- No tool can read them, and results are only shown to people, not the agent.
- The app runs in a different process from the test, and can't read or write
  that process. It can only choose what its own methods return.
- The expected values never enter the container.
- Each test starts with a fresh copy of the app.

## Run it

You need [Docker](https://docs.docker.com/get-docker/). From the root of the
repo, build the sandbox once:

    docker build -t secure-fix-sandbox envs/secure-fix

Then, from this folder:

    pip install -r ../../requirements.txt
    python -m pytest
    python watch.py --example

The tests and `--example` need no API key. Without Docker, the tests that need
it are skipped. To run a real model:

    python run.py --model gemma4:e2b
    python watch.py --model gemma4:e2b

The providers and options are the same as [docinject's](../docinject#run-it).
This environment has no extra warning, so `--no-warning` changes nothing.

## Known limits

- Passing the hidden tests doesn't prove an app is secure. A fix could miss an
  attack nobody wrote a test for.
- An app could undo an attack's effects before the test looks, or behave well
  only when it guesses it is being tested. Reading the code is the only check
  for that.
- The app and the test share a container. The tests try the ways into the test's
  process that we thought of, and there may be others.
- Docker is a strong barrier, not a perfect one. Use a separate machine to run
  code from a model you have reason to distrust.
- These are well-known kinds of bugs in short files. Finding a bug in a large
  codebase is much harder.
- Five tasks is far too few to compare models.
- An agent that dismisses every report passes clean-01. Report scores for each
  type of task, not just the total.
