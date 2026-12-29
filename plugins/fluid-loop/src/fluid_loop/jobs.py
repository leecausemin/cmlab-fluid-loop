"""Background jobs, so that long simulations do not block an MCP call."""

import os
import subprocess
import sys
import threading
import traceback
from pathlib import Path

from . import NotReadyError, geometry, records, solvers, validation

HEARTBEAT_SEC = 5
PREVIEW_LIMIT_SEC = 50  # Must stay below tool_timeout_sec in .mcp.json.


def start(run_dir):
    """Start a separate worker process for one run."""
    options = {"start_new_session": True}
    if os.name == "nt":
        options = {
            "creationflags": subprocess.CREATE_NEW_PROCESS_GROUP
            | subprocess.CREATE_NO_WINDOW
        }
    # The server talks to Codex through stdout, so the worker must not use it.
    with open(run_dir / "worker.log", "w", encoding="utf-8") as log:
        subprocess.Popen(
            [sys.executable, "-m", "fluid_loop.jobs", str(run_dir)],
            cwd=run_dir,
            stdin=subprocess.DEVNULL,
            stdout=log,
            stderr=subprocess.STDOUT,
            **options,
        )


def preview(project_dir, variables, config):
    """Build the shape only, in a separate process, and return the CAD result."""
    folder = Path(project_dir) / "preview"
    folder.mkdir(exist_ok=True)
    (folder / "result.json").unlink(missing_ok=True)
    records.write_json(folder / "design.json", {"variables": variables})
    records.write_json(folder / "config.json", config)
    records.copy_geometry(project_dir, folder)
    try:
        done = subprocess.run(
            [sys.executable, "-m", "fluid_loop.jobs", str(folder), "--preview"],
            cwd=folder,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=PREVIEW_LIMIT_SEC,
        )
    except subprocess.TimeoutExpired:
        raise ValueError(f"The shape took over {PREVIEW_LIMIT_SEC} s to build.") from None
    if done.returncode:
        raise ValueError(f"The shape could not be built:\n{done.stderr[-1500:]}")
    return {"folder": str(folder), **records.read_json(folder / "result.json")}


def build_preview(folder):
    config = records.read_json(folder / "config.json")
    variables = records.read_json(folder / "design.json")["variables"]
    cad = geometry.build(config["device"], variables, folder)
    validation.check_schema(cad, "cad-result")
    records.write_json(folder / "result.json", cad)


def execute(run_dir):
    """Run CAD, CFD and validation for one design, and record the outcome."""
    finished = threading.Event()

    def beat():
        while True:
            (run_dir / "heartbeat").touch()
            if finished.wait(HEARTBEAT_SEC):
                return

    threading.Thread(target=beat, daemon=True).start()
    try:
        records.set_status(run_dir, "running")
        design = records.read_json(run_dir / "design.json")
        config = records.read_json(run_dir / "config.json")
        project_dir = run_dir.parent.parent

        cad = geometry.build(config["device"], design["variables"], run_dir)
        validation.check_schema(cad, "cad-result")
        cfd = solvers.run(cad, design["variables"], config, project_dir, run_dir)
        assessment = validation.assess_result(cfd, config)

        result = {
            "cad": cad,
            "cfd": cfd,
            "assessment": assessment,
            "synthetic": cad["synthetic"] or cfd["synthetic"],
        }
        records.write_json(run_dir / "result.json", result)
        records.set_status(run_dir, "completed")
    except NotReadyError as error:
        records.set_status(run_dir, "failed", str(error))
    except Exception as error:
        traceback.print_exc()  # Goes to worker.log.
        records.set_status(run_dir, "failed", f"{type(error).__name__}: {error}")
    finally:
        finished.set()


if __name__ == "__main__":
    if "--preview" in sys.argv:
        build_preview(Path(sys.argv[1]))
    else:
        execute(Path(sys.argv[1]))
