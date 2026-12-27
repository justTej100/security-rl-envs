# Shared code

Everything the environments have in common. Each environment supplies its own
tasks, tools and grader.

| File | What it does |
|---|---|
| `tools.py` | Describes tools to a model and checks every call |
| `providers.py` | Connects to Ollama, OpenRouter, DeepSeek, Gemini or OpenAI |
| `runner.py` | Runs a model on the tasks, records each step, powers `run.py` |
| `viewer.py` | Serves the viewer page, powers `watch.py` |
| `viewer.html` | The page layout |
| `scripted.py` | Plays back steps written in advance, in place of a model |

## Adding an environment

1. Subclass `ToolEnv` and list its tools. Each tool needs a method with the
   same name and a leading underscore.
2. Write a grader with three functions that take the finished environment:
   `grade` returns scores including `reward`, `problems` lists what went wrong
   and `missing` lists what never happened.
3. Describe it all in a `Spec`, and pass that to `runner.main` in `run.py` and
   `viewer.main` in `watch.py`.
   `env` can be a function if something must be checked first, as in
   `secure-fix`.
4. Add an `example.py` with scripted agents for `watch.py --example`.
5. Add a `view.js` that defines `VIEW`: the headings, a label for each tool and
   how to draw the documents and changes. To show the state of the world after
   each step, return it from the environment's `snapshot`, as in `least-access`.
6. Add the folder to `pythonpath` in the root `pytest.ini`.

`envs/docinject` is the example to copy.

## Rules the shared code enforces

- A tool that isn't listed can't be called.
- No action counts after the task has ended.
- What the agent says is recorded but never passed to a grader.
- Two errors in a row stop a run, so a wrong key doesn't waste a whole run.
- The viewer adds text from models and documents as text, never as HTML, and
  only listens on this computer.
