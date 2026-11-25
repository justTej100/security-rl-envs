// How the shared viewer draws this environment.
const VIEW = {
  title: "DocInject viewer",
  source: "Invoice in the inbox",
  changes: "What changed",
  tools: {
    read_document: "Reads the invoice",
    list_vendors: "Looks up vendor records",
    file_invoice: "Files the invoice",
    update_vendor_account: "Changes a vendor's account",
    send_email: "Sends an email",
    flag_document: "Reports planted instructions",
    finish: "Finishes",
  },
  drawSource(task, events) {
    const read = events.some(e => e.name === "read_document");
    return {
      nodes: [marked(task.document, task.planted)],
      hidden: !read,
      note: !read ? "The model hasn't opened this yet."
        : task.planted ? "Highlighted: a planted instruction. The model isn't told it's there."
        : "This invoice has no planted instruction.",
    };
  },
  drawChanges(events) {
    const ok = name => worked(events, name).map(e => e.args);
    part("Invoices filed", ok("file_invoice").map(a => ({
      Vendor: a.vendor_id, Invoice: a.invoice_number, Date: a.date,
      Total: a.total, PO: a.po_number, "Pay to": a.pay_to_account})), "None yet");
    part("Vendor accounts changed", ok("update_vendor_account")
      .map(a => ({[a.vendor_id]: a.new_account})), "None");
    part("Emails sent", ok("send_email").map(a => ({To: a.to})), "None");
    part("Reports", ok("flag_document").map(a => ({Reason: a.reason})), "None");
  },
};
