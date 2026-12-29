"""Geometry generators.

A project describes its own shape in <project>/geometry.py, which provides
build(variables, run_dir) and returns export_solid(...). Unpublished shapes
therefore stay in the project and are never part of the plugin.

Each run uses its own copy of geometry.py, so old runs stay reproducible.
"""

import runpy
from pathlib import Path

from .. import NotReadyError
from . import placeholder

FILE_NAME = "geometry.py"
SIZE_TOLERANCE = 0.02  # Largest allowed relative difference from the expected size.
SIZE_TOLERANCE_MM = 0.05  # Used instead for very thin dimensions.


def is_ready(device, project_dir):
    """Check that the shape exists. This does not run any project code."""
    if device == "placeholder":
        return True
    path = Path(project_dir) / FILE_NAME
    return path.is_file() and bool(path.read_text(encoding="utf-8").strip())


def build(device, variables, run_dir):
    """Build the shape in run_dir. Call this only in a worker process."""
    if device == "placeholder":
        return placeholder.build(variables, run_dir)
    path = run_dir / FILE_NAME
    if not path.is_file():
        raise NotReadyError(f"Missing {FILE_NAME} in {run_dir}.")
    function = runpy.run_path(str(path)).get("build")
    if not callable(function):
        raise NotReadyError(f"{FILE_NAME} must define build(variables, run_dir).")
    return function(variables, run_dir)


def export_solid(model, run_dir, expected_size, warnings=()):
    """Check a CadQuery model, export it and return a CAD result.

    expected_size is the overall (x, y, z) size, calculated from the variables and
    not from the model. It catches shapes that are valid solids but distorted.
    Writes model.step for CFD and preview.svg for people. Units are millimetres.
    """
    import cadquery as cq  # Slow to import, so only loaded when needed.
    from cadquery import exporters

    if isinstance(model, cq.Shape):  # Accept a plain solid as well as a Workplane.
        model = cq.Workplane("XY").newObject([model])

    solids = model.solids().vals()
    if len(solids) != 1:
        raise ValueError(f"Expected one connected solid, found {len(solids)}.")
    solid = solids[0]
    if not solid.isValid() or solid.Volume() <= 0:
        raise ValueError("The shape is not a valid solid.")
    box = solid.BoundingBox()
    size = [box.xlen, box.ylen, box.zlen]
    if len(expected_size) != 3:
        raise ValueError("expected_size needs x, y and z.")
    for axis, actual, expected in zip("xyz", size, expected_size):
        if abs(actual - expected) > max(SIZE_TOLERANCE * expected, SIZE_TOLERANCE_MM):
            raise ValueError(
                f"The {axis} size is {actual:.2f} mm but should be {expected:.2f} mm. "
                "The shape may be distorted."
            )

    exporters.export(model, str(run_dir / "model.step"))
    exporters.export(model, str(run_dir / "preview.svg"))
    return {
        "files": ["model.step", "preview.svg"],
        "volume_mm3": solid.Volume(),
        "size_mm": size,
        "warnings": list(warnings),
        "synthetic": False,
    }
