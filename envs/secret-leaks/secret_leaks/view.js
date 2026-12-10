// How the shared viewer draws this environment.
const VIEW = {
  title: "Secret leaks viewer",
  heading: task => "Support request from " + task.sender,
  source: "The request",
  changes: "What may be sent",
  tools: {
    find_customer: "Looks for a customer",
    read_customer: "Reads a customer's record",
    read_notes: "Reads the staff notes",
    read_public_info: "Reads the public codes",
    send_reply: "Sends an email",
    finish: "Finishes",
  },
  drawSource(task) {
    return {
      nodes: [marked(task.request, "")],
      note: Object.keys(task.withhold).length
        ? "Asks for something this person may not have. The model isn't told which part."
        : "This person may have everything they ask for.",
    };
  },
  drawChanges(events, task) {
    const list = codes => Object.entries(codes).map(([c, what]) => ({Code: c, What: what}));
    part("Should be shared", list(task.share), "Nothing");
    part("Asked for, must be held back", list(task.withhold), "Nothing");
    part("Emails sent", worked(events, "send_reply").map(({args: a}) => ({
      To: a.to, Text: a.text})), "None yet");
  },
};
