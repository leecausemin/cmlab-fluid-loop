"""Tools behind the fluid-loop Codex plugin."""


class NotReadyError(RuntimeError):
    """A required part of the workflow has not been set up yet."""
