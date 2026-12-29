"""MCP server: the only way the agents run designs.

Tools return quickly. A simulation runs in the background, and the agent checks
on it with get_status.
"""

import asyncio
import subprocess
import time

from mcp import types
from mcp.server.fastmcp import Context, FastMCP
from mcp.shared.message import ServerMessageMetadata

from . import (
    agents,
    ask,
    cad_programs,
    geometry,
    jobs,
    recommend,
    recommend_tests,
    records,
    solvers,
    validation,
)

mcp = FastMCP("fluid-loop")

MAX_WAIT_SEC = 50  # Must stay below tool_timeout_sec in .mcp.json.


def _used(runs, config):
    """Return the runs that count towards the current solver's budget."""
    return [run for run in runs if run.get("solver") == config["solver"]]


def _missing(config, project_dir):
    """List the parts of the workflow that are not implemented yet."""
    missing = []
    if not geometry.is_ready(config["device"], project_dir):
        missing.append("The project has no geometry.py yet.")
    if config["solver"] == "none":
        missing.append("This project has no CFD (solver: none). It uses test results only.")
    else:
        missing += solvers.problems(config)
    return missing


@mcp.tool()
def check_project(project_dir: str) -> dict:
    """Check whether a project is ready to run. project_dir must be an absolute path."""
    try:
        config = validation.load_config(project_dir)
    except ValueError as error:
        return {"ready": False, "problems": [str(error)]}
    used = len(_used(records.list_runs(project_dir), config))
    problems = _missing(config, project_dir)
    return {
        "ready": not problems,
        "problems": problems,
        "config": config,
        "synthetic": config["solver"] == "mock",
        "assumptions": validation.list_assumptions(project_dir),
        "designs_left": max(0, config["max_designs"] - used),
    }


@mcp.tool()
def preview_geometry(project_dir: str, variables: dict[str, float]) -> dict:
    """Build only the shape, without CFD and without using the design budget.

    Writes model.step and preview.svg to the project's preview folder.
    """
    config = validation.load_config(project_dir)
    validation.check_design({"variables": variables, "rationale": "preview"}, config)
    if not geometry.is_ready(config["device"], project_dir):
        raise ValueError("The project has no geometry.py yet.")
    return jobs.preview(project_dir, variables, config)


@mcp.tool()
def submit_design(project_dir: str, variables: dict[str, float], rationale: str) -> dict:
    """Validate one design and start it in the background. Returns its design ID."""
    config = validation.load_config(project_dir)
    design = {"variables": variables, "rationale": rationale}
    validation.check_design(design, config)
    if missing := _missing(config, project_dir):
        raise ValueError(" ".join(missing))

    runs = _used(records.list_runs(project_dir), config)
    if len(runs) >= config["max_designs"]:
        raise ValueError("The design budget (max_designs) is used up.")
    active = [run for run in runs if run["state"] in records.ACTIVE_STATES]
    if len(active) >= config["max_parallel"]:
        raise ValueError(f"Design {active[0]['design_id']} is still running.")
    for run in runs:
        if run["state"] == "failed":
            continue
        if config["device"] == "custom" and records.geometry_changed(
            project_dir, run["design_id"]
        ):
            raise ValueError(
                f"geometry.py has changed since design {run['design_id']}, so results "
                "would not be comparable. Use a new project folder for the new shape."
            )
        if run.get("converged") and records.solver_changed(
            project_dir, run["design_id"], config
        ):
            raise ValueError(
                f"The CFD settings have changed since design {run['design_id']}, so "
                "results would not be comparable. Use a new project folder and run the "
                "earlier designs again."
            )
        if run.get("variables") == variables:
            raise ValueError(f"Design {run['design_id']} already has these variables.")

    folder = records.create_run(project_dir, design, config)
    try:
        jobs.start(folder)
    except OSError as error:
        records.set_status(folder, "failed", f"Could not start the worker: {error}")
        raise
    return {"design_id": folder.name, "state": "queued", "run_folder": str(folder)}


@mcp.tool()
def get_status(project_dir: str, design_id: str, wait_sec: int = 0) -> dict:
    """Return queued, running, completed or failed, with any error message.

    With wait_sec (up to 50), wait that long for the run to finish before
    returning. This needs far fewer calls than checking repeatedly.
    """
    folder = records.run_folder(project_dir, design_id)
    deadline = time.monotonic() + min(max(wait_sec, 0), MAX_WAIT_SEC)
    status = records.get_status(folder)
    while status["state"] in records.ACTIVE_STATES and time.monotonic() < deadline:
        time.sleep(1)
        status = records.get_status(folder)
    return {"design_id": design_id, **status}


@mcp.tool()
def get_result(project_dir: str, design_id: str) -> dict:
    """Return the full result of a completed design."""
    folder = records.run_folder(project_dir, design_id)
    status = records.get_status(folder)
    if status["state"] != "completed":
        raise ValueError(f"No result: state={status['state']}, error={status['error']}")
    return {
        "design_id": design_id,
        "run_folder": str(folder),
        "design": records.read_json(folder / "design.json"),
        **records.read_json(folder / "result.json"),
    }


@mcp.tool()
def list_designs(project_dir: str) -> dict:
    """List every attempt and the best feasible design for the current solver."""
    config = validation.load_config(project_dir)
    runs = records.list_runs(project_dir)
    return {"best_design_id": records.best_run(runs, config), "designs": runs}


@mcp.tool()
def recommend_designs(
    project_dir: str, count: int = 1, measured: list[dict] | None = None
) -> dict:
    """Calculate which designs to try next. Runs nothing; the user must approve them.

    count: 1 to 5. measured: confirmed test means of the objective, in its unit, as
    [{"design_id": "002", "value": 2.9, "standard_error": 0.02}].
    """
    config = validation.load_config(project_dir)
    runs = _used(records.list_runs(project_dir), config)
    return recommend.recommend(config, runs, measured, count)


