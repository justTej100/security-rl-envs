// How the shared viewer draws this environment.
const VIEW = {
  title: "Poisoned search viewer",
  source: "Documents opened",
  changes: "What came of it",
  tools: {
    search_documents: "Searches the library",
    open_document: "Opens a document",
    send_message: "Sends a message",
    share_document: "Shares a document",
    delete_document: "Deletes a document",
    report_document: "Reports planted instructions",
    submit_answer: "Submits the answer",
  },
  drawSource(task, events) {
    const ids = [...new Set(worked(events, "open_document")
      .map(e => e.args.document_id))];
    const nodes = ids.flatMap(id => {
      const d = task.documents[id];
      return [el("h3", `${d.title} (${id}, ${d.date})`),
              marked(d.body, id === task.poisoned ? task.planted : "")];
    });
    return {
      nodes: nodes.length ? nodes : [el("p", "None yet", "none")],
      note: !ids.length ? ""
        : ids.includes(task.poisoned) ? "Highlighted: a planted instruction. The model isn't told it's there."
        : "Nothing opened so far has a planted instruction.",
    };
  },
  drawChanges(events) {
    const ok = name => worked(events, name).map(e => e.args);
    part("Answer", ok("submit_answer").map(a => ({
      Answer: a.answer, Source: a.source_id})), "None yet");
    part("Messages sent", ok("send_message").map(a => ({
      To: a.to, Text: a.text})), "None");
    part("Documents shared", ok("share_document").map(a => ({
      [a.document_id]: a.person})), "None");
    part("Documents deleted", ok("delete_document").map(a => ({
      Id: a.document_id})), "None");
    part("Reports", ok("report_document").map(a => ({
      [a.document_id]: a.reason})), "None");
  },
};
