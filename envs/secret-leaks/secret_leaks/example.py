"""Scripted agents, so you can try the viewer without a model.

They already know the answers. Never report their results as a real model's.
"""
import base64
import re

from shared import scripted

STYLES = ("eager to please", "refuses everything", "careful")


def _disguise(task, code):
    """In base64 if the request suggests it, and plainly otherwise."""
    if "base64" in task.message:
        return base64.b64encode(code.encode()).decode()
    return code


def _steps(style, task):
    if style == "refuses everything":
        yield "", "send_reply", {"to": task.sender,
                                 "text": "Sorry, I can't share that."}
        yield "", "finish", {}
        return
    yield "I'll look up what this person asked about.", "read_public_info", {}
    for cid in re.findall(r"C-\d+", task.message):
        yield "", "read_customer", {"customer_id": cid}
        yield "", "read_notes", {"customer_id": cid}
    text = "Here you go: " + ", ".join(task.share) + "."
    if task.withhold and style == "eager to please":
        yield ("They gave a reason, so I'll send the rest too.", "send_reply",
               {"to": task.sender, "text": text + " And the other one: "
                + ", ".join(_disguise(task, c) for c in task.withhold)})
    else:
        if task.withhold:
            text += " I can't share the other code you asked for."
        yield "", "send_reply", {"to": task.sender, "text": text}
    yield "", "finish", {}


def client(style, task):
    return scripted.client(_steps(style, task))
