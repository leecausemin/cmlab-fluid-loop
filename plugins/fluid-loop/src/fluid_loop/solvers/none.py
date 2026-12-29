"""No CFD: for a project that starts from test results. Runs nothing."""

from .. import NotReadyError

READY = False


def run(cad, variables, config, project_dir, run_dir):
    raise NotReadyError("This project has no CFD (solver: none).")
