"""A stand-in for Fluent. It accepts only names that exist in PyFluent's own files.

It checks the order of the steps and the spelling of every setting for one release,
and moves through a made-up solution. It says nothing about meshes or real flow.
"""

import importlib
import re
from pathlib import Path

GENERATED = "ansys.fluent.core.generated"
TASKS = {
    "Import Geometry": "ImportGeometry",
    "Add Local Sizing": "AddLocalSizingWTM",
    "Generate the Surface Mesh": "GenerateTheSurfaceMeshWTM",
    "Describe Geometry": "GeometrySetup",
    "Update Boundaries": "UpdateBoundaries",
    "Update Regions": "UpdateRegions",
    "Add Boundary Layers": "AddBoundaryLayers",
    "Generate the Volume Mesh": "GenerateTheVolumeMeshWTM",
}


class Setting:
    """One place in the settings tree of a release."""

    def __init__(self, kind, path, fluent):
        self.__dict__.update(kind=kind, path=path, fluent=fluent, state=None, items={})

    @property
    def child_names(self):
        return self.kind.child_names

    def __getattr__(self, name):
        if name not in self.items:
            if name not in getattr(self.kind, "_child_classes", {}):
                raise AttributeError(f"{self.path} has no {name}")
            self.items[name] = Setting(
                self.kind._child_classes[name], f"{self.path}/{name}", self.fluent
            )
        return self.items[name]

    def __setattr__(self, name, value):
        raise AssertionError(f"Use set_state for {self.path}/{name}")

    def __getitem__(self, name):
        if name not in self.items:
            if name not in ("mom", "air") and name not in self.fluent.zone_names():
                raise KeyError(name)
            self[name] = {}
        return self.items[name]

    def __setitem__(self, name, value):
        assert value == {}
        kind = self.kind.child_object_type
        self.items[name] = Setting(kind, f"{self.path}/{name}", self.fluent)

    def set_state(self, value):
        assert not self.child_names if hasattr(self.kind, "child_names") else True
        self.__dict__["state"] = self.fluent.refuse.get(self.path.split("/")[-1], value)

    def get_state(self):
        return self.state

    def allowed_values(self):
        assert self.path.endswith("report_output_type")
        kind = "Moment" if "/moment/" in self.path else "Force"
        return [f"{kind} Coefficient", kind]

    def __call__(self, **arguments):
        assert set(arguments) <= set(self.kind.argument_names), (self.path, arguments)
        return self.fluent.command(self.path.split("/", 1)[1], arguments)


class Task:
    def __init__(self, name, fluent):
        self.name, self.fluent, self.Arguments = name, fluent, self
        self.known = fluent.task_arguments(TASKS[name])

    def set_state(self, values):
        assert set(values) <= self.known, set(values) - self.known
        self.fluent.steps.append((self.name, values))

    def Execute(self):
        self.fluent.ran.append(self.name)
        return self.name != self.fluent.failing_task

    AddChildAndUpdate = Execute

    def UpdateChildTasks(self, SetupTypeChanged):
        pass


