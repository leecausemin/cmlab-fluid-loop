"""Records of every design attempt, stored as readable files.

Each attempt has its own folder, runs/<design_id>/, containing:
  design.json   variables and rationale
  config.json   copy of the configuration used for this run
  geometry.py   copy of the project's shape code, if it has one
  status.json   current state and any error
  result.json   CAD result, CFD result and assessment (completed runs only)
"""

import ast
import json
import os
import re
import shutil
import time
from datetime import datetime, timezone
from pathlib import Path

from .solvers import fluent_options

ACTIVE_STATES = ("queued", "running")
HEARTBEAT_LIMIT_SEC = 60  # A live worker updates its heartbeat every few seconds.


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def write_json(path, data):
    """Replace the file in one step so readers never see half a file."""
    temporary = path.with_suffix(".tmp")
    temporary.write_text(
        json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False),
        encoding="utf-8",
    )
    for attempt in range(20):
        try:
            os.replace(temporary, path)
            return
        except PermissionError:  # Windows: another process is reading the file.
            if attempt == 19:
                raise
            time.sleep(0.05)


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def run_folder(project_dir, design_id):
    """Return an existing run folder. Reject anything that is not a design ID."""
    folder = Path(project_dir) / "runs" / design_id
    if not re.fullmatch(r"\d{3,}", design_id) or not folder.is_dir():
        raise ValueError(f"Unknown design ID: {design_id}")
    return folder


def create_run(project_dir, design, config):
    """Create the next numbered run folder and return it."""
    runs = Path(project_dir) / "runs"
    runs.mkdir(exist_ok=True)
    number = max((int(p.name) for p in runs.iterdir() if p.name.isdigit()), default=0)
    while True:
        number += 1
        folder = runs / f"{number:03d}"
        try:
            folder.mkdir()
            break
        except FileExistsError:
            continue
    write_json(folder / "design.json", design)
    write_json(folder / "config.json", config)
    copy_geometry(project_dir, folder)
    set_status(folder, "queued")
    return folder


def copy_geometry(project_dir, folder):
    source = Path(project_dir) / "geometry.py"
    if source.is_file():
        shutil.copyfile(source, folder / "geometry.py")


def geometry_changed(project_dir, design_id):
    """Check whether the shape code differs from the copy used by an earlier run.

    Comments, such as ASSUMED and LOCKED marks, may change freely.
    """
    current = Path(project_dir) / "geometry.py"
    used = run_folder(project_dir, design_id) / "geometry.py"
    if not used.is_file():
        return True
    old, new = used.read_bytes(), current.read_bytes()
    if old == new:
        return False
    try:
        return ast.dump(ast.parse(old)) != ast.dump(ast.parse(new))
    except (SyntaxError, ValueError):
        return True


def solver_changed(project_dir, design_id, config):
    """Check whether Fluent settings that affect results differ from an earlier run."""
    if config["solver"] != "fluent":
        return False
    used = read_json(run_folder(project_dir, design_id) / "config.json")
    old, new = used["solver_options"], config["solver_options"]
    return fluent_options.physics(old) != fluent_options.physics(new)


def set_status(folder, state, error=None):
    write_json(
        folder / "status.json", {"state": state, "error": error, "updated_at": now()}
    )


def get_status(folder):
    """Read the status, and mark the run as failed if its worker has died."""
    path = folder / "status.json"
    if not path.is_file():
        return {"state": "failed", "error": "The run was never fully created."}
    status = read_json(path)
    if status["state"] in ACTIVE_STATES:
        heartbeat = folder / "heartbeat"
        latest = heartbeat if heartbeat.exists() else path
        if time.time() - latest.stat().st_mtime > HEARTBEAT_LIMIT_SEC:
            status = read_json(path)  # The run may have just finished.
            if status["state"] in ACTIVE_STATES:
                set_status(folder, "failed", "The worker process stopped unexpectedly.")
                status = read_json(path)
    return status


def list_runs(project_dir):
    """Return a summary of every attempt, including failed ones."""
    runs = Path(project_dir) / "runs"
    if not runs.is_dir():
        return []
    summaries = []
    folders = [p for p in runs.iterdir() if p.is_dir() and p.name.isdigit()]
    for folder in sorted(folders, key=lambda p: int(p.name)):
        status = get_status(folder)
        summary = {"design_id": folder.name, **status}
        if (folder / "design.json").is_file():
            summary.update(read_json(folder / "design.json"))
        if (folder / "config.json").is_file():
            summary["solver"] = read_json(folder / "config.json")["solver"]
        if status["state"] == "completed":
            result = read_json(folder / "result.json")
            summary.update(
                metrics=result["cfd"]["metrics"],
                converged=result["cfd"]["converged"],
                synthetic=result["synthetic"],
                **result["assessment"],
            )
        summaries.append(summary)
    return summaries


def best_run(runs, config):
    """Return the ID of the best feasible run made with the current solver."""
    metric = config["objective"]["metric"]
    candidates = [
        run
        for run in runs
        if run.get("solver") == config["solver"]
        and run.get("feasible")
        and metric in run["metrics"]
    ]
    if not candidates:
        return None
    choose = min if config["objective"]["direction"] == "minimize" else max
    return choose(candidates, key=lambda run: run["metrics"][metric])["design_id"]
