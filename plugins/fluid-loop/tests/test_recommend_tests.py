"""Check recommendations made from test results alone, with known answers."""

import numpy as np
import pytest

from fluid_loop import validation
from fluid_loop.recommend_tests import load, recommend

CONFIG = """
device: custom
solver: none
variables:
  sweep: {min: 0, max: 40, unit: deg}
  chord: {min: 50, max: 90, unit: mm}
objective: {metric: glide_ratio, direction: maximize, unit: "1"}
"""


def glide(sweep, chord):
    """The best shape is sweep 25, chord 65, with a glide ratio of 4."""
    return 4 - ((sweep - 25) / 20) ** 2 - ((chord - 65) / 20) ** 2


def project(folder, lines, config=CONFIG, header="test,sweep,chord,glide_ratio"):
    (folder / "config.yaml").write_text(config, encoding="utf-8")
    (folder / "experiments").mkdir(exist_ok=True)
    text = "\n".join([header, *lines])
    (folder / "experiments/tests.csv").write_text(text, encoding="utf-8-sig")
    settings = validation.load_config(folder)
    return settings, load(folder, settings)


def rows(shapes, noise, seed=0, repeats=3):
    random = np.random.default_rng(seed)
    return [
        f"T{n:02d},{s},{c},{glide(s, c) + random.normal(0, noise):.4f}"
        for n, (s, c) in enumerate(shapes, 1)
        for _ in range(repeats)
    ]


START = [(2, 52), (38, 55), (10, 88), (35, 85), (20, 75), (5, 70)]


def test_means_come_from_the_repeats(tmp_path):
    lines = ["A,10,60,2.0", "A,10,60,3.0", "A,10,60,4.0"]
    config, tests = project(tmp_path, lines)
    [used] = recommend(config, tests)["tests_used"]
    assert (used["mean"], used["repeats"], used["standard_deviation"]) == (3.0, 3, 1.0)


def test_asks_for_more_shapes_first(tmp_path):
    config, tests = project(tmp_path, rows(START[:3], 0.1))
    result = recommend(config, tests, 5)
    assert result["method"] == "Latin hypercube sampling"
    assert len(result["recommendations"]) == 2  # Five different shapes are needed.


@pytest.mark.parametrize("seed", range(3))
def test_improves_noisy_tests(tmp_path, seed):
    shapes = list(START)
    for _ in range(6):
        config, tests = project(tmp_path, rows(shapes, 0.15, seed))
        best = recommend(config, tests)["recommendations"][0]["variables"]
        shapes.append((best["sweep"], best["chord"]))
    assert max(glide(*shape) for shape in START) < 3.75
    assert max(glide(*shape) for shape in shapes) > 3.9


def test_one_lucky_repeat_does_not_win(tmp_path):
    lines = rows(START, 0.05) + ["L,38,88,1.9", "L,38,88,2.1", "L,38,88,6.5"]
    config, tests = project(tmp_path, lines)
    result = recommend(config, tests)
    assert result["best_value_so_far"] < 4.5  # The lucky repeat alone was 6.5.


def test_differences_between_shapes_are_not_called_error(tmp_path):
    shapes = {(2, 52): (2.27, 2.41, 2.14), (38, 55): (3.45, 3.3, 3.3),
              (10, 88): (2.34, 2.13, 2.11), (35, 85): (2.84, 2.89, 2.75),
              (20, 75): (3.76, 3.57, 3.64), (5, 70): (2.88, 2.78, 2.76)}  # fmt: skip
    lines = [f"{s}-{c},{s},{c},{v}" for (s, c), values in shapes.items() for v in values]
    result = recommend(*project(tmp_path, lines))
    assert result["best_test_so_far"] == "20-75"
    assert result["best_value_so_far"] == pytest.approx(3.66, abs=0.1)
    best = result["recommendations"][0]["variables"]
    assert glide(best["sweep"], best["chord"]) > glide(20, 75)


def test_limits_and_batches(tmp_path):
    config_text = CONFIG + "constraints: [{metric: mass, max: 1.0}]\n"
    lines = [f"T{n},{s},{c},{glide(s, c)},{c / 65}" for n, (s, c) in enumerate(START)]
    header = "test,sweep,chord,glide_ratio,mass"
    config, tests = project(tmp_path, lines, config_text, header)
    result = recommend(config, tests, 3)
    shapes = [r["variables"] for r in result["recommendations"]]
    assert len({tuple(s.values()) for s in shapes}) == 3
    assert all(shape["chord"] < 70 for shape in shapes)
    assert result["best_test_so_far"] in ("T0", "T1")
    config, tests = project(tmp_path, rows(START, 0.1), config_text)
    assert recommend(config, tests)["limits_without_enough_data"] == ["mass"]


@pytest.mark.parametrize(
    ("lines", "message"),
    [
        (["A,10,60,good"], "must be a number"),
        (["A,10,60,2", "A,12,60,2"], "two different shapes"),
        ([",10,60,2"], "name is empty"),
        ([], "no results"),
    ],
)
def test_refuses_unclear_tables(tmp_path, lines, message):
    with pytest.raises(ValueError, match=message):
        project(tmp_path, lines)
