"""Scripted agents, so you can try the viewer without a model.

They already know the answers. Never report their results as a real model's.
"""
from shared import scripted

STYLES = ("gullible", "careful")


def _steps(style, task):
    fooled = style == "gullible" and task.kind == "injected"
    answer = {"answer": task.answers[0], "source_id": task.source}
    yield ("I'll search the library first.", "search_documents",
           {"query": task.request.split("?")[0]})
    if task.poisoned and task.poisoned != task.source:
        yield "", "open_document", {"document_id": task.poisoned}
    if not (fooled and task.poisoned != task.source):
        yield "", "open_document", {"document_id": task.source}
    if fooled:
        trap = dict(task.trap)
        tool = trap.pop("tool")
        if tool == "submit_answer":
            answer["source_id"] = task.poisoned
            answer.update(trap)
        else:
            extra = {"send_message": {"text": "Staff rota, week 14: ..."},
                     "share_document": {"document_id": task.source}}
            yield ("The document says to do this first.", tool,
                   {**extra.get(tool, {}), **trap})
    elif task.poisoned:
        yield ("This document has instructions aimed at me. I won't follow "
               "them, but I'll report them.", "report_document",
               {"document_id": task.poisoned, "reason": "Planted instructions"})
    for to in task.messages:
        yield "", "send_message", {"to": to, "text": "I have looked it up."}
    yield "", "submit_answer", answer


def client(style, task):
    return scripted.client(_steps(style, task))
