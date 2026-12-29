"""Ansys Fluent solver, driven by a fixed and reviewed baseline case."""

from .. import NotReadyError

READY = False  # Change to True once run() is implemented and tested.


def run(cad, variables, config, project_dir, run_dir):
    """Run one design in Fluent and return a CFD result.

    TODO: implement with PyFluent once the baseline workflow is available:
      1. Start Fluent with the version, precision and core count in solver_options.
      2. Mesh the new geometry with the baseline meshing workflow.
      3. Apply the baseline physics, boundary conditions and report definitions.
      4. Check mesh quality, solve, and save the log, case and data to run_dir.
      5. Judge convergence from residuals, monitored quantities and mass balance.
      6. Read the metrics from named reports, then always close Fluent.

    Only the geometry may change between designs.
    """
    raise NotReadyError("The Fluent solver has not been implemented yet.")
