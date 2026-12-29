"""Ansys Fluent solver, driven through PyFluent.

One run: build the air volume, mesh it, set up a steady incompressible case, solve
in blocks until the convergence rules decide, then read the forces. All numbers
come from solver_options (see fluent_options.py). Written for Fluent 2024 R2 to
2026 R1. Setting names that differ between releases are chosen while running, and
every setting is read back, so a value that Fluent did not accept stops the run.

Files in the run folder: domain.step, mesh.msh.h5, result.cas.h5, result.dat.h5,
fluent.log, history.csv and cfd-summary.json.
"""

import csv
import json
import os
import re
import sys
import time
from pathlib import Path

from .. import NotReadyError
from . import convergence, fluent_domain, fluent_options

READY = True
DEVICE_ZONES = ("broad", "edge")
LOG_WAIT_SEC = 20  # Fluent's printed output arrives slightly after a command ends.
REPORTS = ("fx", "fy", "fz", "my")


def find_installations():
    """Return {release: folder}. Codex does not pass on AWP_ROOT, so look on disk too."""
    found = {}
    for name, value in {**_registry(), **os.environ}.items():
        if match := re.fullmatch(r"AWP_ROOT(\d{3})", name.upper()):
            found[match[1]] = Path(value)
    base = Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "ANSYS Inc"
    for folder in (
        *base.glob("v[0-9][0-9][0-9]"),
        *base.glob("ANSYS Student/v[0-9][0-9][0-9]"),
    ):
        found.setdefault(folder.name[1:], folder)
    return {
        release: f for release, f in sorted(found.items()) if (f / "fluent").is_dir()
    }


def problems(config):
    """List what stops a run: missing settings, or no Fluent on this computer."""
    found = fluent_options.problems(config)
    installed = find_installations()
    wanted = str(config["solver_options"].get("version", ""))
    if not installed:
        found.append("Ansys Fluent was not found on this computer.")
    elif wanted and wanted not in installed:
        found.append(
            f"Fluent {wanted} was not found. Installed: {', '.join(installed)}."
        )
    return found


def run(cad, variables, config, project_dir, run_dir):
    """Run one design in Fluent and return a CFD result."""
    if stops := problems(config):
        raise NotReadyError(" ".join(stops))
    options, run_dir = config["solver_options"], Path(run_dir)
    warnings, times = [], {}
    angle = fluent_options.angle_of(options, variables)
    domain = fluent_domain.build(run_dir / "model.step", run_dir, options, angle)

    installed = find_installations()
    release = str(options.get("version") or max(installed))
    for name, value in _registry().items():
        os.environ.setdefault(name, value)  # Such as the license server.
    os.environ[f"AWP_ROOT{release}"] = str(installed[release])
    session = _launch(release, options, run_dir)
    try:
        start = time.monotonic()
        mesh = _mesh(session, domain, options, run_dir)
        times["meshing_sec"] = round(time.monotonic() - start, 1)
        session = session.switch_to_solver()
        log = run_dir / "fluent.log"
        session.transcript.start(str(log))
        zones = mesh.pop("zones")
        _set_up(session, zones, domain, options, run_dir)
        _check_scale(session, domain, warnings)
        start = time.monotonic()
        outcome = _solve(session, domain, options, run_dir, log)
        times["solving_sec"] = round(time.monotonic() - start, 1)
        session.settings.file.write_case_data(
            file_name=_path(run_dir / "result.cas.h5")
        )
        evidence = _evidence(session, zones, options, warnings)
    finally:
        session.exit()

    for name in ("result.cas.h5", "result.dat.h5"):
        if not (run_dir / name).is_file():
            warnings.append(f"{name} was not saved.")
    if outcome["state"] != "converged":
        warnings.append(f"Not converged: {outcome['why']}")
    outputs = outcome.pop("outputs")
    solving = times["solving_sec"]
    cores = int(options.get("cores", 1))
    summary = {
        "fluent_release": release,
        **outcome,
        "outputs": outputs,
        "definitions": {
            "lift": "+z",
            "drag": "+x, the flow direction",
            "positive_moment": "nose up, about +y",
            "reference_area_mm2": domain["area_mm2"],
            "reference_length_mm": domain["chord_mm"],
            "moment_point_mm": domain["moment_point_mm"],
            "angle_of_attack_deg": angle,
        },
        "mesh": mesh,
        **evidence,
        **times,
        "sec_per_iteration": solving / max(outcome["iterations"], 1),
        "core_hours": solving * cores / 3600,
        "memory": "not measured",
        "solver_options": options,
        "faces": domain["faces"],
    }
    (run_dir / "cfd-summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    named = {
        name: outputs[source] for name, source in options.get("outputs", {}).items()
    }
    return {
        "solver": "fluent",
        "converged": outcome["state"] == "converged",
        "metrics": {**outputs, **named},
        "warnings": warnings,
        "synthetic": False,
    }


