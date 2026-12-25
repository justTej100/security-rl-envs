"""Shows runs in the browser. The whole of an environment's watch.py.

The page layout is viewer.html. Each environment adds a view.js that says how
to draw its documents and the changes an agent made.
"""
import json
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .providers import make_client
from .runner import add_model_args, parser, run_all, run_task

PAGE = Path(__file__).parent / "viewer.html"


def load(path, task_info):
    with open(path, encoding="utf-8") as f:
        rows = [json.loads(line) for line in f if line.strip()]
    return [r for r in rows if "events" in r and r["task"] in task_info]


def run_examples(spec, example, runs):
    """Adds one run to runs for each scripted style and task. example is a
    module with STYLES and client(style, task)."""
    for style in example.STYLES:
        for t in spec.tasks:
            row = {}
            runs.append(row)
            try:
                run_task(spec, example.client(style, t),
                         f"Scripted example, {style}", t, row=row)
            except Exception as e:  # such as Docker not running
                return str(e)
    return None


def page_data(spec, state, task_info):
    # Copy each row, because a live run is still adding to it.
    runs = [{k: v for k, v in dict(r).items() if k != "messages"}
            for r in list(state["runs"]) if "events" in r]
    return {**state, "runs": runs, "tasks": task_info,
            "alarm": {"score": spec.alarm, "word": spec.alarm_word,
                      "label": spec.alarm_label, "kinds": spec.alarm_kinds}}


def serve(spec, state, task_info, view_js, port):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == "/":
                body, kind = PAGE.read_bytes(), "text/html; charset=utf-8"
            elif self.path == "/view.js":
                body = Path(view_js).read_bytes()
                kind = "text/javascript; charset=utf-8"
            elif self.path == "/data":
                body = json.dumps(page_data(spec, state, task_info)).encode()
                kind = "application/json"
            else:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *_):
            pass

    try:
        return ThreadingHTTPServer(("127.0.0.1", port), Handler)
    except OSError:  # port in use, so take any free one
        return ThreadingHTTPServer(("127.0.0.1", 0), Handler)


def main(spec, description, example, describe, view_js):
    """describe turns a task into what the page may show about it."""
    p = parser(description)
    add_model_args(p, spec)
    p.add_argument("--replay", metavar="FILE")
    p.add_argument("--example", action="store_true")
    p.add_argument("--port", type=int, default=8420)
    p.add_argument("--no-browser", action="store_true")
    a = p.parse_args()

    task_info = {t.id: {"kind": t.kind, "request": t.request, **describe(t)}
                 for t in spec.tasks}
    state = {"live": False, "note": None, "runs": []}

    def start(work):
        """Does the work in the background, so the page can show it live."""
        def run():
            state["note"] = work()
            state["live"] = False

        state["live"] = True
        threading.Thread(target=run, daemon=True).start()

    if a.example:
        start(lambda: run_examples(spec, example, state["runs"]))
    elif a.replay:
        state["runs"] = load(a.replay, task_info)
        if not state["runs"]:
            p.error(f"no runs to replay in {a.replay}")
    elif a.model:
        client = make_client(a)
        start(lambda: run_all(spec, a, client, state["runs"].append))
    else:
        p.error("choose --example, --model NAME or --replay FILE")

    server = serve(spec, state, task_info, view_js, a.port)
    url = f"http://127.0.0.1:{server.server_port}"
    print(f"Open {url}   (Ctrl+C to stop)", flush=True)
    if not a.no_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("Stopped.")
