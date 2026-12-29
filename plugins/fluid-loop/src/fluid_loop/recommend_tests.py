"""Recommend the next shape to make from test results alone, without CFD.

Reads experiments/tests.csv, one row per repeat:

    test,<each variable>,<objective>,<any limit>
    T01,30,120,2.9
    T01,30,120,3.1

The means and the measurement error are calculated here, not by the AI. The model
is a Gaussian process that allows for that error, with expected improvement.
"""

import csv
import warnings
from pathlib import Path

import numpy as np
from scipy.stats import norm, qmc
from sklearn.exceptions import ConvergenceWarning
from sklearn.gaussian_process import GaussianProcessRegressor
from sklearn.gaussian_process.kernels import ConstantKernel, Matern, WhiteKernel

from .recommend import (
    GRID_POWER,
    MAX_COUNT,
    SEED,
    SMALL_GAIN,
    _scale,
    _spread,
    _unscale,
    initial_count,
)

FILE = "experiments/tests.csv"
MAX_SCATTER = 0.05  # Share of the variance between tests.
MAX_SCATTER_NO_REPEATS = 0.3  # The measurement error is then unknown.
SAME = 1e-2  # Shapes closer than this share of the ranges count as one shape.


def load(project_dir, config):
    """Return one entry per test, with the mean of its repeats."""
    path = Path(project_dir) / FILE
    if not path.is_file():
        raise ValueError(f"Missing {FILE}.")
    with path.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        rows, columns = list(reader), reader.fieldnames or []
    variables, metric = list(config["variables"]), config["objective"]["metric"]
    absent = [name for name in ["test", *variables, metric] if name not in columns]
    if absent:
        raise ValueError(f"{FILE} needs these columns: {', '.join(absent)}.")
    limits = [c["metric"] for c in config["constraints"] if c["metric"] in columns]

    tests = {}
    for line, row in enumerate(rows, 2):
        name = (row["test"] or "").strip()
        if not name:
            raise ValueError(f"{FILE} line {line}: the test name is empty.")
        shape = {key: _number(row[key], line, key) for key in variables}
        test = tests.setdefault(name, {"test": name, "variables": shape, "repeats": {}})
        if test["variables"] != shape:
            raise ValueError(f"{FILE} line {line}: test {name} has two different shapes.")
        for key in dict.fromkeys([metric, *limits]):
            if key == metric or (row[key] or "").strip():
                value = _number(row[key], line, key)
                test["repeats"].setdefault(key, []).append(value)
    if not tests:
        raise ValueError(f"{FILE} has no results yet.")
    return list(tests.values())


def recommend(config, tests, count=1):
    """Return up to count shapes to make and test next."""
    if not 1 <= count <= MAX_COUNT:
        raise ValueError(f"count must be from 1 to {MAX_COUNT}.")
    objective = config["objective"]
    metric, unit = objective["metric"], objective.get("unit")
    x = np.array([_scale(test["variables"], config) for test in tests])
    limits, unchecked = [], []
    for item in config["constraints"]:
        rows = [i for i, test in enumerate(tests) if item["metric"] in test["repeats"]]
        if _shapes(x[rows]) >= initial_count(config):
            limits.append((item, rows))
        else:
            unchecked.append(item["metric"])
    common = {
        "source": "tests only, no CFD",
        "tests_used": [_summary(test, metric, unit) for test in tests],
        "tests_outside_the_ranges": [
            test["test"] for test, point in zip(tests, x) if min(point) < 0 or max(point) > 1
        ],
        "limits_without_enough_data": unchecked,
        "needs_user_approval": True,
    }
    missing = initial_count(config) - _shapes(x)
    if missing > 0:
        points = _spread(x.shape[1], initial_count(config), list(x))
        return {
            "method": "Latin hypercube sampling",
            "why": f"{missing} more different shapes must be tested before the model is used.",
            "recommendations": [
                {"variables": _unscale(p, config)} for p in points[: min(count, missing)]
            ],
            **common,
        }
    return {**_bayesian(config, tests, x, limits, count), **common}


