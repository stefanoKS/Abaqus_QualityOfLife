"""Holding-force step semantics, wall edits, and signed force reporting."""
import json
import math
import pytest
from packages.engineering.geometry import Builder, example_materials
from packages.engineering.model import Component, Face, Project, Selection, Source
from packages.engineering.holding import with_walls, validate_setup
from packages.engineering.mesh import generate_mesh
from packages.engineering import fixture
from integrations.abaqus import deck, holding, results
from integrations.abaqus.interchange import align_histories, result_header


def section():
    b = Builder()
    ring = [(0, 0, 0), (4, 0, 0), (4, 3, 0), (0, 3, 0)]
    edges = [b.edge(a, z, "ws") for a, z in zip(ring, ring[1:] + ring[:1])]
    b.edge((-0.5, 3.2, 0), (4.5, 3.2, 0), "panel")
    p = Project(schema_version=4, name="Synthetic holding", source=Source(kind="synthetic", filename="Synthetic holding"),
                vertices=b.vertices, edges=b.edges,
                components=[Component(id="ws", name="Weatherstrip", role="seal"), Component(id="panel", name="Panel", role="moving_panel")],
                faces=[Face(id="rubber", name="Rubber", component="ws", loops=[edges], material="base_rubber")],
                selections=[Selection(id="mount", name="Temporary restraint", entities=[edges[0]])], materials=example_materials())
    p.analysis.mode = "holding_force"
    p.motion.angle, p.motion.stroke = -90, 0.5
    p.analysis.holding.withdrawal_stroke = 0.5
    p.mesh.size = 1
    return with_walls(p, [((-1, -1), (-1, 3)), ((5, -1), (5, 3))])


def test_wall_edits_keep_source_geometry_and_invalidate_mesh():
    from packages.engineering.identity import mesh_compat
    p = section()
    prior = p.model_dump()
    moved = with_walls(p, [((-2, -1), (-2, 3)), ((5, -1), (5, 3))])
    assert p.model_dump() == prior
    assert moved.source == p.source and moved.faces == p.faces
    assert [e for e in moved.edges if e.component == "ws"] == [e for e in p.edges if e.component == "ws"]
    assert len(moved.components) == 4
    assert Project.model_validate(moved.model_dump()).is_holding
    assert mesh_compat(p) != mesh_compat(moved)


@pytest.mark.parametrize("walls", [
    [((0, 0), (0, 0)), ((5, -1), (5, 3))],
    [((2, -1), (2, 4)), ((5, -1), (5, 3))],
    [((-1, -1), (-1, 4)), ((-2, 1), (0, 1))],
    [((-1, 3.2), (1, 3.2)), ((5, -1), (5, 3))],
])
def test_invalid_walls_rejected(walls):
    with pytest.raises(ValueError):
        with_walls(section(), walls)


def test_step_restraint_release_and_reference_history(tmp_path):
    p = section()
    mesh = generate_mesh(p)
    fixed = fixture.from_edges(mesh, p.selections[0].entities)
    text = deck.write_inp(p, mesh, fixed)
    initial, insertion, withdrawal = text.split("*Step,")
    assert "name=Insertion" in insertion and "name=Withdrawal" in withdrawal
    assert "WSFIX, 1, 2" in insertion and "WSFIX" not in withdrawal
    assert "PANEL_1_RP, 1, 1, 0.5" in insertion
    assert "PANEL_1_RP, 1, 1, 0" in withdrawal
    for phase in (insertion, withdrawal):
        assert "0.0001, 1, 1e-13, 0.001" in phase
        assert "*Boundary, op=NEW" in phase
        assert "PANEL_1_RP, 2, 2" not in phase
        assert "PANEL_1_RP, 6, 6" in phase
        assert "BODY_1_RP, 1, 2" in phase and "BODY_2_RP, 1, 2" in phase
        assert "global=YES" in phase and "U1, U2, RF1, RF2" in phase
        assert "ALLIE, ALLKE" in phase
    p.analysis.holding.transverse = "guided"
    assert deck.write_inp(p, mesh, fixed).count("PANEL_1_RP, 2, 2") == 2
    results.write_metadata(p, mesh, tmp_path, fixed)
    meta = json.loads((tmp_path / "result-metadata.json").read_text())
    assert [s["id"] for s in meta["steps"]] == ["insertion", "withdrawal"]
    assert meta["fixture"]["active_steps"] == ["Insertion"]
    assert result_header(meta, "ABAQUS", [])["analysis_mode"] == "holding_force"
    assert len(mesh["component_instances"]) == 4


