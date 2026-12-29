---
name: setup
description: Install or check the fluid-loop plugin, its agent roles and the Ansys installation. Use on first use or when tools or agent roles are missing. To describe or change a device, use the project skill.
---

# Set up fluid-loop

1. Check that `uv --version` works. If it does not, ask the user to install uv.
2. Register all five agent roles: `idea.toml` (Idea agent, suggests shapes at the start), `cad.toml` (Agent 1, builds the shape), `cfd-setup.toml` (Agent 2, prepares the CFD), `executor.toml` (Agent 3, runs designs) and `analyst.toml` (Agent 4, interprets experiments):
   - Source: `agent-roles/` in this plugin (two folders above this skill's folder).
   - Destination: `.codex/agents/` in the user's workspace.
   - If a destination file exists and differs, show the difference and ask before replacing it.
   - Each file names a model and reasoning effort: the strongest for ideas and CAD design, a strong one for CFD setup and experiment analysis, a small one for sending numbers to the CAD and simulation tools. If this account does not offer a named model, tell the user and suggest an available one for that role. Change it only in the copy in `.codex/agents/`.
   - Tell the user to start a new Codex session if a role does not appear.
3. Find the project folder, normally `projects/<name>/`. It should contain `config.yaml` and `KNOWHOW.md`.
4. If the project does not exist or its `config.yaml` is empty, use the project skill, which writes the files from a plain-language description.
5. Call `check_project` with the absolute project path and report every problem.
6. If the solver is `fluent`, also confirm:
   - Fluent and a valid license are available on this computer.
   - The baseline case in `fluent-template/` has been reviewed by the CFD owner.
   - `solvers/fluent.py` has been implemented for that baseline.

7. Say whether an Inventor tool is connected. If it is not, CAD is limited to CadQuery drafts. To use Autodesk's Inventor MCP server, check:
   - Inventor 2027.2 or later is installed on this computer, running and signed in.
   - `C:\Program Files\Autodesk\Inventor 2027\Bin\AutodeskAssistant\InvMcpStdio.exe` exists. If Inventor is somewhere else, tell the user which path to use.
   - To enable it, the user runs this in PowerShell on that computer, then restarts Codex:
     `codex.cmd mcp add autodesk-inventor -- "C:\Program Files\Autodesk\Inventor 2027\Bin\AutodeskAssistant\InvMcpStdio.exe" /Inventor`
   - Confirm with `codex.cmd mcp list` that `autodesk-inventor` is enabled.
   - Then ask it for the active document's information, without changing anything.
8. To use AutoCAD through the community `dwg-mcp` server, check:
   - AutoCAD 2022 to 2027 is installed on this computer.
   - The user has agreed to install a third-party tool. They download it only from https://github.com/bimwright/dwg-mcp/releases, compare the file with its `.sha256`, and run the installer themselves.
   - To enable it, the user runs this in PowerShell on that computer, then restarts Codex:
     `codex.cmd mcp add dwg-mcp -- "$env:LOCALAPPDATA\Bimwright\dwg-mcp\server\current\dwg-mcp.exe" --disable-send-code`
   - Then ask it for the open drawing's information, without changing anything.

The Inventor, AutoCAD, Ansys Fluent and Ansys Mechanical MCP servers are disabled by default. Enable one only when its program is installed on this computer and the user asks for it.

Finish with a short list: ready, missing, and who needs to supply it.

Do not search the web, search for installed programs or start a project during setup. An empty `config.yaml` is normal for a new project: name the project skill as the next step, and do not invent an example goal.
