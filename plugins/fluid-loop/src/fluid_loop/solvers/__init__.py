"""CFD solvers.

Each module provides run(cad, variables, config, project_dir, run_dir) and
returns a dictionary that matches schemas/cfd-result.json.
"""

from importlib import import_module


def run(cad, variables, config, project_dir, run_dir):
    # validation.py has already limited solver to known module names.
    module = import_module(f"{__name__}.{config['solver']}")
    return module.run(cad, variables, config, project_dir, run_dir)


def is_ready(solver):
    return import_module(f"{__name__}.{solver}").READY