def test_signed_withdrawal_history_uses_step_origin_and_width():
    p = section()
    mesh = generate_mesh(p)
    meta = holding.metadata(p, mesh)
    step = meta["steps"][1]
    series = {"U1": [(0, 0), (1, 0)], "U2": [(0, -0.5), (1, 0)],
              "RF1": [(0, 0), (1, 0)], "RF2": [(0, 0), (1, 2)]}
    rows = align_histories(series, meta, 1, step="Withdrawal", motion=step)
    assert rows[-1]["displacement"] == pytest.approx(0.5)
    assert rows[-1]["force"] == pytest.approx(200)
    assert rows[-1]["rf2"] == 2
    assert rows[-1]["step_id"] == "withdrawal"


def test_missing_wall_and_nonpositive_insertion_block():
    p = section()
    p.motion.stroke = 0
    with pytest.raises(ValueError, match="positive"):
        validate_setup(p)
    p.motion.stroke = 1
    p.components.pop()
    with pytest.raises(ValueError, match="two retaining"):
        validate_setup(p)


def test_metal_region_keeps_a_conforming_bond():
    from packages.engineering.partition import commit
    from packages.engineering.model import Material
    p, _ = commit(section(), "rubber", [((2, -1), (2, 4))], seed="holding-bond")
    metal = Material(id="metal", name="Synthetic metal", model="linear_elastic", color="#999999",
                     young=206000, poisson=0.3, density=7.65e-9)
    p.materials.append(metal)
    p.faces[1].material = metal.id
    mesh = generate_mesh(p)
    groups = [{n for e in mesh["elements"] if e["entity"] == f.id for n in e["nodes"]} for f in p.faces]
    assert len(groups[0] & groups[1]) >= 2
    text = deck.write_inp(p, mesh)
    assert text.count("*Solid Section") == 2
    assert "206000" in text
    assert "*Tie" not in text


def test_wall_endpoint_api_checks_owner_stale_base_and_readiness(monkeypatch, tmp_path):
    from fastapi.testclient import TestClient
    from services.api.main import app
    from services import store
    monkeypatch.setenv("SEAL_DATA", str(tmp_path / "data"))
    with TestClient(app, base_url="http://127.0.0.1") as client:
        original = store.save(section().model_dump(mode="json"))
        other = store.save(section().model_dump(mode="json"))
        endpoint = "/api/projects/" + original["project"] + "/holding-walls"
        walls = [((-2, -1), (-2, 3)), ((5, -1), (5, 3))]
        assert client.post(endpoint, json={"base": other["id"], "strokes": walls}).status_code == 409
        saved = client.post(endpoint, json={"base": original["id"], "strokes": walls})
        assert saved.status_code == 200, saved.text
        assert client.post(endpoint, json={"base": original["id"], "strokes": walls}).status_code == 409
        assert store.revision(original["id"])["setup"] == original["setup"]
        ready = client.get("/api/revisions/" + saved.json()["id"] + "/readiness").json()
        assert ready["steps"]["mode"] == "holding_force"


def test_reopened_wall_collision_is_blocked_by_readiness_and_writer(monkeypatch, tmp_path):
    from services import store, readiness
    p = section()
    mesh = generate_mesh(p)
    # Editing or opening saved CAD must get the same protection as wall drawing.
    for v in p.vertices:
        if v.id.startswith("holding-wall-1"):
            v.xyz = (-0.25, 3.0 if v.id.endswith("a") else 4.0, 0)
    with pytest.raises(ValueError, match="must not intersect"):
        validate_setup(p)
    with pytest.raises(ValueError, match="must not intersect"):
        deck.write_inp(p, mesh)
    monkeypatch.setenv("SEAL_DATA", str(tmp_path))
    store.initialize()
    rev = store.save(p.model_dump(mode="json"))
    doc = readiness.evaluate(rev["id"])
    assert not doc["can_prepare"]
    assert "holding.wall_collision" in [i["code"] for i in doc["findings"]]


@pytest.mark.parametrize("angle", [-90, 30])
def test_continuous_guided_sweep_checks_insertion_and_overwithdrawal(angle):
    from packages.engineering.holding import wall_path_issues
    p = section()
    # A wall wholly below the initial panel intersects only the middle of the
    # swept path; no sampled-endpoint-only check can find this.
    p = with_walls(p, [((-0.25, 3.05), (-0.25, 3.15)), ((5, -1), (5, 3))])
    for v in p.vertices:
        x, y, z = v.xyz
        theta = math.radians(angle + 90)
        v.xyz = [x * math.cos(theta) - y * math.sin(theta), x * math.sin(theta) + y * math.cos(theta), z]
    p.motion.angle = angle
    assert wall_path_issues(p)[0]["severity"] == "warning"
    validate_setup(p)  # free transverse motion remains possible, not guaranteed
    p.analysis.holding.transverse = "guided"
    with pytest.raises(ValueError, match="guided"):
        validate_setup(p)
    # Move in the opposite direction initially: collision occurs only after
    # withdrawal passes the initial position.
    p.motion.angle = angle + 180
    p.motion.stroke = 0.1
    p.analysis.holding.withdrawal_stroke = 0.6
    with pytest.raises(ValueError, match="guided"):
        validate_setup(p)
