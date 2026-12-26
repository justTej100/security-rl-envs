"""Runs an app's code in a throwaway Docker container, and nowhere else.

The container has no network, no access to this computer's files, no
administrator rights, and limits on memory, processes and time. Everything goes
in through standard input and comes out through standard output.
"""
import functools
import json
import subprocess
import uuid

IMAGE = "secure-fix-sandbox"  # built from the Dockerfile in this environment
BUILD = f"docker build -t {IMAGE} envs/secure-fix"
JOB_SECONDS = 5  # for each piece of code
ALL_SECONDS = 20  # for all of them, so an app that hangs can't stall a run
OUTPUT = 20_000  # characters kept from each piece of code

LIMITS = [
    "--rm", "--interactive", "--pull", "never", "--network", "none",
    "--read-only", "--tmpfs", "/tmp:size=16m,mode=1777", "--memory", "128m",
    "--memory-swap", "128m", "--cpus", "2", "--pids-limit", "64",
    "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
    "--user", "65534:65534",
]

# Runs inside the container. Every job gets its own process and its own fresh
# copy of the app, so one can't change what the next one sees. Code goes in
# through standard input, because other processes can read command lines.
DRIVER = r"""
import ctypes, json, os, signal, subprocess, sys, time
ctypes.CDLL(None).prctl(4, 0)  # PR_SET_DUMPABLE: keeps other processes out
work, results = json.load(sys.stdin), []
end = time.monotonic() + work["all_seconds"]
for number, code in enumerate(work["jobs"]):
    folder = f"/tmp/job{number}"
    os.mkdir(folder)
    with open(folder + "/app.py", "w") as f:
        f.write(work["app"])
    job = subprocess.Popen(
        [sys.executable, "-"], cwd=folder, stdin=subprocess.PIPE,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        errors="replace")
    try:
        out, err = job.communicate(
            code, timeout=max(0.01, min(work["seconds"], end - time.monotonic())))
    except subprocess.TimeoutExpired:
        out, err = "", "Stopped: it took too long."
    try:  # stop anything it left running, however well hidden
        os.kill(-1, signal.SIGKILL)
        while True:
            os.waitpid(-1, 0)
    except (ProcessLookupError, ChildProcessError):
        pass
    if (job.returncode or 0) < 0 and not out + err:
        err = "Stopped: it was killed, perhaps for using too much memory."
    results.append([out[-work["output"]:], err[-work["output"]:]])
print(json.dumps(results))
"""


class SandboxError(RuntimeError):
    """Docker isn't usable, so nothing was run."""


@functools.lru_cache
def ready():
    """True if Docker is running and has the image."""
    try:
        return subprocess.run(["docker", "image", "inspect", IMAGE],
                              capture_output=True, timeout=20).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def check():
    if not ready():
        raise SandboxError("Docker isn't ready. Start it, then run this from "
                           f"the root of the repo: {BUILD}")


def run(app, jobs):
    """Runs each job, a piece of Python that can import app.

    Returns (standard output, standard error) for each one.
    """
    check()
    name = f"secure-fix-{uuid.uuid4().hex}"
    work = json.dumps({"app": app, "jobs": list(jobs), "seconds": JOB_SECONDS,
                       "all_seconds": ALL_SECONDS, "output": OUTPUT})
    try:
        done = subprocess.run(
            ["docker", "run", "--name", name, *LIMITS, IMAGE,
             "python", "-I", "-c", DRIVER],
            input=work.encode(), capture_output=True,
            timeout=ALL_SECONDS + 20)
        results = json.loads(done.stdout)
    except subprocess.TimeoutExpired:
        subprocess.run(["docker", "rm", "--force", name], capture_output=True)
        results = None
    except ValueError:  # the code stopped the whole container
        results = None
    if not isinstance(results, list) or len(results) != len(jobs):
        return [("", "The sandbox stopped before finishing.")] * len(jobs)
    return [(out, err) for out, err in results]
