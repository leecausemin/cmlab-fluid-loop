"""Fake CFD for testing the loop. The numbers have no physical meaning."""

import time

READY = True


def run(cad, variables, config, project_dir, run_dir):
    """Return repeatable made-up values with a known optimum.

    Each variable is scaled to 0-1. The objective is best when every variable
    is at 0.6 of its range. Options: delay_sec and fail, for testing.
    """
    options = config["solver_options"]
    time.sleep(options.get("delay_sec", 0))
    if options.get("fail"):
        raise RuntimeError("Mock failure requested in solver_options.")

    scaled = [
        (variables[name] - spec["min"]) / (spec["max"] - spec["min"])
        for name, spec in config["variables"].items()
    ]
    distance = sum((x - 0.6) ** 2 for x in scaled) / len(scaled)
    objective = config["objective"]
    metrics = {item["metric"]: sum(scaled) / len(scaled) for item in config["constraints"]}
    metrics[objective["metric"]] = (
        1 + distance if objective["direction"] == "minimize" else 1 - distance
    )
    return {
        "solver": "mock",
        "converged": True,
        "metrics": metrics,
        "warnings": ["Synthetic values from the mock solver. Not CFD."],
        "synthetic": True,
    }