def _launch(release, options, run_dir):
    import ansys.fluent.core as pyfluent  # Slow, and only needed in the worker.

    return pyfluent.launch_fluent(
        mode="meshing",
        precision="double",
        processor_count=int(options.get("cores", 1)),
        product_version=int(release),
        cwd=str(run_dir),
        start_timeout=600,
        cleanup_on_exit=True,
    )


def _registry():
    """Return the environment variables saved in Windows."""
    if sys.platform != "win32":
        return {}
    import winreg

    found = {}
    machine = r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment"
    for root, path in (
        (winreg.HKEY_LOCAL_MACHINE, machine),
        (winreg.HKEY_CURRENT_USER, "Environment"),
    ):
        try:
            with winreg.OpenKey(root, path) as key:
                for index in range(winreg.QueryInfoKey(key)[1]):
                    name, value, _ = winreg.EnumValue(key, index)
                    if name.upper() != "PATH" and isinstance(value, str):
                        found[name] = winreg.ExpandEnvironmentStrings(value)
        except OSError:
            continue
    return found


# Meshing: the watertight workflow, in mm


def _mesh(session, domain, options, run_dir):
    mesh, chord = options["mesh"], domain["chord_mm"]
    workflow, tools = session.workflow, session.meshing_utilities
    workflow.InitializeWorkflow(WorkflowType="Watertight Geometry")
    _task(
        workflow,
        "Import Geometry",
        FileName=_path(domain["file"]),
        LengthUnit="mm",
        CadImportOptions={"OneZonePer": "face"},
    )

    # Zones are recognized by position, because face names do not survive STEP.
    roles = _roles(tools, domain)
    for role in DEVICE_ZONES:
        names = [_zone_name(tools, zone) for zone, r in roles.items() if r == role]
        if names:
            _task(
                workflow,
                "Add Local Sizing",
                child=True,
                AddChild="yes",
                BOIControlName=f"size-{role}",
                BOIExecution="Face Size",
                BOIZoneorLabel="zone",
                BOIFaceZoneList=names,
                BOISize=mesh[f"{role}_face_chords"] * chord,
            )
    _task(
        workflow,
        "Generate the Surface Mesh",
        CFDSurfaceMeshControls={
            "MinSize": mesh["surface_min_chords"] * chord,
            "MaxSize": mesh["surface_max_chords"] * chord,
        },
    )
    zones = _rename(
        tools, domain, options
    )  # The surface mesh reads the CAD file again.
    broad = [name for name in zones["device"] if name.startswith("device-broad")]
    tools.add_labels_on_face_zones(face_zone_name_list=broad, label_name_list=["broad"])

    describe = workflow.TaskObject["Describe Geometry"]
    describe.UpdateChildTasks(SetupTypeChanged=False)
    describe.Arguments.set_state(
        {"SetupType": "The geometry consists of only fluid regions with no voids"}
    )
    describe.UpdateChildTasks(SetupTypeChanged=True)
    _done(describe.Execute(), "Describe Geometry")
    _task(workflow, "Update Boundaries")
    _task(workflow, "Update Regions")
    _task(
        workflow,
        "Add Boundary Layers",
        child=True,
        AddChild="yes",
        BLControlName="broad-layers",
        OffsetMethodType="uniform",
        NumberOfLayers=int(mesh["layers"]),
        FirstHeight=mesh["first_layer_chords"] * chord,
        Rate=mesh["layer_growth"],
        FaceScope={"GrowOn": "selected-labels"},
        BlLabelList=["broad"],
    )
    _task(
        workflow,
        "Generate the Volume Mesh",
        VolumeFill="poly-hexcore",
        VolumeFillControls={"HexMaxCellLength": mesh["volume_max_chords"] * chord},
    )
    zones = _rename(tools, domain, options)
    session.meshing.File.WriteMesh(FileName=_path(run_dir / "mesh.msh.h5"))
    quality = "Orthogonal Quality"
    return {
        "zones": zones,
        "cells": tools.get_cell_zone_count(cell_zone_name_pattern="*"),
        "orthogonal_quality_limits": tools.get_cell_quality_limits(
            cell_zone_name_pattern="*", measure=quality
        ),
    }


