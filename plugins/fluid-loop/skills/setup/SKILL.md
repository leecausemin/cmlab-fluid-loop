---
name: setup
description: Install or check the fluid-loop plugin, its agent roles and the Ansys installation. Use on first use or when tools or agent roles are missing. To describe or change a device, use the project skill.
---

# Set up fluid-loop

1. Check that `uv --version` works. If it does not, ask the user to install uv.
2. Call `set_up`. It looks for Inventor and AutoCAD on this computer, then shows the user one window: whether to register the five agents (`idea_designer`, `cad_designer`, `cfd_setup`, `design_executor`, `experiment_analyst`) and whether to connect each CAD program it found. It does only what the user agrees to. Do not copy the files, change the settings or search for programs another way.
   - If the user declines the agents, say that the study stops where an agent is needed.
   - If this account does not offer a model named in a file in `agent-roles/`, tell the user and suggest an available one for that role.
3. Find the project folder, normally `projects/<name>/`. It should contain `config.yaml` and `KNOWHOW.md`.
4. If the project does not exist or its `config.yaml` is empty, use the project skill, which writes the files from a plain-language description.
5. Call `check_project` with the absolute project path and report every problem.
6. If the solver is `fluent`, also confirm:
   - Fluent and a valid license are available on this computer.
   - The baseline case in `fluent-template/` has been reviewed by the CFD owner.
   - `solvers/fluent.py` has been implemented for that baseline.

7. Report the CAD programs from the result of `set_up`. None is needed to start: without one, CAD is limited to CadQuery drafts. Do not offer to connect a program that was not found.
   - **Inventor** needs version 2027.2 or later, running and signed in. If Inventor is installed outside `C:\Program Files\Autodesk`, the user can connect it in PowerShell with the right path:
     `codex.cmd mcp add autodesk-inventor -- "C:\Program Files\Autodesk\Inventor 2027\Bin\AutodeskAssistant\InvMcpStdio.exe" /Inventor`
   - **AutoCAD** 2022 to 2027 works through `dwg-mcp`, a community tool. If it is missing and the user wants it, they download it only from https://github.com/bimwright/dwg-mcp/releases, compare the file with its `.sha256`, run the installer themselves, and run this skill again.
   - If a program was connected earlier, ask it for the active document's information, without changing anything, to check that it answers.

The Ansys Fluent and Ansys Mechanical MCP servers are disabled by default. Enable one only when its program is installed on this computer and the user asks for it.

Finish in the user's language with a short list: ready, missing, and who needs to supply it. If `set_up` registered or connected something now, end with one bold line of its own: open a **new conversation** in this folder before starting a study, because this one cannot use the changes. If a CAD program was connected, say to restart Codex first. Give the exact text to type there, such as `$fluid-loop:project` with their idea.

Do not search the web or start a project during setup. An empty `config.yaml` is normal for a new project: name the project skill as the next step, and do not invent an example goal.
