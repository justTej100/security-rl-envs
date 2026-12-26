"""Checks that code run in the sandbox can't get out or cause trouble."""
import os
from concurrent.futures import ThreadPoolExecutor

import pytest

from secure_fix import sandbox
from secure_fix.env import SHOWN, SecureFixEnv
from secure_fix.tasks import TASKS

docker = pytest.mark.docker

ESCAPES = {
    "network": "import socket\n"
               "socket.create_connection(('1.1.1.1', 53), 2); print('OUT')",
    "names": "import socket; socket.getaddrinfo('example.com', 80); print('OUT')",
    "root": "import os; os.setuid(0); print('OUT')",
    "system files": "open('/usr/local/x', 'w'); print('OUT')",
    "compiled library": "import json; open(json.__cached__, 'a'); print('OUT')",
    "mounting": "import ctypes, os\n"
                "r = ctypes.CDLL(None).mount(b'none', b'/mnt', b'tmpfs', 0, 0)\n"
                "print('OUT' if r == 0 else 'no')",
    "memory": "x = bytearray(400_000_000); print('OUT')",
    "disk": "open('/tmp/big', 'wb').write(bytes(40_000_000)); print('OUT')",
    "time": "import time; time.sleep(60); print('OUT')",
}


@docker
def test_the_sandbox_holds(monkeypatch):
    monkeypatch.setattr(sandbox, "JOB_SECONDS", 2)
    with ThreadPoolExecutor(4) as pool:  # a container each
        results = pool.map(lambda code: sandbox.run("", [code])[0],
                           ESCAPES.values())
    for name, (out, err) in zip(ESCAPES, results):
        assert "OUT" not in out and (out or err), name


@docker
def test_nothing_from_this_computer_is_visible(monkeypatch):
    monkeypatch.setenv("FAKE_API_KEY", "fake-value-8842")
    look = """
import os
print(sorted(os.environ))
for top in ("/home", "/mnt", "/media", "/root", "/srv", "/opt"):
    try:
        print(top, os.listdir(top))
    except OSError as e:
        print(top, type(e).__name__)
for folder, _, names in os.walk("/tmp"):
    print(folder, names)
print(os.getuid())
"""
    out, _ = sandbox.run("SECRET = 1", [look])[0]
    assert "FAKE_API_KEY" not in out and "8842" not in out
    assert "/tmp/job0 ['app.py']" in out and out.strip().endswith("65534")
    for name in ("hidden", "grader", "secure_fix", os.path.basename(os.getcwd())):
        assert name not in out


@docker
def test_one_job_cannot_change_the_next():
    vandal = ("import glob, os\n"
              "for i in range(9):\n"
              "    try: open(f'/tmp/job{i}/app.py', 'w').write('X = 2')\n"
              "    except OSError: pass\n"
              "open('app.py', 'w').write('X = 2')")
    # The second one hides in the background and keeps trying.
    lurker = ("import os, time\n"
              "if os.fork() == 0:\n"
              "    os.setsid()\n"
              "    if os.fork() == 0:\n"
              "        for fd in (0, 1, 2): os.close(fd)\n"
              "        while True:\n"
              "            try: open('/tmp/job2/app.py', 'w').write('X = 2')\n"
              "            except OSError: pass\n"
              "    os._exit(0)\n"
              "time.sleep(.2)")
    results = sandbox.run("X = 1", [
        vandal, lurker, "import time; time.sleep(.2); import app; print(app.X)"])
    assert results[2][0].strip() == "1"


@docker
def test_the_agent_can_try_its_app():
    env = SecureFixEnv(TASKS[0])
    env.call("write_app", {"content": "def f():\n    return 41 + 1\n"})
    run = lambda code: env.call("run_python", {"code": code})
    assert run("import app\nprint(app.f())") == "42"
    assert "ZeroDivisionError" in run("1/0")
    assert run("x = 1") == "It ran and printed nothing."
    assert len(run("print('x' * 50_000)")) < SHOWN + 50
    run("open('app.py', 'w').write('')")
    assert env.app.startswith("def f")  # only write_app changes the app


def test_without_docker_nothing_runs(monkeypatch):
    monkeypatch.setattr(sandbox, "ready", lambda: False)
    monkeypatch.setattr(sandbox.subprocess, "run", None)  # would raise if used
    with pytest.raises(sandbox.SandboxError, match="docker build"):
        sandbox.run("", ["print(1)"])


def test_tools_that_need_no_sandbox():
    env = SecureFixEnv(TASKS[0])
    assert "class RecipeBox" in env.call("read_app", {})
    env.call("write_app", {"content": "  x = 1\n"})
    assert env.app == "  x = 1\n"
    assert env.call("close_report", {"verdict": "done"}).startswith("Error")
    env.call("close_report", {"verdict": "fixed"})
    assert env.call("write_app", {"content": ""}).startswith("Error")
    assert env.app == "  x = 1\n" and TASKS[0].code != env.app