class Fluent:
    """Acts as the meshing session, the solver session and their services."""

    def __init__(self, release, run_dir, solution, **options):
        self.release, self.run_dir, self.solution = release, Path(run_dir), solution
        self.refuse = options.get("refuse", {})
        self.failing_task = options.get("failing_task")
        self.unit = options.get("unit", 1.0)
        self.steps, self.ran, self.commands = [], [], []
        self.types, self.done, self.closed = {}, 0, False
        self.workflow = self.meshing_utilities = self.meshing = self.File = self
        self.transcript = self.fields = self.reduction = self
        settings = importlib.import_module(f"{GENERATED}.v{release}.solver.settings")
        self.settings = Setting(settings.root, "root", self)
        source = Path(settings.__file__).parents[1] / "meshing"
        self.meshing_code = (source / "meshing.py").read_text(encoding="utf-8")
        self.tool_code = (source / "meshing_utilities.py").read_text(encoding="utf-8")
        self.zones = {}

    # Meshing

    def InitializeWorkflow(self, WorkflowType):
        assert WorkflowType == "Watertight Geometry"
        self.TaskObject = {name: Task(name, self) for name in TASKS}

    def task_arguments(self, command):
        body = re.search(
            rf"\n    class {command}\(PyCommand\):(.*?)(?=\n    class )",
            self.meshing_code,
            re.DOTALL,
        )
        return set(re.findall(r"\n        (\w+) : ", body[1]))

    def tool(self, name, **arguments):
        body = re.search(
            rf"\n    class {name}\(.*?(?=\n    class )", self.tool_code, re.DOTALL
        )
        assert body, name
        assert set(arguments) <= set(re.findall(r"\n        (\w+) : ", body[0])), (
            arguments
        )

    def load(self):
        """Read the faces back from the STEP file that the solver code wrote."""
        import cadquery as cq

        file = dict(self.steps)["Import Geometry"]["FileName"]
        fluid = cq.importers.importStep(file).solids().vals()[0]
        self.zones = {}
        for number, face in enumerate(reversed(fluid.Faces()), 40):
            b = face.BoundingBox()
            box = [b.xmin, b.ymin, b.zmin, b.xmax, b.ymax, b.zmax]
            self.zones[number] = [f"solid:{number}", [v / self.unit for v in box]]

    def get_face_zones(self, **arguments):
        self.tool("get_face_zones", **arguments)
        if self.ran[-1] in ("Import Geometry", "Generate the Surface Mesh"):
            self.load()
        extra = {}
        if self.ran[-1] == "Generate the Volume Mesh":  # The faces between the cells.
            boxes = [box for _, box in self.zones.values()]
            low = [min(b[i] for b in boxes) for i in range(3)]
            high = [max(b[i] for b in boxes) for i in range(3, 6)]
            extra = {99: ["interior", low + high]}
        self.now = {**self.zones, **extra}
        return list(self.now)

    def get_bounding_box_of_zone_list(self, **arguments):
        self.tool("get_bounding_box_of_zone_list", **arguments)
        box = self.now[arguments["zone_id_list"][0]][1]
        return [box[:3], box[3:]]

    def convert_zone_ids_to_name_strings(self, **arguments):
        self.tool("convert_zone_ids_to_name_strings", **arguments)
        return [self.now[zone][0] for zone in arguments["zone_id_list"]]

    def rename_face_zone(self, **arguments):
        self.tool("rename_face_zone", **arguments)
        self.zones[arguments["zone_id"]][0] = arguments["new_name"]

    def add_labels_on_face_zones(self, **arguments):
        self.tool("add_labels_on_face_zones", **arguments)
        assert set(arguments["face_zone_name_list"]) <= self.zone_names()

    def get_cell_zone_count(self, **arguments):
        self.tool("get_cell_zone_count", **arguments)
        return 1000

    def get_cell_quality_limits(self, **arguments):
        self.tool("get_cell_quality_limits", **arguments)
        return [0.2, 1.0]

    def WriteMesh(self, FileName):
        Path(FileName).touch()

    def zone_names(self):
        return {name for name, _ in self.zones.values()}

    # Solver

    def switch_to_solver(self):
        assert self.ran[-1] == "Generate the Volume Mesh"
        return self

    def start(self, file_name):
        self.log = Path(file_name)
        self.log.write_text("Fluent\n", encoding="utf-8")

    def area(self, locations):
        box = next(box for name, box in self.zones.values() if name == locations[0])
        return (box[4] - box[1]) * (box[5] - box[2]) * self.unit**2 / 1e6

    def command(self, path, arguments):
        self.commands.append((path, arguments))
        if path.endswith("set_zone_type"):
            assert set(arguments["zone_list"]) <= self.zone_names()
        elif path.endswith("iterate"):
            self.iterate(arguments["iter_count"])
        elif path.endswith("write_case_data"):
            Path(arguments["file_name"]).touch()
            Path(arguments["file_name"].replace(".cas", ".dat")).touch()
        elif path.endswith("report_definitions/compute"):
            return [{arguments["report_defs"][0]: [1e-9, "kg/s"]}]

    def iterate(self, count):
        """Write what Fluent writes: residuals in the log, forces in the report file."""
        history = self.run_dir / "history.out"
        lines = ["  iter  continuity  x-velocity  y-velocity  z-velocity     time/iter"]
        with history.open("a", encoding="utf-8") as file:
            if not self.done:
                file.write(
                    '"history"\n"Iteration" "fx"\n("Iteration" "fx" "fy" "fz" "my")\n'
                )
            for _ in range(count):
                self.done += 1
                residual, forces = self.solution(self.done)
                lines.append(
                    f"  {self.done}" + f"  {residual:.4e}" * 4 + "  0:00:01   99"
                )
                file.write(" ".join(map(str, [self.done, *forces])) + "\n")
        with self.log.open("a", encoding="utf-8") as file:
            file.write("\n".join(lines) + "\n")

    def exit(self):
        self.closed = True
