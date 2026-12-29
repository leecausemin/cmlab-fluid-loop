"""Install the Fluid Loop plugin and register its agents: `fluid-loop setup`.

Codex plugins cannot register agents, and Codex does not let an AI session write
to its settings folder. A person runs this command instead, once per computer.
"""

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

SOURCE = "leecausemin/cmlab-fluid-loop"
MARKETPLACE = "cm-lab"
PLUGIN = f"fluid-loop@{MARKETPLACE}"
ROLES = Path(__file__).parent / "agent-roles"


def main():
    parser = argparse.ArgumentParser(prog="fluid-loop", description="Set up Fluid Loop for Codex.")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("setup", help="install or update the plugin and its agents")
    parser.parse_args()
    try:
        install_plugin()
        register_agents(codex_home() / "agents")
    except (OSError, RuntimeError) as error:
        sys.exit(f"Setup stopped: {error}")
    print("\nDone. Restart Codex, open your work folder and type: $fluid-loop:project")


def install_plugin():
    codex = shutil.which("codex.cmd") or shutil.which("codex")
    if not codex:
        raise RuntimeError(
            "the codex command was not found. Install it from "
            "https://developers.openai.com/codex and run this again."
        )
    print("Installing the plugin...")
    run(codex, "marketplace", "add", SOURCE)
    run(codex, "marketplace", "upgrade", MARKETPLACE)
    run(codex, "add", PLUGIN)
    print(f"  installed {PLUGIN}")


def run(codex, *args):
    done = subprocess.run(
        [codex, "plugin", *args], capture_output=True, encoding="utf-8", errors="replace"
    )
    if done.returncode:
        raise RuntimeError(f"`codex plugin {' '.join(args)}` failed.\n{done.stderr.strip()}")


def register_agents(folder):
    """Copy the agent files. A file the user changed is kept as a .bak copy."""
    print(f"Registering the agents in {folder}")
    folder.mkdir(parents=True, exist_ok=True)
    for role in sorted(ROLES.glob("*.toml")):
        # Other plugins share this folder, so the names carry a prefix.
        target = folder / f"fluid-loop-{role.name}"
        new = role.read_bytes()
        note = "added"
        if target.exists():
            if target.read_bytes() == new:
                print(f"  {role.stem}: already up to date")
                continue
            backup = target.with_name(target.name + ".bak")
            shutil.copy2(target, backup)
            note = f"updated, old file kept as {backup.name}"
        target.write_bytes(new)
        print(f"  {role.stem}: {note}")


def codex_home():
    return Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")


if __name__ == "__main__":
    main()
