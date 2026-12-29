"""Check how installed CAD programs are found, with empty stand-in files."""

import pytest

from fluid_loop import cad_programs


@pytest.fixture
def computer(tmp_path, monkeypatch):
    monkeypatch.setenv("ProgramFiles", str(tmp_path / "programs"))
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "local"))

    def install(path):
        file = tmp_path / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.touch()

    return install


INVENTOR = "programs/Autodesk/Inventor {}/Bin/"
SERVER = "AutodeskAssistant/InvMcpStdio.exe"


def test_finds_nothing_on_a_computer_without_cad(computer):
    assert cad_programs.find() == []


def test_uses_the_newest_inventor_that_can_be_connected(computer):
    for year in (2026, 2027, 2028):
        computer(INVENTOR.format(year) + "Inventor.exe")
    computer(INVENTOR.format(2027) + SERVER)
    [inventor] = cad_programs.find()
    assert inventor["program"] == "Inventor 2027"
    assert inventor["command"][0].endswith("InvMcpStdio.exe")


def test_says_what_is_missing(computer):
    computer(INVENTOR.format(2025) + "Inventor.exe")
    computer("programs/Autodesk/AutoCAD 2026/acad.exe")
    inventor, autocad = cad_programs.find()
    assert inventor["command"] is None and "2027.2" in inventor["problem"]
    assert autocad["command"] is None and "dwg-mcp" in autocad["problem"]


def test_autocad_keeps_the_free_form_code_tool_off(computer):
    computer("programs/Autodesk/AutoCAD 2026/acad.exe")
    computer("local/Bimwright/dwg-mcp/server/current/dwg-mcp.exe")
    [autocad] = cad_programs.find()
    assert autocad["command"][1:] == ["--disable-send-code"]
