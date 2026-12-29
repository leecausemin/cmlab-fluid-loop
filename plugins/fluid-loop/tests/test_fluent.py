"""Check the Fluent route without Fluent. The flow in these tests is made up."""

import json
import math

import pytest
import yaml
from fake_fluent import Fluent

from fluid_loop import jobs, records, server
from fluid_loop.recommend import recommend
from fluid_loop.solvers import convergence, fluent, fluent_domain, fluent_options

OPTIONS = {
    "speed_m_s": 2.0,
    "angle_of_attack_deg": "angle",
    "density_kg_m3": 1.2,
    "viscosity_pa_s": 1.8e-5,
    "model": "laminar",
    "side_boundaries": "symmetry",
    "outputs": {"glide_ratio": "L/D"},
    "domain": {
        "upstream_chords": 2, "downstream_chords": 4, "side_spans": 1, "vertical_chords": 2,
    },
    "mesh": {
        "surface_min_chords": 0.01, "surface_max_chords": 0.4, "broad_face_chords": 0.1,
        "edge_face_chords": 0.05, "volume_max_chords": 0.4, "first_layer_chords": 0.002,
        "layers": 3, "layer_growth": 1.3,
    },
    "convergence": {
        "residual": 1e-3, "force_change": 0.01, "small_force_change": 1e-4, "force_window": 50,
        "check_every": 100, "trend_window": 500, "max_iterations": 2000,
    },
}  # fmt: skip
CONFIG = {
    "device": "custom",
    "solver": "fluent",
    "variables": {"chord": {"min": 30, "max": 60}, "angle": {"min": 0, "max": 10}},
    "objective": {"metric": "glide_ratio", "direction": "maximize"},
    "constraints": [],
    "max_designs": 10,
    "max_parallel": 1,
    "solver_options": OPTIONS,
}
RULES = OPTIONS["convergence"]
SHAPE = """import cadquery as cq
from fluid_loop.geometry import export_solid
def build(v, run_dir):
    model = cq.Workplane("XY").box(v["chord"], 80, 1)
    return export_solid(model, run_dir, (v["chord"], 80, 1))
"""


def settling(lift=4e-4, drag=1e-4):
    """Residuals and forces that settle after a few hundred iterations."""

    def solution(i):
        rest = math.exp(-i / 40)
        return rest, (drag * (1 + rest), 0.0, lift * (1 - rest), 1e-7)

    return solution


@pytest.fixture
def project(tmp_path, monkeypatch):
    """A project whose worker runs here, with a stand-in for Fluent."""
    (tmp_path / "geometry.py").write_text(SHAPE, encoding="utf-8")
    (tmp_path / "config.yaml").write_text(json.dumps(CONFIG), encoding="utf-8")
    monkeypatch.setattr(fluent, "find_installations", lambda: {"252": tmp_path})
    monkeypatch.setattr(jobs, "start", jobs.execute)
    monkeypatch.setattr(fluent, "LOG_WAIT_SEC", 0.1)
    sessions = []

    def use(solution=None, release="252", **options):
        def launch(_, __, run_dir):
            make = solution or settling()
            sessions.append(Fluent(release, run_dir, make, **options))
            return sessions[-1]

        monkeypatch.setattr(fluent, "_launch", launch)
        return tmp_path

    use.sessions = sessions
    return use


def submit(folder, **variables):
    values = {"chord": 40.0, "angle": 5.0, **variables}
    return server.submit_design(str(folder), values, "test")["design_id"]


@pytest.mark.parametrize("release", ["242", "251", "252", "261"])
@pytest.mark.parametrize("model", ["laminar", "sst-k-omega"])
def test_every_step_exists_in_each_release(project, release, model):
    folder = project(release=release)
    options = {
        **OPTIONS,
        "model": model,
        "turbulence_intensity": 0.01,
        "viscosity_ratio": 2,
    }
    config = {**CONFIG, "solver_options": options}
    (folder / "config.yaml").write_text(json.dumps(config), encoding="utf-8")
    design = submit(folder)
    status = server.get_status(str(folder), design)
    assert status["state"] == "completed", status
    cfd = server.get_result(str(folder), design)["cfd"]
    assert cfd["converged"] and not cfd["synthetic"] and cfd["warnings"] == []
    session = project.sessions[0]
    assert session.closed
    sizes = [v for name, v in session.steps if name == "Add Local Sizing"]
    assert [round(v["BOISize"], 6) for v in sizes] == [4.0, 2.0]  # Shares of 40 mm.
    layers = dict(session.steps)["Add Boundary Layers"]
    assert layers["FirstHeight"] == pytest.approx(0.08)


def test_forces_become_coefficients(project):
    folder = project()
    design = submit(folder)
    metrics = server.get_result(str(folder), design)["cfd"]["metrics"]
    pressure_area = 1.2 * 2**2 / 2 * 0.040 * 0.080
    assert metrics["CL"] == pytest.approx(4e-4 / pressure_area, rel=0.01)
    assert metrics["CD"] == pytest.approx(1e-4 / pressure_area, rel=0.01)
    assert metrics["glide_ratio"] == metrics["L/D"] == pytest.approx(4, rel=0.01)
    summary = json.loads(
        (folder / "runs" / design / "cfd-summary.json").read_text("utf-8")
    )
    assert summary["state"] == "converged" and summary["iterations"] % 100 == 0
    assert (folder / "runs" / design / "history.csv").is_file()


