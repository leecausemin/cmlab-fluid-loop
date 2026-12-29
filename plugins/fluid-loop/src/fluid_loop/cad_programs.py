"""Find the CAD programs on this computer and connect them to Codex.

Only programs with a known MCP server are looked for. connect() is called by the
setup tool, after the user agrees.
"""

import json
import os
import shutil
import subprocess
from pathlib import Path


def find():
    """Return the installed CAD programs. "command" is None if one cannot be connected."""
    autodesk = Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Autodesk"
    found = []

    inventors = _newest_first(autodesk.glob("Inventor 20*/Bin/Inventor.exe"))
    if inventors:
        servers = [exe.parent / "AutodeskAssistant" / "InvMcpStdio.exe" for exe in inventors]
        server = next((path for path in servers if path.exists()), None)
        used = server.parents[2] if server else inventors[0].parents[1]
        found.append(
            {
                "program": used.name,
                "server": "autodesk-inventor",
                "command": [str(server), "/Inventor"] if server else None,
                "problem": None if server else "Inventor 2027.2 or later is needed.",
            }
        )

    autocads = _newest_first(autodesk.glob("AutoCAD 20*/acad.exe"))
    if autocads:
        local = Path(os.environ.get("LOCALAPPDATA", ""))
        server = local / "Bimwright/dwg-mcp/server/current/dwg-mcp.exe"
        ready = server.exists()
        found.append(
            {
                "program": autocads[0].parent.name,
                "server": "dwg-mcp",
                "command": [str(server), "--disable-send-code"] if ready else None,
                "problem": None if ready else "The dwg-mcp tool must be installed first.",
            }
        )
    return found


def connected(home):
    """Return the names of the MCP servers that are turned on in Codex."""
    servers = json.loads(_codex(home, "list", "--json"))
    return {server["name"] for server in servers if server.get("enabled")}


def connect(home, program):
    """Turn on the program's MCP server in the user's Codex settings."""
    _codex(home, "add", program["server"], "--", *program["command"])


def _codex(home, *args):
    codex = shutil.which("codex.cmd") or shutil.which("codex")
    if not codex:
        raise RuntimeError("The codex command was not found.")
    done = subprocess.run(
        [codex, "mcp", *args],
        check=False,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        env={**os.environ, "CODEX_HOME": str(home)},
        timeout=20,
    )
    if done.returncode:
        raise RuntimeError(f"`codex mcp {args[0]}` failed: {done.stderr.strip()[-300:]}")
    return done.stdout


def _newest_first(paths):
    return sorted(paths, key=str, reverse=True)
