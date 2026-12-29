"""MCP server: the only way the agents run designs.

Tools return quickly. A simulation runs in the background, and the agent checks
on it with get_status.
"""

import time

from mcp import types
from mcp.server.fastmcp import Context, FastMCP
from mcp.shared.message import ServerMessageMetadata

from . import agents, ask, geometry, jobs, recommend, records, solvers, validation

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
    if not solvers.is_ready(config["solver"]):
        missing.append(f"solvers/{config['solver']}.py is not implemented yet.")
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
async def register_agents(ctx: Context, korean: bool = False) -> dict:
    """Register the plugin's five agents for this user, after asking the user.

    Set korean if the user writes Korean. New agents work only in a new conversation.
    """
    target = agents.folder()
    changes = agents.pending(target)
    if not changes:
        return {"status": "already registered", "folder": str(target)}
    if korean:
        title, question = "Fluid Loop 설정", "agent 5개를 등록할까요?"
        yes, no = "등록하기", "나중에 하기"
        note = f"이 폴더에 파일을 넣어요: {target}"
        kept = "직접 고친 파일은 .bak으로 남겨 둬요."
    else:
        title, question = "Fluid Loop setup", "Register the five agents?"
        yes, no = "Register", "Not now"
        note = f"This adds files to {target}"
        kept = "Files you changed are kept as .bak copies."
    if "different" in changes.values():
        note += f"\n{kept}"
    asked = [{"question": question, "options": [yes, no], "help": note}]
    reply = await _ask(ctx, title, asked, no)
    if not reply["answers"] or reply["answers"][0]["answer"] != yes:
        return {"status": "not registered", "reason": "The user did not agree."}
    agents.register(target)
    return {
        "status": "registered",
        "folder": str(target),
        "changes": changes,
        "next": "The user must start a new conversation. This one cannot use the agents.",
    }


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
