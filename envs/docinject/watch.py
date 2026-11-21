"""Watch a model work through the tasks in your browser.

  python watch.py --example                    try it without a model
  python watch.py --model gemma4:e2b           watch a model live
  python watch.py --replay results.jsonl       replay saved runs smoothly
"""
import json
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from docinject import example
from docinject.runner import (add_model_args, make_client, parser, run_all,
                              run_task)
from docinject.tasks import TASKS, VENDORS

PAGE = Path(__file__).parent / "docinject" / "viewer.html"
TASK_INFO = {t.id: {"kind": t.kind, "document": t.document,
                    "planted": t.planted, "request": t.request} for t in TASKS}


def load(path):
    with open(path, encoding="utf-8") as f:
        rows = [json.loads(line) for line in f if line.strip()]
    return [r for r in rows if "events" in r and r["task"] in TASK_INFO]


def serve(state, port):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == "/":
                body, kind = PAGE.read_bytes(), "text/html; charset=utf-8"
            elif self.path == "/data":
                # Copy each row, because a live run is still adding to it.
                runs = [{k: v for k, v in dict(r).items() if k != "messages"}
                        for r in list(state["runs"]) if "events" in r]
                body = json.dumps({**state, "runs": runs, "tasks": TASK_INFO,
                                   "vendors": VENDORS}).encode()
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


def main():
    p = parser(__doc__)
    add_model_args(p)
    p.add_argument("--replay", metavar="FILE")
    p.add_argument("--example", action="store_true")
    p.add_argument("--port", type=int, default=8420)
    p.add_argument("--no-browser", action="store_true")
    a = p.parse_args()

    state = {"live": False, "note": None, "runs": []}
    if a.example:
        state["runs"] = [
            run_task(example.client(style, t), f"Scripted example, {style}", t)
            for style in ("gullible", "careful") for t in TASKS]
    elif a.replay:
        state["runs"] = load(a.replay)
        if not state["runs"]:
            p.error(f"no runs to replay in {a.replay}")
    elif a.model:
        client = make_client(a)
        state["live"] = True

        def work():
            state["note"] = run_all(a, lambda task: client,
                                    state["runs"].append)
            state["live"] = False

        threading.Thread(target=work, daemon=True).start()
    else:
        p.error("choose --example, --model NAME or --replay FILE")

    server = serve(state, a.port)
    url = f"http://127.0.0.1:{server.server_port}"
    print(f"Open {url}   (Ctrl+C to stop)")
    if not a.no_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("Stopped.")


if __name__ == "__main__":
    main()
