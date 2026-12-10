import json
import math

import pytest
from test_welt import seal

from integrations.abaqus import deck
from integrations.abaqus.extract_odb import otr_measurements
from integrations.abaqus.results import write_metadata
from integrations.abaqus.welt import deck_issue, fixture_labels
from packages.engineering import generate_mesh, mesh_compat, otr
from packages.engineering.geometry import display
from packages.engineering.model import Extrusion, OtrPanel, Project


def test_otr_sweep_panel_and_free_overhang(tmp_path):
    p = seal()
    p.formulation = "otr_followability"
    p.extrusion = Extrusion(
        length=15,
        radius=8,
        tangent_angle=60,
        axial_size=2,
        otr=OtrPanel(guide_length=12, floor_width=30, wall_offset=12, wall_height=15),
    )
    p = Project.model_validate(p.model_dump())
    mesh = generate_mesh(p)
    data = mesh["otr"]
    assert data["stations"][-1] == 15 and 12 in data["stations"]
    coords = {n["id"]: n["xyz"] for n in mesh["nodes"]}
    assert max(coords[n][2] for n in data["base"]) == 12
    assert all(
        coords[e["nodes"][0]][2] < coords[e["nodes"][-1]][2] for e in mesh["elements"]
    )
    inp = deck.write_inp(p, mesh, fixture_labels(mesh))
    assert "type=R3D4" in inp and "name=Seating" in inp and "name=Followability" in inp
    assert inp.count("XY_SYMM, ZSYMM") == 2

    def node_set(name):
        block = inp.split(f"*Nset, nset={name}, instance=WS-1\n")[1].split("*", 1)[0]
        return {int(n) for line in block.splitlines() for n in line.split(",")}

    root = node_set("XY_SYMM")
    assert root == {n for n, xyz in coords.items() if xyz[2] == 0}
    assert node_set("BOND_AXIAL") == set(data["base"]) - root
    assert all(f"WS-1.{n}, 3, 3" not in inp for n in root)
    write_metadata(p, mesh, tmp_path)
    path = tmp_path / "result-metadata.json"
    metadata = json.loads(path.read_text(encoding="utf-8"))
    assert deck_issue(tmp_path, p.formulation) is None
    del metadata["sets"]["xy_symmetry"]
    path.write_text(json.dumps(metadata))
    assert deck_issue(tmp_path, p.formulation) == "deck.otr_symmetry"
    first = mesh_compat(p)
    pts, _ = otr.panel_mesh(p.extrusion)
    for change in ["wall_angle", "wall_height"]:
        original = getattr(p.extrusion.otr, change)
        setattr(p.extrusion.otr, change, original + 2)
        other, _ = otr.panel_mesh(p.extrusion)
        assert other[2] != pts[2] and other[1] == pts[1]
        assert first != mesh_compat(p)
        setattr(p.extrusion.otr, change, original)
    for change in ["radius", "tangent_angle"]:
        original = getattr(p.extrusion, change)
        setattr(p.extrusion, change, original + 2)
        assert otr.panel_mesh(p.extrusion)[0][-1] != pts[-1]
        assert first != mesh_compat(p)
        setattr(p.extrusion, change, original)


def test_otr_reference_and_station_output():
    spec = Extrusion(length=100, radius=30, tangent_angle=42.210105, otr=OtrPanel())
    assert otr.position(spec, spec.otr.guide_length) == pytest.approx(
        [0, -50.558952, 59.151315], abs=1e-5
    )
    assert otr.panel_section(spec.otr)[1] == pytest.approx([10.5, 2.5], abs=1e-7)
    for angle in [0, 45, 90, 135, 180]:
        spec.tangent_angle = angle
        for front in [0, 12, 80]:
            assert math.dist(
                otr.position(spec, 35, front=front),
                otr.position(spec, 35.001, front=front),
            ) == pytest.approx(0.001, abs=1e-8)
    info = {
        "base_tilt": 0,
        "wall_offset": 3,
        "wall_angle": 90,
        "wall_height": 5,
        "stations": [0, 1],
        "target": [[0, 0, 0]],
        "section_angles": [0, 0],
        "stride": 1,
        "section_nodes": [1],
    }
    rows = otr_measurements(info, {1: [1, 2, 0]}, {"WS-1": [[1, 0, 1, 0]]})
    assert rows[0] == pytest.approx([0, 3, 2])
    assert rows[1] == [1, None, None]
    assert otr_measurements(info, {}, {}) == [[0, None, None], [1, None, None]]


def test_wall_only_seating_and_start_preview():
    p = seal()
    p.formulation = "otr_followability"
    panel = OtrPanel(
        guide_length=12,
        floor_width=25,
        base_tilt=0,
        wall_offset=9.5,
        wall_angle=70,
        wall_height=10,
        wall_start_angle=30,
    )
    p.extrusion = Extrusion(
        length=14, radius=8, tangent_angle=90, axial_size=2, otr=panel
    )
    points, faces = otr.panel_mesh(p.extrusion)
    panel.wall_start_distance = 0
    with pytest.raises(ValueError, match="starting position overlaps"):
        otr.seating_offset(p, 0, points, faces)
    panel.wall_start_distance = None
    auto = otr.seating_offset(p, 0, points, faces)
    assert auto[0] > 0 and auto[1] == pytest.approx(-math.sqrt(3) * auto[0])
    panel.wall_start_distance = 12
    delta = [6, -6 * math.sqrt(3), 0]
    mesh = generate_mesh(p)
    assert mesh["otr"]["wall_start_offset"] == pytest.approx(delta[:2])
    nominal = {s["entity"]: s for s in display(p)["primitives"]}
    initial = {s["entity"]: s for s in display(p, wall_start=True)["primitives"]}
    for entity in nominal:
        if entity == "otr-wall":
            for before, after in zip(
                initial[entity]["points"], nominal[entity]["points"], strict=True
            ):
                assert [a - b for a, b in zip(before, after)] == pytest.approx(delta)
        else:
            assert initial[entity]["points"] == nominal[entity]["points"]
    inp = deck.write_inp(p, mesh, fixture_labels(mesh))
    seating, follow = inp.split("*Step, name=Seating")[1].split(
        "*Step, name=Followability"
    )
    for step in (seating, follow):
        assert "FLOOR-1.RP, 1, 6, 0." in step
        assert "WALL-1.RP, 1, 1, -6" in step
        assert f"WALL-1.RP, 2, 2, {-delta[1]:.12g}" in step
    assert "BOND, 1, 2, 0." in seating and "BOND_AXIAL, 3, 3, 0." in seating
    p.extrusion.tangent_angle = 120
    with pytest.raises(ValueError, match="fixed floor"):
        otr.seating_offset(p, 0, *otr.panel_mesh(p.extrusion))


def test_otr_retrace_requires_containment():
    def line(h, a, b):
        return {"type": "LINE", "handle": h, "layer": "seal", "start": a, "end": b}

    entities = [
        line("whole", [0, 0, 0], [5, 0, 0]),
        line("subset", [5, 0, 0], [2, 0, 0]),
        line("spur", [5, 0, 0], [2, 0.1, 0]),
        line("adjacent", [5, 0, 0], [6, 0, 0]),
    ]
    inventory, removed = otr.review_retraces({"entities": entities})
    assert removed == ["subset"] and len(inventory["entities"]) == 3
    assert len(entities) == 4
