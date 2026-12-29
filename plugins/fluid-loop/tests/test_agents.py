"""Check that agents are registered without losing the user's changes."""

from fluid_loop import agents

NAMES = {"analyst", "cad", "cfd-setup", "executor", "idea"}


def test_registers_all_agents_once(tmp_path):
    target = tmp_path / "agents"
    assert set(agents.pending(target)) == NAMES
    assert set(agents.register(target)) == NAMES
    assert len(list(target.glob("fluid-loop-*.toml"))) == 5
    assert agents.pending(target) == {}
    assert agents.register(target) == {}


def test_keeps_a_changed_file_and_other_agents(tmp_path):
    agents.register(tmp_path)
    changed = tmp_path / "fluid-loop-cad.toml"
    changed.write_text("mine")
    other = tmp_path / "other.toml"
    other.write_text("other")
    assert agents.register(tmp_path) == {"cad": "different"}
    assert (tmp_path / "fluid-loop-cad.toml.bak").read_text() == "mine"
    assert changed.read_text() != "mine"
    assert other.read_text() == "other"