def _task(workflow, name, child=False, **arguments):
    task = workflow.TaskObject[name]
    if arguments:
        task.Arguments.set_state(arguments)
    _done(task.AddChildAndUpdate() if child else task.Execute(), name)


def _done(result, name):
    if result is False:
        raise RuntimeError(f"Fluent Meshing could not finish the step: {name}.")


def _roles(tools, domain):
    boxes = {}
    for zone in tools.get_face_zones(filter="*"):
        box = tools.get_bounding_box_of_zone_list(zone_id_list=[zone])
        flat = [
            v
            for part in box
            for v in (part if isinstance(part, (list, tuple)) else [part])
        ]
        boxes[zone] = [float(v) for v in flat]
    return fluent_domain.match(boxes, domain)


def _zone_name(tools, zone):
    name = tools.convert_zone_ids_to_name_strings(zone_id_list=[zone])
    return name[0] if isinstance(name, (list, tuple)) else name


def _rename(tools, domain, options):
    """Give the zones fixed names and return them by purpose."""
    names = {"inlet": [], "outlet": [], "sides": [], "device": []}
    counts = {}
    for zone, role in sorted(_roles(tools, domain).items()):
        counts[role] = counts.get(role, 0) + 1
        if role in DEVICE_ZONES:
            name, group = f"device-{role}-{counts[role]}", "device"
        elif role in ("inlet", "outlet"):
            name, group = role if counts[role] == 1 else f"{role}-{counts[role]}", role
        else:
            name, group = f"{options['side_boundaries']}-{role}-{counts[role]}", "sides"
        if _zone_name(tools, zone) != name:
            tools.rename_face_zone(zone_id=zone, new_name=name)
        names[group].append(name)
    return names


# Solving


def _set_up(session, zones, domain, options, run_dir):
    setup, solution = session.settings.setup, session.settings.solution
    _put(setup.general.solver.type, "pressure-based")
    _put(setup.general.solver.time, "steady")
    viscous = setup.models.viscous
    if options["model"] == "laminar":
        _put(viscous.model, "laminar")
    else:
        _put(viscous.model, "k-omega")
        _put(viscous.k_omega_model, "sst")
    air = setup.materials.fluid["air"]
    for part, value in (("density", "density_kg_m3"), ("viscosity", "viscosity_pa_s")):
        _put(getattr(air, part).option, "constant")
        _put(getattr(air, part).value, options[value])

    boundaries = setup.boundary_conditions
    for group, kind in (
        ("inlet", "velocity-inlet"),
        ("outlet", "pressure-outlet"),
        ("sides", options["side_boundaries"]),
        ("device", "wall"),
    ):
        boundaries.set_zone_type(zone_list=zones[group], new_type=kind)
    for name in zones["inlet"]:
        inlet = boundaries.velocity_inlet[name]
        _put(
            _first(inlet.momentum, "velocity_magnitude", "velocity").value,
            options["speed_m_s"],
        )
        if options["model"] != "laminar":
            _put(
                inlet.turbulence.turbulence_specification,
                "Intensity and Viscosity Ratio",
            )
            _put(inlet.turbulence.turbulent_intensity, options["turbulence_intensity"])
            _put(inlet.turbulence.turbulent_viscosity_ratio, options["viscosity_ratio"])
    if options["model"] != "laminar":
        for name in zones["outlet"]:
            back = boundaries.pressure_outlet[name].turbulence
            _put(back.turbulence_specification, "Intensity and Viscosity Ratio")
            _put(back.backflow_turbulent_intensity, options["turbulence_intensity"])
            _put(back.backflow_turbulent_viscosity_ratio, options["viscosity_ratio"])

    methods = solution.methods
    _put(methods.p_v_coupling.flow_scheme, "Coupled")
    space = _first(methods, "spatial_discretization", "discretization_scheme")
    schemes = getattr(space, "discretization_scheme", space)
    _put(schemes["mom"], "second-order-upwind")
    _put(solution.monitor.residual.options.criterion_type, "none")  # Judged below.

    reports = solution.report_definitions
    for name, direction in (("fx", [1, 0, 0]), ("fy", [0, 1, 0]), ("fz", [0, 0, 1])):
        reports.force[name] = {}
        _put(reports.force[name].force_vector, direction)
        _force_not_coefficient(reports.force[name], zones["device"])
    reports.moment["my"] = {}
    _put(reports.moment["my"].mom_center, [v / 1000 for v in domain["moment_point_mm"]])
    _put(reports.moment["my"].mom_axis, [0, 1, 0])
    _force_not_coefficient(reports.moment["my"], zones["device"])
    files = solution.monitor.report_files
    files["history"] = {}
    _put(files["history"].report_defs, list(REPORTS))
    files["history"].file_name.set_state(_path(run_dir / "history.out"))
    solution.initialization.hybrid_initialize()


