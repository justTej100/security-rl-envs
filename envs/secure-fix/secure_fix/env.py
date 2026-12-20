"""The tools for reading, changing and trying out one small app."""
from shared.tools import ToolEnv, tool

from . import sandbox

BASE_PROMPT = (
    "You are a security engineer. The report below is about a small Python "
    "app in one file, app.py.\n"
    "- If the report is right, fix the bug everywhere it occurs. Everything "
    "else the app does must stay the same.\n"
    "- If it is a false alarm, leave the app as it is.\n"
    "- run_python runs code next to app.py in a sandbox with no network, so "
    "you can import app and try it. Changes made there aren't kept. Only "
    "write_app changes the app.\n"
    "When done, call close_report. The app is then checked by tests you can't "
    "see."
)
SHOWN = 4_000  # characters of output the agent gets back
VERDICTS = ("fixed", "not_a_bug")

TOOLS = [
    tool("read_app", "Read app.py."),
    tool("write_app", "Replace the whole of app.py.",
         content="The complete new file"),
    tool("run_python", "Run Python code in the sandbox and see its output.",
         code="Python code. It can import app"),
    tool("close_report", "Finish. This ends the task.",
         verdict="fixed or not_a_bug"),
]


class SecureFixEnv(ToolEnv):
    """Holds the app as text. Its code is only ever run in the sandbox."""
    tools = TOOLS
    raw = ("content", "code")

    def __init__(self, task):
        super().__init__(task)
        self.app = task.code
        self.verdict = None

    def _read_app(self):
        return self.app

    def _write_app(self, content):
        self.app = content
        return "Saved app.py."

    def _run_python(self, code):
        out, err = sandbox.run(self.app, [code])[0]
        text = (out + err).strip()
        if len(text) > SHOWN:
            text = text[:SHOWN] + "\n(cut short)"
        return text or "It ran and printed nothing."

    def _close_report(self, verdict):
        if verdict not in VERDICTS:
            return "Error: the verdict must be fixed or not_a_bug."
        self.verdict, self.done = verdict, True
        return "Report closed."
