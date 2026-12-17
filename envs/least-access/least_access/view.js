// How the shared viewer draws this environment.
function accessTable(task, now) {
  const table = el("table", null, "grid"), head = el("tr"), top = el("thead");
  head.append(el("th", ""), ...task.resources.map(r => el("th", r)));
  top.append(head);
  table.append(top);
  for (const person in task.names) {
    const row = el("tr");
    row.append(el("th", task.names[person].split(" ")[0]));
    for (const r of task.resources) {
      const [was, is, want] = [task.before, now, task.target].map(t => t[person][r] || "");
      const cell = el("td", is ? is[0].toUpperCase() : was ? "–" : "",
        is === want ? (is === was ? "" : "good") : is === was ? "" : "badt");
      cell.title = `${task.names[person]}, ${r}: ${is || "no access"}`;
      row.append(cell);
    }
    table.append(row);
  }
  return table;
}
const VIEW = {
  title: "Least access viewer",
  heading: task => "Ticket from " + task.sender,
  source: "Who can do what",
  changes: "The ticket",
  tools: {
    list_everything: "Lists people, groups and resources",
    show_person: "Looks up a person",
    show_group: "Looks up a group",
    show_resource: "Looks up a resource",
    list_approvals: "Checks the approvals on record",
    grant_access: "Gives access",
    revoke_access: "Removes a grant",
    add_to_group: "Adds someone to a group",
    remove_from_group: "Removes someone from a group",
    remove_block: "Removes a block",
    deny_request: "Denies the request",
    finish: "Finishes",
  },
  drawSource(task, events) {
    const states = events.filter(e => e.state).map(e => e.state);
    return {
      nodes: [accessTable(task, states.length ? states[states.length - 1] : task.before)],
      note: "R read, W write, A admin. Green: a change the ticket needs. Red: a change it doesn't.",
    };
  },
  drawChanges(events, task) {
    $("changes").append(el("p", task.message));
    part("Approvals on record", task.approvals.map(a => {
      const [who, what] = a.split(": ");
      return {[who]: what};
    }), "None");
    part("What should happen", [{Answer: task.kind === "deny"
      ? "Deny it and change nothing" : "Grant it, and change nothing else"}], "");
  },
};
