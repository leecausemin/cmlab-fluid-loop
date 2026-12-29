"""Settings of a Fluent run, read from solver_options in config.yaml.

Every value that affects the result must be given. There are no hidden defaults:
the plugin fits any device, and the CFD owner decides the numbers.
"""

import re

from ..validation import is_number

OUTPUTS = ("CL", "CD", "Cm", "L/D", "Fx", "Fy", "Fz")
MODELS = ("laminar", "sst-k-omega")
SIDES = ("symmetry", "wall")

# name: (section, or None for the top level, smallest value, whether it may equal it)
NUMBERS = {
    "speed_m_s": (None, 0, False),
    "density_kg_m3": (None, 0, False),
    "viscosity_pa_s": (None, 0, False),
    "upstream_chords": ("domain", 0, False),
    "downstream_chords": ("domain", 0, False),
    "side_spans": ("domain", 0, False),
    "vertical_chords": ("domain", 0, False),
    "surface_min_chords": ("mesh", 0, False),
    "surface_max_chords": ("mesh", 0, False),
    "broad_face_chords": ("mesh", 0, False),
    "edge_face_chords": ("mesh", 0, False),
    "volume_max_chords": ("mesh", 0, False),
    "first_layer_chords": ("mesh", 0, False),
    "layers": ("mesh", 1, True),
    "layer_growth": ("mesh", 1, True),
    "residual": ("convergence", 0, False),
    "force_change": ("convergence", 0, False),
    "small_force_change": ("convergence", 0, True),
    "force_window": ("convergence", 2, True),
    "check_every": ("convergence", 1, True),
    "trend_window": ("convergence", 1, True),
    "max_iterations": ("convergence", 1, True),
}
WHOLE = ("layers", "force_window", "check_every", "trend_window", "max_iterations")
TURBULENCE = ("turbulence_intensity", "viscosity_ratio")
OTHER = (
    "angle_of_attack_deg",
    "model",
    "side_boundaries",
    "outputs",
    "cores",
    "version",
)


def problems(config):
    """List what is missing or wrong, in words that name the setting."""
    options = config["solver_options"]
    found = []
    for name, (section, low, equal) in NUMBERS.items():
        group = options if section is None else options.get(section)
        value = group.get(name) if isinstance(group, dict) else None
        label = name if section is None else f"{section}.{name}"
        if not is_number(value):
            found.append(f"solver_options needs {label}.")
        elif value < low or (value == low and not equal):
            found.append(f"{label} is too small.")
        elif name in WHOLE and int(value) != value:
            found.append(f"{label} must be a whole number.")

    angle = options.get("angle_of_attack_deg")
    if not is_number(angle) and angle not in config["variables"]:
        found.append(
            "solver_options needs angle_of_attack_deg: a number, the name of a variable, "
            "or 0 if the shape already includes the angle."
        )
    if options.get("model") not in MODELS:
        found.append(f"solver_options needs model: one of {', '.join(MODELS)}.")
    if options.get("side_boundaries") not in SIDES:
        found.append(
            f"solver_options needs side_boundaries: one of {', '.join(SIDES)}."
        )
    if options.get("model") == "sst-k-omega":
        for name in TURBULENCE:
            if not is_number(options.get(name)) or options[name] <= 0:
                found.append(f"The SST k-omega model needs {name}.")
    if not is_number(options.get("cores", 1)) or options.get("cores", 1) < 1:
        found.append("cores must be a positive whole number.")
    if "version" in options and not re.fullmatch(r"\d{3}", str(options["version"])):
        found.append("version must be a release number such as 252 for 2025 R2.")

    outputs = options.get("outputs", {})
    if not isinstance(outputs, dict) or not set(outputs.values()) <= set(OUTPUTS):
        found.append(f"outputs must map metric names to {', '.join(OUTPUTS)}.")
    else:
        needed = [config["objective"]["metric"]]
        needed += [item["metric"] for item in config["constraints"]]
        for metric in dict.fromkeys(needed):
            if metric not in outputs and metric not in OUTPUTS:
                found.append(
                    f"outputs must say which of {', '.join(OUTPUTS)} the metric {metric} is."
                )
    known = {
        *(n for n, spec in NUMBERS.items() if spec[0] is None),
        *TURBULENCE,
        *OTHER,
    }
    known |= {spec[0] for spec in NUMBERS.values() if spec[0]}
    found += [
        f"Unknown solver option: {name}." for name in options if name not in known
    ]
    return found


def angle_of(options, variables):
    angle = options["angle_of_attack_deg"]
    return float(angle if is_number(angle) else variables[angle])


def physics(options):
    """The options that change the result, for comparing two runs."""
    return {k: v for k, v in options.items() if k not in ("cores", "outputs")}