def test_the_loop_continues_from_fluent_results(project):
    """Recommend, run, record and recommend again, as the agents do."""
    folder = project()

    def solution(i):
        design = records.read_json(project.sessions[-1].run_dir / "design.json")[
            "variables"
        ]
        best = 5 - ((design["chord"] - 48) / 15) ** 2 - ((design["angle"] - 4) / 5) ** 2
        return settling(lift=1e-4 * best)(i)

    project(solution)
    for _ in range(9):
        advice = server.recommend_designs(str(folder))
        submit(folder, **advice["recommendations"][0]["variables"])
    assert advice["method"].startswith("Bayesian") and not advice["synthetic"]
    runs = server.list_designs(str(folder))
    best = max(run["metrics"]["glide_ratio"] for run in records.list_runs(folder))
    assert best > 4.7, runs
    tests = [{"design_id": "001", "value": 2.0, "standard_error": 0.1}]
    assert server.recommend_designs(str(folder), 1, tests)["measured_designs_used"] == [
        "001"
    ]


def test_an_unconverged_run_is_not_learned_from(project):
    def wavy(i):
        return 0.01, (1e-4, 0.0, 4e-4 * (1 + 0.2 * math.sin(i / 7)), 0.0)

    folder = project(wavy)
    design = submit(folder)
    result = server.get_result(str(folder), design)
    assert not result["cfd"]["converged"] and not result["assessment"]["feasible"]
    assert "No improvement" in result["cfd"]["warnings"][-1]
    advice = recommend(server.validation.load_config(folder), records.list_runs(folder))
    assert advice["excluded_designs"][0]["reason"] == "not converged"


@pytest.mark.parametrize(
    ("options", "message"),
    [
        ({"solution": lambda i: (float("nan"), (1e-4, 0, 1e-4, 0))}, "diverged"),
        ({"failing_task": "Generate the Volume Mesh"}, "Generate the Volume Mesh"),
        ({"refuse": {"model": "k-epsilon"}}, "instead of 'laminar'"),
    ],
)
def test_a_failure_is_reported_and_fluent_is_closed(project, options, message):
    folder = project(**options)
    status = server.get_status(str(folder), submit(folder))
    assert status["state"] == "failed" and message in status["error"]
    assert project.sessions[0].closed


def test_metres_are_recognized(project):
    folder = project(unit=1000.0)
    assert server.get_status(str(folder), submit(folder))["state"] == "completed"


def test_missing_settings_and_fluent_stop_the_run(project, monkeypatch):
    folder = project()
    options = {**OPTIONS, "speed_m_s": "TBD", "sped": 1}
    found = fluent_options.problems({**CONFIG, "solver_options": options})
    assert found == ["solver_options needs speed_m_s.", "Unknown solver option: sped."]
    monkeypatch.setattr(fluent, "find_installations", dict)
    with pytest.raises(ValueError, match="Fluent was not found"):
        submit(folder)


def test_the_example_lists_every_setting():
    text = (
        server.validation.SCHEMA_DIR.parent / "examples/fluent.example.yaml"
    ).read_text("utf-8")
    options = yaml.safe_load(text)["solver_options"]
    found = fluent_options.problems({**CONFIG, "solver_options": options})
    assert len(found) == len(fluent_options.NUMBERS) + 3  # And angle, model and sides.
    assert not [line for line in found if "Unknown" in line]


def test_changed_settings_are_not_compared(project):
    folder = project()
    submit(folder)
    config = {**CONFIG, "solver_options": {**OPTIONS, "speed_m_s": 3.0}}
    (folder / "config.yaml").write_text(json.dumps(config), encoding="utf-8")
    with pytest.raises(ValueError, match="CFD settings have changed"):
        submit(folder, chord=50.0)


def test_the_nose_turns_up_and_the_planform_stays(tmp_path):
    import cadquery as cq

    wing = cq.Workplane("XY").box(40, 80, 1)
    cq.exporters.export(wing, str(tmp_path / "model.step"))
    domain = fluent_domain.build(tmp_path / "model.step", tmp_path, OPTIONS, 10)
    assert domain["area_mm2"] == pytest.approx(40 * 80, rel=1e-6)
    low, high = domain["box"]
    assert low[1] == pytest.approx(-120) and high[1] == pytest.approx(120)
    front = [f["box"] for f in domain["faces"] if f["role"] == "edge"]
    front = min(front, key=lambda box: box[1][0])  # The face that ends at the lowest x.
    assert front[0][2] > 0


def test_convergence_rules():
    steady = {name: [1.0] * 60 for name in ("CL", "CD", "L/D")}
    low, high = {"continuity": 5e-4}, {"continuity": 5e-3}
    assert convergence.judge(100, low, steady, [], RULES) == "converged"
    assert convergence.judge(100, high, steady, [], RULES) == "running"
    drifting = {**steady, "CL": [1 + i / 1000 for i in range(60)]}
    assert convergence.judge(100, low, drifting, [], RULES) == "running"
    assert convergence.judge(2000, high, steady, [], RULES) == "limit"
    checks = [(n * 100, 5.0) for n in range(1, 6)]
    assert convergence.judge(600, high, steady, checks, RULES) == "stalled"
    better = [(n * 100, 50.0 / n) for n in range(1, 6)]
    assert convergence.judge(600, high, steady, better, RULES) == "running"
    assert convergence.judge(100, {}, steady, [], RULES) == "diverged"