def _bayesian(config, tests, x, limits, count):
    objective = config["objective"]
    metric = objective["metric"]
    sign = 1 if objective["direction"] == "maximize" else -1
    grid = qmc.Sobol(x.shape[1], seed=SEED).random_base2(GRID_POWER)

    chance, allowed = np.ones(len(grid)), np.ones(len(tests), bool)
    for item, rows in limits:
        model = _Model(x[rows], [tests[i]["repeats"][item["metric"]] for i in rows])
        chance *= _chance(item, *model.predict(grid))
    for item in config["constraints"]:
        for i, test in enumerate(tests):
            values = test["repeats"].get(item["metric"])
            if values and not _meets(item, np.mean(values)):
                allowed[i] = False

    model = _Model(x, [[sign * v for v in test["repeats"][metric]] for test in tests])
    inside = ((x >= 0) & (x <= 1)).all(axis=1)
    usable = np.flatnonzero(allowed & inside)
    # Compare with the model's value of the best test, not with its luckiest repeat.
    fitted = model.predict(x)[0]
    best = int(usable[np.argmax(fitted[usable])]) if len(usable) else None
    target = None if best is None else float(fitted[best])

    known, results, first_gain = list(x), [], None
    for _ in range(count):
        mean, sd = model.predict(grid)
        if target is None:
            score = chance.copy()
        else:
            z = (mean - target) / sd
            score = ((mean - target) * norm.cdf(z) + sd * norm.pdf(z)) * chance
        gaps = np.min([np.linalg.norm(grid - point, axis=1) for point in known], axis=0)
        score[gaps < SAME] = -1
        i = int(np.argmax(score))
        if first_gain is None and target is not None:
            first_gain = float(score[i])
        value, half = sign * float(mean[i]), 1.96 * float(sd[i])
        results.append(
            {
                "variables": _unscale(grid[i], config),
                "predicted_" + metric: value,
                "range_95_percent": [value - half, value + half],
                "chance_of_meeting_limits": float(chance[i]) if limits else None,
            }
        )
        known.append(grid[i])
        model.assume(grid[i])

    size = float(np.ptp(fitted)) or 1.0
    return {
        "method": "Bayesian optimization of test results "
        "(Gaussian process with measurement error, expected improvement)",
        "why": "No tested shape meets the limits yet, so this looks for one that does."
        if target is None
        else "Best balance of a good predicted value and a region not yet explored.",
        "best_test_so_far": None if best is None else tests[best]["test"],
        "best_value_so_far": None if target is None else sign * target,
        "measurement_error_from_repeats": model.repeated,
        "expected_improvement": first_gain,
        "little_left_to_gain": first_gain is not None and first_gain < SMALL_GAIN * size,
        "recommendations": results,
    }


class _Model:
    """Gaussian process of the true value, with the measurement error kept apart."""

    def __init__(self, x, repeats):
        means = np.array([np.mean(values) for values in repeats])
        self.middle, self.size = float(means.mean()), float(means.std()) or 1.0
        self.x, self.y = x, (means - self.middle) / self.size
        # Pool the repeats: two or three values alone say little about the error.
        extra = sum(len(values) - 1 for values in repeats)
        self.repeated = extra > 0
        squares = sum(float(np.sum((v - np.mean(v)) ** 2)) for v in repeats)
        variance = squares / extra / self.size**2 if extra else 0.0
        self.error = np.array([variance / len(values) for values in repeats]) + 1e-8
        # The white part is what repeats do not show, such as fabrication scatter.
        # It is limited: with few tests the fit would otherwise call the effect of
        # the shape an error. The length scale is limited for the same reason.
        most = MAX_SCATTER if self.repeated else MAX_SCATTER_NO_REPEATS
        kernel = ConstantKernel(1.0, (1e-2, 1e2)) * Matern(
            [0.5] * x.shape[1], (0.3, 10), nu=2.5
        ) + WhiteKernel(1e-2, (1e-6, most))
        self.gp = self._fit(kernel, "fmin_l_bfgs_b", 5)

    def _fit(self, kernel, optimizer, restarts=0):
        model = GaussianProcessRegressor(
            kernel,
            alpha=self.error,
            optimizer=optimizer,
            n_restarts_optimizer=restarts,
            random_state=SEED,
        )
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", ConvergenceWarning)
            return model.fit(self.x, self.y)

    def predict(self, points):
        mean, sd = self.gp.predict(points, return_std=True)
        variance = sd**2 - self.gp.kernel_.k2.noise_level
        return (
            mean * self.size + self.middle,
            np.sqrt(np.maximum(variance, 1e-10)) * self.size,
        )

    def assume(self, point):
        """Treat a recommended shape as tested, so that the next one differs."""
        value = self.gp.predict(point[None])[0]
        self.x, self.y = np.vstack([self.x, point]), np.append(self.y, value)
        self.error = np.append(self.error, 1e-8)
        self.gp = self._fit(self.gp.kernel_, None)


def _shapes(x):
    """Count the clearly different shapes."""
    different = []
    for point in x:
        if all(np.linalg.norm(point - other) >= SAME for other in different):
            different.append(point)
    return len(different)


def _summary(test, metric, unit):
    values = test["repeats"][metric]
    return {
        "test": test["test"],
        "variables": test["variables"],
        "mean": float(np.mean(values)),
        "unit": unit,
        "repeats": len(values),
        "standard_deviation": float(np.std(values, ddof=1)) if len(values) > 1 else None,
    }


def _meets(item, value):
    return item.get("min", -np.inf) <= value <= item.get("max", np.inf)


def _chance(item, mean, sd):
    chance = np.ones(len(mean))
    if "min" in item:
        chance *= norm.sf((item["min"] - mean) / sd)
    if "max" in item:
        chance *= norm.cdf((item["max"] - mean) / sd)
    return chance


def _number(text, line, name):
    try:
        value = float(text)
    except (TypeError, ValueError):
        value = float("nan")
    if not np.isfinite(value):
        raise ValueError(f"{FILE} line {line}: {name} must be a number, not {text!r}.")
    return value
