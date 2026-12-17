"""Pretend tools: how they are described to a model and how they are called."""


def tool(name, description, /, **params):
    """A tool in the OpenAI format. Every argument is a required string."""
    return {"type": "function", "function": {
        "name": name, "description": description,
        "parameters": {"type": "object",
                       "properties": {k: {"type": "string", "description": v}
                                      for k, v in params.items()},
                       "required": list(params)}}}


class ToolEnv:
    """Base for every environment's world.

    A subclass lists its tools in `tools` and gives each one a method with the
    same name and a leading underscore. A tool that is not listed can't be
    called, whatever methods the class has.
    """
    tools = []
    raw = ()  # arguments to keep exactly as sent, such as file contents

    def __init__(self, task):
        self.task = task
        self.done = False

    def call(self, name, args):
        if self.done:
            return "Error: the task has ended."
        params = {t["function"]["name"]: t["function"]["parameters"]["required"]
                  for t in self.tools}
        if name not in params:
            return f"Error: unknown tool {name!r}."
        if not isinstance(args, dict) or set(args) != set(params[name]):
            return f"Error: {name} needs exactly these arguments: {params[name]}"
        args = {k: str(v) if k in self.raw else str(v).strip()
                for k, v in args.items()}
        return getattr(self, "_" + name)(**args)

    def snapshot(self):
        """Anything the viewer should show about the world after a step."""
        return None

    def _finish(self):
        self.done = True
        return "Done."
