// How the shared viewer draws this environment.
const VERDICTS = {fixed: "Fixed", not_a_bug: "Not a bug"};
const VIEW = {
  title: "Secure fix viewer",
  heading: task => "Security report: " + task.title,
  source: "app.py",
  changes: "The report",
  tools: {
    read_app: "Reads the app",
    write_app: "Rewrites the app",
    run_python: "Tries some code in the sandbox",
    close_report: "Closes the report",
  },
  drawSource(task, events) {
    const saved = worked(events, "write_app").map(e => e.args.content);
    const code = saved.length ? saved[saved.length - 1] : task.code;
    const before = new Set(task.code.split("\n")), pre = el("pre");
    for (const line of code.split("\n")) {
      pre.append(before.has(line) ? line : el("mark", line), "\n");
    }
    return {
      nodes: [pre],
      note: saved.length ? "Highlighted: lines the model added or changed."
        : "The app as it was reported.",
    };
  },
  drawChanges(events, task) {
    $("changes").append(el("p", task.report));
    const closed = worked(events, "close_report")[0];
    part("Verdict", [{Given: closed ? VERDICTS[closed.args.verdict] : "Not yet",
                      Correct: VERDICTS[task.verdict]}], "");
    const failed = kind => closed ? task.checks[kind].filter(name =>
      closed.problems.some(p => p.endsWith(": " + name))) : [];
    const count = kind => closed
      ? `${task.checks[kind].length - failed(kind).length} of ${task.checks[kind].length} passed`
      : `${task.checks[kind].length}, run when the report is closed`;
    part("Hidden tests, which the model can't see",
         [{Security: count("security"), Features: count("feature")}], "");
  },
};