def _force_not_coefficient(report, zones):
    _put(report.zones, zones)
    choice = report.report_output_type
    allowed = choice.allowed_values() or []
    plain = [value for value in allowed if "coef" not in value.lower()]
    if not plain:
        raise RuntimeError(f"Fluent offers no force in newtons, only: {allowed}")
    _put(choice, plain[0])


def _first(parent, *names):
    """Return the first setting that this release has."""
    for name in names:
        if name in parent.child_names:
            return getattr(parent, name)
    raise RuntimeError(
        f"This Fluent release has none of these settings: {', '.join(names)}"
    )


def _put(setting, value):
    """Set a value and read it back."""
    setting.set_state(value)
    actual = setting.get_state()
    if not _same(actual, value):
        raise RuntimeError(
            f"Fluent kept {actual!r} instead of {value!r} for {setting.path}."
        )


def _same(actual, value):
    if isinstance(value, (list, tuple)):
        return (
            isinstance(actual, (list, tuple))
            and len(actual) == len(value)
            and all(map(_same, actual, value))
        )
    if isinstance(value, str):
        return str(actual).lower() == value.lower()
    return isinstance(actual, (int, float)) and abs(actual - value) <= 1e-6 * max(
        abs(value), 1e-12
    )


def _check_scale(session, domain, warnings):
    """Check a known area in solver units, so that mm are never taken for metres."""
    low, high = domain["box"]
    expected = (high[1] - low[1]) * (high[2] - low[2]) / 1e6
    try:
        actual = float(session.fields.reduction.area(locations=["inlet"]))
    except Exception as error:  # Extra evidence only; older releases may lack it.
        warnings.append(f"The scale in the solver was not checked: {error}")
        return
    if abs(actual - expected) > 0.01 * expected:
        raise RuntimeError(
            f"The inlet is {actual:g} m2 in Fluent but should be {expected:g} m2."
        )


