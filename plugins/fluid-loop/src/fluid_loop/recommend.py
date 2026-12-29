"""Recommend the next designs by calculation. Nothing here runs a design.

First designs: Latin hypercube sampling, which spreads points over the ranges.
Later designs: Bayesian optimization, with a Gaussian process (Matern 5/2) and
expected improvement (Jones, Schonlau and Welch, 1998). Constraints multiply the
score by the probability of meeting them.

Measured values never change the CFD records. Their difference from CFD is
modelled by a second Gaussian process, which is added to the prediction
(the idea of Kennedy and O'Hagan, 2001). Far from any tested design the
correction fades to zero and the uncertainty grows.

Seeds are fixed, so the same data give the same recommendation.
"""

import math
import warnings

# Import these here, not inside a function: on Windows the MCP server hangs if
# they are first loaded while it is already serving a request.
import numpy as np
from scipy.stats import norm, qmc
from sklearn.exceptions import ConvergenceWarning
from sklearn.gaussian_process import GaussianProcessRegressor
from sklearn.gaussian_process.kernels import ConstantKernel, Matern, WhiteKernel

from .validation import is_number

SEED = 0
MAX_COUNT = 5
GRID_POWER = 12  # 2**12 trial points
SMALL_GAIN = 0.01  # share of the observed range


def initial_count(config):
    """Number of spread-out designs to run before the model is used."""
    return max(5, 2 * len(config["variables"]))


def recommend(config, runs, measured=None, count=1):
    """Return up to count designs. runs holds the current solver's attempts."""
    if not 1 <= count <= MAX_COUNT:
        raise ValueError(f"count must be from 1 to {MAX_COUNT}.")
    count = min(count, config["max_designs"] - len(runs))
    if count < 1:
        raise ValueError("The design budget (max_designs) is used up.")

    names = list(config["variables"])
    metrics = [config["objective"]["metric"]]
    metrics += [item["metric"] for item in config["constraints"]]
    used, excluded = [], []
    for run in runs:
        if run["state"] != "completed":
            excluded.append({"design_id": run["design_id"], "reason": run["state"]})
        elif not run["converged"]:
            excluded.append({"design_id": run["design_id"], "reason": "not converged"})
        elif not all(is_number(run["metrics"].get(name)) for name in metrics):
            excluded.append({"design_id": run["design_id"], "reason": "missing metric"})
        else:
            used.append(run)
    tests = _check_measured(measured or [], used)
    tried = [_scale(run["variables"], config) for run in runs if run.get("variables")]
    common = {
        "used_designs": [run["design_id"] for run in used],
        "excluded_designs": excluded,
        "synthetic": config["solver"] == "mock",
        "needs_user_approval": True,
    }

    missing = initial_count(config) - len(used)
    if missing > 0:
        points = _spread(len(names), initial_count(config), tried)[: min(count, missing)]
        return {
            "method": "Latin hypercube sampling",
            "why": f"{missing} more converged designs are needed before the model is used.",
            "measured_designs_used": [],
            "recommendations": [{"variables": _unscale(p, config)} for p in points],
            **common,
        }
    return {**_bayesian(config, used, tests, tried, count), **common}


def _check_measured(measured, used):
    """Return {design_id: (value, standard_error)} for the objective."""
    known = {run["design_id"]: run for run in used}
    tests = {}
    for item in measured:
        design_id, value = item.get("design_id"), item.get("value")
        error = item.get("standard_error", 0)
        if design_id not in known:
            raise ValueError(f"Measured design {design_id} has no converged CFD result.")
        if known[design_id]["synthetic"]:
            raise ValueError("Measured values cannot be combined with synthetic results.")
        if design_id in tests:
            raise ValueError(f"Give one mean value for design {design_id}.")
        if not is_number(value) or not is_number(error) or error < 0:
            raise ValueError(f"Design {design_id} needs a value and a standard_error >= 0.")
        tests[design_id] = (value, error)
    return tests


def _scale(variables, config):
    return [
        (variables[name] - spec["min"]) / (spec["max"] - spec["min"])
        for name, spec in config["variables"].items()
    ]


def _unscale(point, config):
    """Return variables rounded to a thousandth of their range or finer."""
    result = {}
    for x, (name, spec) in zip(point, config["variables"].items()):
        low, high = spec["min"], spec["max"]
        digits = max(0, 3 - math.floor(math.log10(high - low)))
        value = round(low + float(x) * (high - low), digits)
        result[name] = min(max(value, low), high)
    return result


def _spread(dimensions, total, tried):
    """Return space-filling points, farthest from the tried ones first."""
    points = qmc.LatinHypercube(dimensions, seed=SEED).random(total)
    if not tried:
        return points
    chosen, known, left = [], np.array(tried), list(range(total))
    while left:
        gaps = [np.linalg.norm(known - points[i], axis=1).min() for i in left]
        i = left.pop(int(np.argmax(gaps)))
        if max(gaps) > 1e-2:
            chosen.append(points[i])
        known = np.vstack([known, points[i]])
    if chosen:
        return chosen
    # Every planned point was tried but some runs failed: use the emptiest spot.
    grid = qmc.Sobol(dimensions, seed=SEED).random_base2(GRID_POWER)
    gaps = np.min([np.linalg.norm(grid - p, axis=1) for p in tried], axis=0)
    return [grid[int(np.argmax(gaps))]]


