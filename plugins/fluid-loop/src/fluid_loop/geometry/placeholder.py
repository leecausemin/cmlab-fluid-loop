"""Stand-in geometry for testing the loop. It does not create a CAD model."""

import json

READY = True


def build(variables, run_dir):
    path = run_dir / "placeholder-geometry.json"
    path.write_text(json.dumps(variables, indent=2), encoding="utf-8")
    return {
        "files": [path.name],
        "volume_mm3": None,
        "warnings": ["Placeholder only: no CAD model was built."],
        "synthetic": True,
    }
