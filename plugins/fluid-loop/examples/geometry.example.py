"""Example project geometry: a plate with a hole. Not a real device.

Copy this file to <project>/geometry.py and replace the shape.
"""

import cadquery as cq

from fluid_loop.geometry import export_solid

# Fixed dimensions in mm. Dimensions that change belong in config.yaml.
WIDTH = 10.0
HOLE_DIAMETER = 2.0
MIN_THICKNESS = 0.1  # Fabrication limit


def build(variables, run_dir):
    length = variables["length"]
    thickness = variables["thickness"]
    if thickness < MIN_THICKNESS:
        raise ValueError(f"thickness must be at least {MIN_THICKNESS} mm.")

    # Origin at the centre of the plate, z is the thickness direction.
    model = (
        cq.Workplane("XY")
        .box(length, WIDTH, thickness)
        .faces(">Z")
        .workplane()
        .hole(HOLE_DIAMETER)
    )
    return export_solid(model, run_dir, expected_size=(length, WIDTH, thickness))
