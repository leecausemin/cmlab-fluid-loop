"""CFD solvers.

Each module provides run(cad, variables, config, project_dir, run_dir) and
returns a dictionary that matches schemas/cfd-result.json.
"""

from importlib import import_module


def run(cad, variables, config, project_dir, run_dir):
    # validation.py has already limited solver to known module names.
    module = import_module(f"{__name__}.{config['solver']}")
    return module.run(cad, variables, config, project_dir, run_dir)


def problems(config):
    """List what stops the solver from running."""
    module = import_module(f"{__name__}.{config['solver']}")
    if not module.READY:
        return [f"solvers/{config['solver']}.py is not implemented yet."]
    check = getattr(module, "problems", None)
    return check(config) if check else []
