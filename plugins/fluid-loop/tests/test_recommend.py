"""Check the recommendations on problems whose answers are known.

Run from the plugin folder: uv run --with pytest pytest tests
"""

import asyncio
import math
import sys

import pytest
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from fluid_loop.recommend import initial_count, recommend


def make_config(direction="minimize", bounds=((-5, 10), (0, 15)), constraints=(), budget=60):
    return {
        "variables": {
            f"x{i}": {"min": low, "max": high} for i, (low, high) in enumerate(bounds)
        },
        "objective": {"metric": "f", "direction": direction},
        "constraints": list(constraints),
        "max_designs": budget,
        "solver": "fluent",
    }


def make_run(number, variables, metrics, feasible=True, **changes):
    return {
        "design_id": f"{number:03d}", "state": "completed", "converged": True,
        "synthetic": False, "variables": variables, "metrics": metrics,
        "feasible": feasible, **changes,
    }  # fmt: skip


def optimize(config, evaluate, budget, is_feasible=lambda metrics: True):
    runs = []
    while len(runs) < budget:
        variables = recommend(config, runs)["recommendations"][0]["variables"]
        for name, spec in config["variables"].items():
            assert spec["min"] <= variables[name] <= spec["max"]
        metrics = evaluate(variables)
        runs.append(make_run(len(runs) + 1, variables, metrics, is_feasible(metrics)))
    return runs


def branin(v):
    x, y = v["x0"], v["x1"]
    a = y - 5.1 / (4 * math.pi**2) * x**2 + 5 / math.pi * x - 6
    return {"f": a**2 + 10 * (1 - 1 / (8 * math.pi)) * math.cos(x) + 10}


def bowl(v):
    return {"f": 1 - (v["x0"] - 0.6) ** 2, "g": v["x0"]}


def test_finds_the_branin_minimum():
    runs = optimize(make_config(), branin, 25)
    assert min(run["metrics"]["f"] for run in runs) < 0.398 + 0.1  # The minimum is 0.398.


def test_maximizes_with_one_variable():
    runs = optimize(make_config("maximize", ((0, 1),)), bowl, 10)
    best = max(runs, key=lambda run: run["metrics"]["f"])
    assert abs(best["variables"]["x0"] - 0.6) < 0.02


def test_respects_a_limit():
    config = make_config("maximize", ((0, 1),), [{"metric": "g", "max": 0.4}])
    runs = optimize(config, bowl, 12, lambda metrics: metrics["g"] <= 0.4)
    best = max((r for r in runs if r["feasible"]), key=lambda run: run["metrics"]["f"])
    assert 0.36 < best["variables"]["x0"] <= 0.4


def test_same_data_give_the_same_answer_and_a_batch_has_no_repeats():
    config = make_config()
    runs = optimize(config, branin, 8)
    first, second = recommend(config, runs, count=5), recommend(config, runs, count=5)
    assert first == second
    points = {tuple(item["variables"].values()) for item in first["recommendations"]}
    assert len(points) == 5
    assert first["needs_user_approval"]


def test_measured_values_move_the_recommendation():
    """CFD says 0.8 is best; the tests show that performance drops above 0.5."""
    config = make_config("maximize", ((0, 1),))
    runs = [
        make_run(i + 1, {"x0": x}, {"f": 4 - (x - 0.8) ** 2})
        for i, x in enumerate((0.05, 0.25, 0.45, 0.65, 0.85, 0.8))
    ]
    before = recommend(config, runs)["recommendations"][0]["variables"]["x0"]
    measured = [{"design_id": "003", "value": 3.85}, {"design_id": "006", "value": 2.5}]
    result = recommend(config, runs, measured)
    after = result["recommendations"][0]["variables"]["x0"]
    assert before > 0.7
    assert after < 0.6
    assert result["measured_designs_used"] == ["003", "006"]
    assert runs[5]["metrics"]["f"] == 4  # The CFD record is unchanged.


def test_failed_runs_are_left_out_but_not_repeated():
    config = make_config("maximize", ((0, 1),))
    runs = []
    for i in range(initial_count(config) + 2):
        x = recommend(config, runs)["recommendations"][0]["variables"]["x0"]
        assert all(abs(x - run["variables"]["x0"]) > 1e-3 for run in runs)
        runs.append(make_run(i + 1, {"x0": x}, {"f": x}, converged=i % 2 == 0))
    assert "002" not in recommend(config, runs)["used_designs"]


def test_refuses_bad_measured_values_and_an_empty_budget():
    config = make_config("maximize", ((0, 1),), budget=6)
    runs = [make_run(i + 1, {"x0": i / 5}, {"f": i}, synthetic=i == 0) for i in range(5)]
    for bad in ({"design_id": "001", "value": 1}, {"design_id": "099", "value": 1},
                {"design_id": "002", "value": None}):  # fmt: skip
        with pytest.raises(ValueError):
            recommend(config, runs, [bad])
    with pytest.raises(ValueError):
        recommend(config, [*runs, make_run(6, {"x0": 0.5}, {"f": 1})])


def test_answers_through_the_mcp_server(tmp_path):
    """Loading the libraries during a request made the server hang on Windows."""
    (tmp_path / "config.yaml").write_text(
        "device: placeholder\nsolver: mock\nmax_designs: 10\n"
        "variables: {x0: {min: 0, max: 1}}\n"
        "objective: {metric: f, direction: maximize}\n"
    )

    async def ask():
        server = StdioServerParameters(
            command=sys.executable, args=["-m", "fluid_loop.server"]
        )
        async with stdio_client(server) as (read, write), ClientSession(read, write) as s:
            await s.initialize()
            call = s.call_tool("recommend_designs", {"project_dir": str(tmp_path)})
            return await asyncio.wait_for(call, 30)

    assert not asyncio.run(ask()).isError
