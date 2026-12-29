"""Checks that the agent cannot skip: configuration, designs and results."""

import json
import math
from pathlib import Path

import jsonschema
import yaml

SCHEMA_DIR = Path(__file__).resolve().parents[2] / "schemas"
DEVICES = ("placeholder", "custom")
SOLVERS = ("mock", "fluent", "none")  # none: test results only, no CFD


ASSUMED_MARK = "ASSUMED"


def list_assumptions(project_dir):
    """Return the lines that the agent marked as assumed, not given by the user."""
    found = []
    for name in ("config.yaml", "geometry.py"):
        path = Path(project_dir) / name
        if path.is_file():
            lines = path.read_text(encoding="utf-8").splitlines()
            found += [f"{name}: {line.strip()}" for line in lines if ASSUMED_MARK in line]
    return found


def is_number(value):
    """Return True for finite numbers, but not for booleans."""
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
    )


def check_schema(data, name):
    """Raise ValueError if data does not match schemas/<name>.json."""
    schema = json.loads((SCHEMA_DIR / f"{name}.json").read_text(encoding="utf-8"))
    try:
        jsonschema.validate(data, schema)
    except jsonschema.ValidationError as error:
        raise ValueError(f"Invalid {name}: {error.message}") from error


def load_config(project_dir):
    """Read config.yaml and raise ValueError listing every problem found."""
    project = Path(project_dir)
    if not project.is_absolute():
        raise ValueError("project_dir must be an absolute path.")
    path = project / "config.yaml"
    if not path.is_file():
        raise ValueError(f"Missing configuration file: {path}")
    try:
        config = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as error:
        raise ValueError(f"config.yaml is not valid YAML: {error}") from error
    if not config:
        raise ValueError("config.yaml is empty. See examples/config.example.yaml.")
    if not isinstance(config, dict):
        raise ValueError("config.yaml must contain named settings.")

    problems = _config_problems(config)
    if problems:
        raise ValueError("Invalid config.yaml: " + " ".join(problems))
    config.setdefault("constraints", [])
    config.setdefault("max_designs", 1)
    config.setdefault("max_parallel", 1)
    config.setdefault("solver_options", {})
    return config


def _config_problems(config):
    problems = []
    if config.get("device") not in DEVICES:
        problems.append(f"device must be one of {DEVICES}.")
    if config.get("solver") not in SOLVERS:
        problems.append(f"solver must be one of {SOLVERS}.")
    if config.get("device") == "placeholder" and config.get("solver") in ("fluent", "none"):
        problems.append("The placeholder device works only with the mock solver.")

    variables = config.get("variables")
    if not isinstance(variables, dict) or not variables:
        problems.append("variables must define at least one variable.")
    else:
        for name, spec in variables.items():
            low, high = (
                (spec.get("min"), spec.get("max"))
                if isinstance(spec, dict)
                else (None, None)
            )
            if not (is_number(low) and is_number(high) and low < high):
                problems.append(f"{name} needs numeric bounds with min < max.")

    objective = config.get("objective")
    if (
        not isinstance(objective, dict)
        or not objective.get("metric")
        or objective.get("direction") not in ("minimize", "maximize")
    ):
        problems.append("objective needs a metric and a minimize/maximize direction.")

    constraints = config.get("constraints", [])
    if not isinstance(constraints, list):
        problems.append("constraints must be a list.")
    else:
        for item in constraints:
            limits = (
                [item[key] for key in ("min", "max") if key in item]
                if isinstance(item, dict)
                else []
            )
            if not limits or not item.get("metric") or not all(map(is_number, limits)):
                problems.append("Each constraint needs a metric and a numeric min or max.")

    budget = 1 if config.get("solver") == "none" else None  # Not used without CFD.
    for key, default in (("max_designs", budget), ("max_parallel", 1)):
        value = config.get(key, default)
        if not isinstance(value, int) or isinstance(value, bool) or value < 1:
            problems.append(f"{key} must be a positive whole number.")
    if not isinstance(config.get("solver_options", {}), dict):
        problems.append("solver_options must contain named settings.")
    return problems


def check_design(design, config):
    """Raise ValueError unless the design has every variable within bounds."""
    check_schema(design, "design")
    values, specs = design["variables"], config["variables"]
    problems = [f"Missing variable: {name}." for name in specs if name not in values]
    problems += [f"Unknown variable: {name}." for name in values if name not in specs]
    for name in values.keys() & specs.keys():
        low, high = specs[name]["min"], specs[name]["max"]
        if not is_number(values[name]) or not low <= values[name] <= high:
            problems.append(f"{name}={values[name]} is outside [{low}, {high}].")
    if problems:
        raise ValueError(" ".join(problems))


def assess_result(cfd, config):
    """Check a CFD result and decide whether the design is feasible."""
    check_schema(cfd, "cfd-result")
    metrics = cfd["metrics"]
    needed = {config["objective"]["metric"]}
    needed |= {item["metric"] for item in config["constraints"]}
    bad = sorted(name for name in needed if not is_number(metrics.get(name)))
    if bad:
        raise ValueError(f"Missing or non-finite metrics: {', '.join(bad)}")

    violations = []
    for item in config["constraints"]:
        value = metrics[item["metric"]]
        if "min" in item and value < item["min"]:
            violations.append(f"{item['metric']}={value:g} is below {item['min']:g}.")
        if "max" in item and value > item["max"]:
            violations.append(f"{item['metric']}={value:g} is above {item['max']:g}.")
    return {
        "feasible": cfd["converged"] and not violations,
        "constraint_violations": violations,
    }
