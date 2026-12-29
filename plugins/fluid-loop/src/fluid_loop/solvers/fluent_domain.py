"""The air around the device, built from model.step.

Axes: x is the chord and the flow direction with the leading edge at low x, y is
the span and z is normal to the wing. Units are millimetres. The angle of attack
turns the device, nose up when positive, so the flow is always along +x.
"""

import math
from pathlib import Path

OUTER = ("inlet", "outlet", "side-left", "side-right", "side-bottom", "side-top")
BROAD_SLOPE = 0.5  # A broad face points mostly up or down.
BROAD_SHARE = 0.05  # and is at least this share of the surface.


def build(step_file, folder, options, angle_deg):
    """Write domain.step and return its sizes, faces and reference values."""
    import cadquery as cq  # Slow to import, so only loaded when needed.

    solid = cq.importers.importStep(str(step_file)).solids().vals()[0]
    box = solid.BoundingBox()
    chord, span = box.xlen, box.ylen
    quarter = cq.Vector(box.xmin + chord / 4, (box.ymin + box.ymax) / 2, box.center.z)
    if angle_deg:
        solid = solid.rotate(quarter, quarter + cq.Vector(0, 1, 0), angle_deg)
        box = solid.BoundingBox()
    size = options["domain"]
    low = (
        box.xmin - size["upstream_chords"] * chord,
        box.ymin - size["side_spans"] * span,
        box.zmin - size["vertical_chords"] * chord,
    )
    high = (
        box.xmax + size["downstream_chords"] * chord,
        box.ymax + size["side_spans"] * span,
        box.zmax + size["vertical_chords"] * chord,
    )
    lengths = [b - a for a, b in zip(low, high)]
    fluid = cq.Solid.makeBox(*lengths, cq.Vector(*low)).cut(solid)
    solids = fluid.Solids()
    if len(solids) != 1 or not solids[0].isValid():
        raise ValueError("The air around the shape is not one valid volume.")
    fluid = solids[0]
    expected = math.prod(lengths) - solid.Volume()
    if abs(fluid.Volume() - expected) > 1e-6 * math.prod(lengths):
        raise ValueError("The device was not cut out of the air correctly.")

    up = cq.Vector(0, 0, 1)
    if angle_deg:
        turn = math.radians(angle_deg)
        up = cq.Vector(math.sin(turn), 0, math.cos(turn))
    faces, device = [], []
    for face in fluid.Faces():
        b = face.BoundingBox()
        extent = [[b.xmin, b.ymin, b.zmin], [b.xmax, b.ymax, b.zmax]]
        role = _outer_role(extent, low, high)
        entry = {"role": role, "box": extent}
        if role is None:
            entry["area"], entry["projected"] = _areas(face, up, chord / 1000)
            device.append(entry)
        faces.append(entry)
    surface = sum(entry["area"] for entry in device)
    for entry in device:
        broad = entry["projected"] >= BROAD_SLOPE * entry["area"]
        entry["role"] = (
            "broad" if broad and entry["area"] >= BROAD_SHARE * surface else "edge"
        )
    roles = [entry["role"] for entry in faces]
    if any(roles.count(name) != 1 for name in OUTER) or "broad" not in roles:
        raise ValueError(f"The faces of the air volume were not recognized: {roles}")

    file = Path(folder) / "domain.step"
    cq.exporters.export(cq.Workplane("XY").newObject([fluid]), str(file))
    return {
        "file": str(file),
        "box": [list(low), list(high)],
        "chord_mm": chord,
        "span_mm": span,
        # A closed surface shows its top and bottom, so half the sum is the planform.
        "area_mm2": sum(entry["projected"] for entry in device) / 2,
        "moment_point_mm": [quarter.x, quarter.y, quarter.z],
        "angle_of_attack_deg": angle_deg,
        "faces": faces,
    }


def _outer_role(extent, low, high):
    """Name a flat outer face of the box from its position."""
    tolerance = 1e-4 * max(b - a for a, b in zip(low, high))
    for axis, names in enumerate((OUTER[:2], OUTER[2:4], OUTER[4:])):
        for name, limit in zip(names, (low[axis], high[axis])):
            if all(abs(corner[axis] - limit) < tolerance for corner in extent):
                return name
    return None


def _areas(face, up, tolerance):
    """Return the area of a face, and its projection seen from above."""
    points, triangles = face.tessellate(tolerance)
    total = projected = 0.0
    for a, b, c in triangles:
        normal = (points[b] - points[a]).cross(points[c] - points[a])
        total += normal.Length / 2
        projected += abs(normal.dot(up)) / 2
    return total, projected


def match(boxes, domain):
    """Give every zone a role by comparing its position with the CAD faces.

    boxes: {zone_id: six numbers}. Also finds the order and the unit in which Fluent
    returned them, by comparing the whole model. Zones inside the air are left out.
    """
    low, high = domain["box"]
    tolerance = 0.02 * domain["chord_mm"]
    for order in ((0, 1, 2, 3, 4, 5), (0, 2, 4, 1, 3, 5)):
        for unit in (1.0, 1000.0):
            placed = {
                zone: [
                    [box[i] * unit for i in order[:3]],
                    [box[i] * unit for i in order[3:]],
                ]
                for zone, box in boxes.items()
            }
            whole = [
                [min(b[0][i] for b in placed.values()) for i in range(3)],
                [max(b[1][i] for b in placed.values()) for i in range(3)],
            ]
            if _gap(whole, [low, high]) < tolerance:
                return _roles(placed, domain, tolerance)
    raise ValueError("The size of the model in Fluent does not match the CAD file.")


def _roles(placed, domain, tolerance):
    roles, used = {}, set()
    for zone, box in placed.items():
        gaps = [_gap(box, face["box"]) for face in domain["faces"]]
        nearest = min(range(len(gaps)), key=gaps.__getitem__)
        if gaps[nearest] < tolerance:
            roles[zone] = domain["faces"][nearest]["role"]
            used.add(nearest)
    missing = {f["role"] for f in domain["faces"]} - set(roles.values())
    if missing:
        raise ValueError(
            f"Fluent has no zone at the position of: {', '.join(missing)}."
        )
    return roles


def _gap(first, second):
    return max(abs(a - b) for p, q in zip(first, second) for a, b in zip(p, q))
