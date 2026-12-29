"""Register the plugin's agents in the user's Codex folder.

A Codex plugin cannot register agents by itself. The setup skill calls
register(), which copies only the files in agent-roles/, after the user agrees.
"""

import os
import shutil
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[2]


def folder():
    """Return the folder with the user's agents, normally ~/.codex/agents."""
    if os.environ.get("CODEX_HOME"):
        return Path(os.environ["CODEX_HOME"]) / "agents"
    # An installed plugin is in <Codex folder>/plugins/cache/<source>/<name>/<version>.
    if len(PLUGIN.parents) > 4 and PLUGIN.parents[3].name == "plugins":
        return PLUGIN.parents[4] / "agents"
    return Path.home() / ".codex" / "agents"


def pending(target):
    """Return {agent file: "missing" or "different"} for files that need copying."""
    changes = {}
    for role, copy in _files(target):
        if not copy.exists():
            changes[role.stem] = "missing"
        elif copy.read_bytes() != role.read_bytes():
            changes[role.stem] = "different"
    return changes


def register(target):
    """Copy the agent files. A file that differs is kept as a .bak copy."""
    changes = pending(target)
    target.mkdir(parents=True, exist_ok=True)
    for role, copy in _files(target):
        if changes.get(role.stem) == "different":
            shutil.copy2(copy, copy.with_name(copy.name + ".bak"))
        if role.stem in changes:
            shutil.copyfile(role, copy)
    return changes


def _files(target):
    # Other plugins share this folder, so the names carry a prefix.
    roles = sorted((PLUGIN / "agent-roles").glob("*.toml"))
    return [(role, target / f"fluid-loop-{role.name}") for role in roles]