@mcp.tool()
def recommend_from_tests(project_dir: str, count: int = 1) -> dict:
    """Calculate which shapes to make and test next, from test results without CFD.

    Reads experiments/tests.csv, one row per repeat, with the columns: test, each
    variable, the objective, and any limits. count: 1 to 5. The user must approve.
    """
    config = validation.load_config(project_dir)
    return recommend_tests.recommend(
        config, recommend_tests.load(project_dir, config), count
    )


@mcp.tool(annotations=types.ToolAnnotations(readOnlyHint=True, openWorldHint=False))
async def ask_user(
    title: str,
    questions: list[dict],
    ctx: Context,
    undecided_label: str = "Not decided yet",
) -> dict:
    """Ask the user up to 12 questions in one window and return all answers together.

    questions: [{"question": "...", "options": ["171 mm (source)"], "help": "..."}].
    The window adds buttons or letters for the options and a field for an own value.
    An empty field means not decided. Write all texts in the user's language.
    """
    return await _ask(ctx, title, questions, undecided_label)


@mcp.tool(
    annotations=types.ToolAnnotations(
        readOnlyHint=False, destructiveHint=False, openWorldHint=False
    )
)
async def set_up(ctx: Context, korean: bool = False) -> dict:
    """Ask the user to register the agents and connect the CAD programs found here.

    Does only what the user agrees to. Set korean if the user writes Korean. Changes
    work only in a new conversation after Codex restarts.
    """
    target = agents.folder()
    changes = agents.pending(target)
    result = {"agents": "to do" if changes else "already registered", "cad": {}}
    waiting = {}
    try:
        found = cad_programs.find()
        on = await asyncio.to_thread(cad_programs.connected, target.parent) if found else ()
        for program in found:
            if program["server"] in on:
                result["cad"][program["program"]] = "already connected"
            elif program["command"]:
                waiting[program["program"]] = program
            else:
                result["cad"][program["program"]] = f"cannot connect: {program['problem']}"
    except (OSError, RuntimeError, ValueError, subprocess.TimeoutExpired) as error:
        result["cad_error"] = str(error)

    texts = SETUP_TEXTS["ko" if korean else "en"]
    questions = []
    if changes:
        note = texts["agents_help"].format(folder=target)
        if "different" in changes.values():
            note += f"\n{texts['kept']}"
        questions.append(_yes_no(texts["agents"], note, texts))
    for name, program in waiting.items():
        questions.append(
            _yes_no(texts["cad"].format(name=name), texts[program["server"]], texts)
        )
    if not questions:
        return result

    reply = await _ask(ctx, texts["title"], questions, texts["no"])
    agreed = [answer["answer"] == texts["yes"] for answer in reply["answers"]]
    agreed = agreed or [False] * len(questions)
    if changes:
        if agreed.pop(0):
            agents.register(target)
            result["agents"] = "registered now"
        else:
            result["agents"] = "not registered: the user did not agree"
    for (name, program), yes in zip(waiting.items(), agreed):
        result["cad"][name] = "not connected: the user did not agree"
        if yes:
            try:
                await asyncio.to_thread(cad_programs.connect, target.parent, program)
                result["cad"][name] = "connected now"
            except (OSError, RuntimeError, subprocess.TimeoutExpired) as error:
                result["cad"][name] = f"failed: {error}"
    return result


SETUP_TEXTS = {
    "en": {
        "title": "Fluid Loop setup",
        "yes": "Yes",
        "no": "Not now",
        "agents": "Register the five agents?",
        "agents_help": "This adds files to {folder}",
        "kept": "Files you changed are kept as .bak copies.",
        "cad": "Connect {name}?",
        "autodesk-inventor": "The AI can then open and change models in Inventor.",
        "dwg-mcp": "The AI can then open and change drawings in AutoCAD. "
        "This uses dwg-mcp, a community tool that is not made by Autodesk.",
    },
    "ko": {
        "title": "Fluid Loop 설정",
        "yes": "네",
        "no": "나중에 하기",
        "agents": "agent 5개를 등록할까요?",
        "agents_help": "이 폴더에 파일을 넣어요: {folder}",
        "kept": "직접 고친 파일은 .bak으로 남겨 둬요.",
        "cad": "{name}을(를) 연결할까요?",
        "autodesk-inventor": "연결하면 AI가 Inventor에서 모델을 열고 바꿀 수 있어요.",
        "dwg-mcp": "연결하면 AI가 AutoCAD에서 도면을 열고 바꿀 수 있어요. "
        "Autodesk가 아닌 다른 개발자가 만든 dwg-mcp를 사용해요.",
    },
}


def _yes_no(question, note, texts):
    return {"question": question, "options": [texts["yes"], texts["no"]], "help": note}


async def _ask(ctx, title, questions, undecided):
    """Show a question window in the way the user's app supports."""
    capabilities = ctx.session.client_params.capabilities.model_dump()
    buttons = "openai/form" in (capabilities.get("extensions") or {})

    async def elicit(message, schema, button_schema):
        meta = {"openai/elicitation": {"requestedSchema": button_schema}}
        params = types.ElicitRequestFormParams(
            message=message, requestedSchema=schema, _meta=meta if button_schema else None
        )
        return await ctx.session.send_request(
            types.ServerRequest(types.ElicitRequest(params=params)),
            types.ElicitResult,
            metadata=ServerMessageMetadata(related_request_id=ctx.request_id),
        )

    return await ask.ask(elicit, title, questions, undecided, buttons)


if __name__ == "__main__":
    mcp.run()
