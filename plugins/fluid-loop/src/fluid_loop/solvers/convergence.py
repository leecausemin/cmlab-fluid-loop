"""Judge a steady run from its history, by fixed rules and without AI."""

import math
import re

NUMBER = re.compile(r"^[+-]?(\d+\.?\d*|\.\d+)([eE][+-]?\d+)?$")


def read_residuals(text):
    """Return {iteration: {equation: value}} from Fluent's printed output."""
    rows, names = {}, []
    for line in text.splitlines():
        words = line.replace("!", " ").split()
        if not words:
            continue
        if words[0] == "iter":
            names = [w for w in words[1:] if w != "time/iter"]
        elif names and words[0].isdigit() and len(words) > len(names):
            values = [_plain(word) for word in words[1 : len(names) + 1]]
            if all(NUMBER.match(v) or v in ("nan", "inf") for v in values):
                rows[int(words[0])] = dict(zip(names, map(float, values)))
    return rows


def _plain(word):
    """Write Windows forms such as -nan(ind) as nan."""
    found = re.match(r"[+-]?(nan|inf)", word.lower())
    return found[1] if found else word


def read_reports(text):
    """Return {iteration: {report: value}} from a Fluent report file."""
    names, rows = [], {}
    for line in text.splitlines():
        if line.startswith("("):
            names = re.findall(r'"([^"]+)"', line)[1:]
            continue
        words = line.split()
        if names and len(words) == len(names) + 1 and NUMBER.match(words[0]):
            rows[int(float(words[0]))] = dict(zip(names, map(float, words[1:])))
    return rows


def spread(values, rules):
    """Return the change over the window, and the change that is allowed."""
    window = values[-int(rules["force_window"]) :]
    mean = sum(window) / len(window)
    allowed = max(rules["force_change"] * abs(mean), rules["small_force_change"])
    return max(window) - min(window), allowed


def distance(residuals, forces, rules):
    """How far the run is from its targets. 1 or less means that all are met."""
    worst = max(value / rules["residual"] for value in residuals.values())
    for values in forces.values():
        change, allowed = spread(values, rules)
        if change:
            worst = max(worst, change / allowed if allowed else math.inf)
    return worst


def judge(iterations, residuals, forces, checks, rules):
    """Return converged, diverged, stalled, limit or running.

    residuals: the latest value of each equation. forces: the history of CL, CD and
    L/D. checks: [(iteration, distance)] so far; this check is added to it.
    """
    numbers = [*residuals.values(), *(values[-1] for values in forces.values())]
    if not residuals or not all(math.isfinite(value) for value in numbers):
        return "diverged"
    enough = all(len(values) >= rules["force_window"] for values in forces.values())
    checks.append(
        (iterations, distance(residuals, forces, rules) if enough else math.inf)
    )
    if checks[-1][1] <= 1:
        return "converged"
    if iterations >= rules["max_iterations"]:
        return "limit"
    # Go on while the best distance still improves within the trend window.
    before = [d for i, d in checks if i <= iterations - rules["trend_window"]]
    recent = [d for i, d in checks if i > iterations - rules["trend_window"]]
    if before and math.isfinite(min(before)) and min(recent) > 0.95 * min(before):
        return "stalled"
    return "running"
