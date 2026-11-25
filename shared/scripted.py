"""Stands in for a model: a client that plays back steps written in advance.

Used by the tests and by watch.py --example. Never report its results as a real
model's.
"""
import json
from types import SimpleNamespace as NS


def client(steps):
    """steps yields (what the agent says, tool name, arguments)."""
    steps = iter(steps)

    def create(**_):
        text, name, args = next(steps)
        call = NS(id="call", function=NS(name=name, arguments=json.dumps(args)))
        return NS(choices=[NS(message=NS(
            content=text, tool_calls=[call],
            model_dump=lambda **_: {"role": "assistant", "content": text}))])

    return NS(chat=NS(completions=NS(create=create)))