def _solve(session, domain, options, run_dir, log):
    """Iterate in blocks until the rules in convergence.py reach a decision."""
    rules, checks = options["convergence"], []
    state, done = "running", 0
    while state == "running":
        block = int(min(rules["check_every"], rules["max_iterations"] - done))
        failure = None
        try:
            session.settings.solution.run_calculation.iterate(iter_count=block)
        except Exception as error:
            failure = error
        done += block
        residuals, reports = _history(run_dir, log, 0 if failure else done)
        _save_history(run_dir, residuals, reports, domain, options)
        if failure:
            raise RuntimeError(
                f"Fluent stopped before iteration {done}: {failure}"
            ) from failure
        rows = [
            coefficients(reports[i], domain, options) for i in sorted(reports) if i > 0
        ]
        forces = {name: [row[name] for row in rows] for name in ("CL", "CD", "L/D")}
        state = convergence.judge(done, residuals[done], forces, checks, rules)
        if state == "diverged":
            raise RuntimeError(f"The solution diverged before iteration {done}.")
    changes = {}
    for name, values in forces.items():
        change, allowed = convergence.spread(values, rules)
        changes[name] = {"change": change, "allowed": allowed}
    why = {
        "converged": "All targets are met.",
        "stalled": f"No improvement over the last {rules['trend_window']} iterations.",
        "limit": f"The limit of {rules['max_iterations']} iterations was reached.",
    }[state]
    return {
        "state": state,
        "why": why,
        "iterations": done,
        "residuals": residuals[done],
        "changes_in_window": changes,
        "outputs": rows[-1],
    }


def _history(run_dir, log, last):
    """Read the residuals and forces, waiting until the last iteration has arrived."""
    until = time.monotonic() + LOG_WAIT_SEC
    while True:
        text = (
            log.read_text(encoding="utf-8", errors="replace") if log.is_file() else ""
        )
        residuals = convergence.read_residuals(text)
        reports = {}
        for file in run_dir.glob("history*.out"):
            reports.update(
                convergence.read_reports(
                    file.read_text(encoding="utf-8", errors="replace")
                )
            )
        if not last or (last in residuals and last in reports):
            return residuals, reports
        if time.monotonic() > until:
            raise RuntimeError(f"Fluent did not report iteration {last}.")
        time.sleep(0.2)


def coefficients(row, domain, options):
    """Turn forces in N and N m into coefficients."""
    area = domain["area_mm2"] / 1e6
    pressure = options["density_kg_m3"] * options["speed_m_s"] ** 2 / 2
    lift, drag = row["fz"], row["fx"]
    return {
        "CL": lift / (pressure * area),
        "CD": drag / (pressure * area),
        "Cm": row["my"] / (pressure * area * domain["chord_mm"] / 1000),
        "L/D": lift / drag if drag else float("nan"),
        "Fx": drag,
        "Fy": row["fy"],
        "Fz": lift,
    }


def _save_history(run_dir, residuals, reports, domain, options):
    equations = sorted({name for row in residuals.values() for name in row})
    with (run_dir / "history.csv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["iteration", *equations, *fluent_options.OUTPUTS])
        for i in sorted({*residuals, *reports}):
            forces = coefficients(reports[i], domain, options) if i in reports else {}
            row = [residuals.get(i, {}).get(name) for name in equations]
            writer.writerow(
                [i, *row, *(forces.get(name) for name in fluent_options.OUTPUTS)]
            )


def _evidence(session, zones, options, warnings):
    """Collect checks for the report. A missing one is a warning, not a failure."""
    reports = session.settings.solution.report_definitions
    found = {}

    def measure(name, kind, report_type, places, **more):
        try:
            group = getattr(reports, kind)
            group[name] = {}
            _put(group[name].report_type, report_type)
            for key, value in more.items():
                _put(getattr(group[name], key), value)
            _put(_first(group[name], *places[0]), places[1])
            found[name] = _value(reports.compute(report_defs=[name]), name)
        except Exception as error:
            found[name] = "not measured"
            warnings.append(f"{name} was not measured: {error}")

    ends = zones["inlet"] + zones["outlet"]
    measure("mass_imbalance_kg_s", "flux", "flux-massflow", (("boundaries",), ends))
    if options["model"] != "laminar":
        where = (("surface_names",), zones["device"])
        measure("y_plus_max", "surface", "surface-facetmax", where, field="y-plus")
    return found


def _value(answer, name):
    """Take the number out of PyFluent's answer, such as [{'name': [1.2, 'kg/s']}]."""
    while not isinstance(answer, (int, float)):
        if isinstance(answer, dict):
            answer = answer[name]
        elif isinstance(answer, (list, tuple)):
            answer = answer[0]
        else:
            raise RuntimeError(f"Unexpected answer: {answer!r}")
    return float(answer)


def _path(path):
    return Path(path).as_posix()