def _fit(x, y):
    kernel = ConstantKernel(1.0, (1e-2, 1e3)) * Matern(
        [0.5] * x.shape[1], (0.05, 10), nu=2.5
    ) + WhiteKernel(1e-5, (1e-8, 1e-3))  # CFD repeats almost exactly.
    model = GaussianProcessRegressor(
        kernel, normalize_y=True, n_restarts_optimizer=5, random_state=SEED
    )
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", ConvergenceWarning)
        return model.fit(x, y)


def _fit_difference(model, x, difference, errors):
    """Model test minus CFD, with the length scales already learned from CFD."""
    size = float(np.mean(difference**2)) or 1e-12
    scales = model.kernel_.k1.k2.length_scale
    kernel = ConstantKernel(size, "fixed") * Matern(scales, "fixed", nu=2.5)
    noise = errors**2 + 1e-8 * size
    return GaussianProcessRegressor(kernel, alpha=noise, optimizer=None).fit(x, difference)


def _bayesian(config, used, tests, tried, count):
    objective = config["objective"]
    sign = 1 if objective["direction"] == "maximize" else -1
    x = np.array([_scale(run["variables"], config) for run in used])
    y = sign * np.array([run["metrics"][objective["metric"]] for run in used], float)
    limits = [
        (_fit(x, np.array([run["metrics"][item["metric"]] for run in used], float)), item)
        for item in config["constraints"]
    ]
    difference = None
    if tests:
        rows = [i for i, run in enumerate(used) if run["design_id"] in tests]
        values = [tests[used[i]["design_id"]] for i in rows]
        gap = np.array([sign * value for value, _ in values]) - y[rows]
        errors = np.array([error for _, error in values], float)

    grid = qmc.Sobol(x.shape[1], seed=SEED).random_base2(GRID_POWER)
    chance = np.ones(len(grid))
    for model, item in limits:
        mean, sd = model.predict(grid, return_std=True)
        sd = np.maximum(sd, 1e-12)
        if "min" in item:
            chance *= norm.sf((item["min"] - mean) / sd)
        if "max" in item:
            chance *= norm.cdf((item["max"] - mean) / sd)

    feasible = np.array([run["feasible"] for run in used])
    spread = float(np.ptp(y)) or abs(float(y[0])) or 1.0
    known, results, first_gain = list(tried), [], None
    model = _fit(x, y)
    if tests:
        difference = _fit_difference(model, x[rows], gap, errors)

    def predict(points):
        mean, sd = model.predict(points, return_std=True)
        if difference is not None:
            extra, extra_sd = difference.predict(points, return_std=True)
            mean, sd = mean + extra, np.hypot(sd, extra_sd)
        return mean, np.maximum(sd, 1e-12)

    best = float(predict(x[feasible])[0].max()) if feasible.any() else None
    x_now, y_now = x, y
    for _ in range(count):
        mean, sd = predict(grid)
        if best is None:
            score = chance.copy()
        else:
            z = (mean - best) / sd
            gain = (mean - best) * norm.cdf(z) + sd * norm.pdf(z)
            score = gain * chance
        gaps = np.min([np.linalg.norm(grid - p, axis=1) for p in known], axis=0)
        score[gaps < 1e-2] = -1
        i = int(np.argmax(score))
        if first_gain is None and best is not None:
            first_gain = float(score[i])
        value, half = sign * float(mean[i]), 1.96 * float(sd[i])
        results.append(
            {
                "variables": _unscale(grid[i], config),
                "predicted_" + objective["metric"]: value,
                "range_95_percent": [value - half, value + half],
                "chance_of_meeting_limits": float(chance[i]) if limits else None,
            }
        )
        known.append(grid[i])
        # For a batch, treat the CFD prediction as known so the next pick differs.
        # The learned settings stay fixed: a made-up point must not teach the model.
        x_now = np.vstack([x_now, grid[i]])
        y_now = np.append(y_now, model.predict(grid[i : i + 1])[0])
        kernel = model.kernel_
        model = type(model)(kernel, normalize_y=True, optimizer=None).fit(x_now, y_now)

    return {
        "method": "Bayesian optimization (Gaussian process, expected improvement)",
        "why": "No design meets the limits yet, so this looks for one that does."
        if best is None
        else "Best balance of a good predicted value and a region not yet explored.",
        "measured_designs_used": sorted(tests),
        "best_value_so_far": None if best is None else sign * best,
        "best_value_includes_test_correction": bool(tests) and best is not None,
        "expected_improvement": first_gain,
        "little_left_to_gain": first_gain is not None and first_gain < SMALL_GAIN * spread,
        "recommendations": results,
    }
