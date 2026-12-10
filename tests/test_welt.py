"""License-free station, fixture, deck and result checks for the 3D Welt case."""

import json
import math

import pytest

from integrations.abaqus import deck
from integrations.abaqus.extract_odb import welt_measurements
from integrations.abaqus.welt import fixture_labels
from packages.engineering import generate_mesh, mesh_compat
from packages.engineering.geometry import synthetic
from packages.engineering.model import Extrusion, Project
from packages.engineering.welt import position, stations


def seal():
    p = synthetic()
    p.components = [c for c in p.components if c.role == "seal"]
    p.edges = [e for e in p.edges if e.component == p.components[0].id]
    p.dimension, p.formulation = "3D", "welt_followability"
    p.extrusion = Extrusion(length=30, radius=10, tangent_angle=30, subdivisions=9)
    return Project.model_validate(p.model_dump())


@pytest.mark.parametrize("angle", [0.0, 37.4, 90.0, 135.0, 180.0])
def test_developed_length_and_tangent(angle):
    spec = Extrusion(length=100, radius=40, tangent_angle=angle)
    points = stations(spec)
    turn = math.radians(90 - angle)
    arc = abs(turn) * spec.radius
    assert points[0] == 0 and points[-1] == pytest.approx(100)
    assert any(math.isclose(s, arc, abs_tol=1e-10) for s in points)
    for fraction in (0.0, 0.4, 1.0):
        for s in (0.01, arc / 2 if arc else 25.0, 99.9):
            a, b = position(spec, s, fraction), position(spec, s + 1e-5, fraction)
            assert math.dist(a, b) / 1e-5 == pytest.approx(1, abs=1e-7)
    a, b = position(spec, 99), position(spec, 100)
    assert b[0] - a[0] == pytest.approx(math.cos(math.radians(angle)), abs=1e-10)
    assert b[2] - a[2] == pytest.approx(-math.sin(math.radians(angle)), abs=1e-10)


def test_guide_on_base_extrusion_and_mesh_identity():
    p = seal()
    mesh = generate_mesh(p)
    w = mesh["welt"]
    coords = {n["id"]: n["xyz"] for n in mesh["nodes"]}
    assert set(w["guide"]) < set(w["base"])
    assert all(abs(coords[n][1]) < 1e-7 for n in w["base"])
    assert len(w["stations"]) == len(w["guide"])
    for s, n in zip(w["stations"], w["guide"]):
        assert coords[n] == pytest.approx([0, 0, -s], abs=1e-7)
    for e in mesh["elements"]:
        a, b, c = [coords[n] for n in e["nodes"][:3]]
        assert (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]) > 0
        assert coords[e["nodes"][-1]][2] > a[2]
    p.analysis.outputs = ["U", "RF"]  # A previously saved Welt model.
    inp = deck.write_inp(p, mesh, fixture_labels(mesh))
    assert "*Element Output, position=INTEGRATION POINTS\nS\n" in inp
    assert "*Static" in inp and "BASE, 2, 2" in inp and "PANEL_RP" not in inp
    assert "XY_SYMM, ZSYMM" in inp and "ENCASTRE" not in inp
    assert "GUIDE_0, 1, 1" in inp and "GUIDE_0, 3, 3" not in inp
    assert set(w["section_nodes"]) == {i for i, xyz in coords.items() if xyz[2] == 0}
    assert all(
        f"GUIDE_{i}, 1, 1" in inp and f"GUIDE_{i}, 3, 3" in inp
        for i in range(1, len(w["guide"]))
    )
    with pytest.raises(ValueError, match="constraint"):
        deck.write_inp(p, mesh, [])
    before = mesh_compat(p)
    p.extrusion.radius += 1
    assert before != mesh_compat(p)
    p.extrusion.length = 1
    with pytest.raises(ValueError, match="developed length"):
        generate_mesh(p)


def test_welt_measurements_preserve_missing_nodes():
    w = dict(
        stations=[0, 1],
        stride=2,
        section_nodes=[1, 2],
        guide=[1, 3],
        target=[[0, 0, 0], [1, 0, 0]],
    )
    coords = {1: [0, 0, 0], 2: [0, 3, 0], 3: [0, 0, -1], 4: [0, 3, -1]}
    rows = welt_measurements(
        w, coords, {"WS-1": [[1, 0, 0, 0], [2, 0, -0.2, 0], [3, 1, 0, 1]]}
    )
    assert rows[0][7:] == pytest.approx([0, 2.8, 2.8])
    assert rows[1][4:] == [1, 0, 0, 0, None, None]


def test_peak_y_follows_the_highest_node_each_frame_and_station(tmp_path):
    from services.welt_exports import legacy_peak_measurements

    welt = dict(stations=[0, 2], stride=3, section_nodes=[1, 2, 3], guide=[1, 4],
                target=[[0, 0, 0], [0, 0, -2]])
    coords = {n: [n % 3, y, -z] for z, first in [(0, 1), (2, 4)]
              for n, y in enumerate([-2, 1, 3], first)}
    index = {"instances": [{"name": "WS-1", "nodes": [[n, *xyz] for n, xyz in coords.items()]}],
             "welt": {"measurements": []}, "frames": []}
    current = []
    for i, u2 in enumerate([[0] * 6, [0, 5, -2, -8, -5, -5], [0, 0, 0, 0, None, 0]]):
        shifts = {"WS-1": [[n, 0, u, 0] for n, u in enumerate(u2, 1) if u is not None]}
        rows = welt_measurements(welt, coords, shifts)
        current.append({"time": i, "rows": rows})
        index["welt"]["measurements"].append({"time": i, "rows": [r[:9] for r in rows]})
        filename = f"frame-{i:05d}.json"
        index["frames"].append({"file": filename})
        (tmp_path / filename).write_text(json.dumps({"displacements": shifts}))
    assert [[r[-1] for r in entry["rows"]] for entry in current] == [[3, 3], [6, -2], [3, None]]
    assert current[1]["rows"][0][-2] == 8  # span and absolute peak differ
    assert legacy_peak_measurements(tmp_path, index) == {
        "reference_peak_y": 3, "measurements": current,
    }


def test_welt_import_mesh_and_deck_use_the_derived_base(tmp_path, monkeypatch):
    import ezdxf
    from fastapi.testclient import TestClient
    from services.api.main import app
    from support import prepare_mesh, prepare_deck, run_worker

    monkeypatch.setenv("SEAL_DATA", str(tmp_path / "data"))
    path = tmp_path / "profile.dxf"
    drawing = ezdxf.new()
    drawing.units = 4
    corners = [(-3, 0), (3, 0), (3, 2), (-3, 2)]
    for a, b in zip(corners, corners[1:] + corners[:1]):
        drawing.modelspace().add_line(a, b)
    drawing.saveas(path)

    with TestClient(app, base_url="http://127.0.0.1") as api:
        revision = (
            api.post(
                "/api/projects",
                json={"name": "Test", "simulation": "welt_followability"},
            )
            .raise_for_status()
            .json()
        )
        imported = (
            api.post(
                f"/api/projects/{revision['project']}/drawing",
                data={"base": revision["id"]},
                files={"file": (path.name, path.read_bytes())},
            )
            .raise_for_status()
            .json()
        )
        run_worker()
        revision = (
            api.get(f"/api/jobs/{imported['id']}/imported").raise_for_status().json()
        )
        setup = revision["setup"]
        assert setup["components"][0]["role"] == "seal"
        assert setup["analysis"]["template"] == "static_welt_followability"
        material = seal().materials[0].model_dump(mode="json")
        setup["materials"] = [material]
        for face in setup["faces"]:
            face["material"] = material["id"]
        setup["extrusion"].update(length=20, radius=8, subdivisions=10)
        revision = (
            api.put(
                f"/api/projects/{revision['project']}",
                json={"base": revision["id"], "setup": setup},
            )
            .raise_for_status()
            .json()
        )
        mesh = prepare_mesh(api, revision)
        assert mesh["fixture"]["count"] > 10
        assert api.put(
            f"/api/meshes/{mesh['id']}/fixture", json={"labels": []}
        ).is_client_error
        job = prepare_deck(api, revision, mesh["id"])
        # A historical prepared deck can be reopened and re-prepared with the same mesh.
        # Its old boundary conditions must not silently be used on a new submission.
        import json
        from uuid import uuid4
        from services import store
        from integrations.abaqus import launcher

        metadata_path = store.job_dir(job["id"]) / "result-metadata.json"
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        assert "S" in metadata["requested"]
        metadata["requested"].remove("S")
        metadata_path.write_text(json.dumps(metadata), encoding="utf-8")
        info = api.get(f"/api/revisions/{revision['id']}/readiness").raise_for_status().json()
        assert info["can_prepare"] and not info["can_submit"]
        assert "deck.welt_stress" in {finding["code"] for finding in info["submit_issues"]}
        assert metadata["sets"].pop("xy_symmetry") == "XY_SYMM"
        metadata_path.write_text(json.dumps(metadata), encoding="utf-8")
        info = api.get(f"/api/revisions/{revision['id']}/readiness").raise_for_status().json()
        assert info["can_prepare"] and not info["can_submit"]
        assert "deck.welt_symmetry" in {finding["code"] for finding in info["submit_issues"]}
        monkeypatch.setattr(launcher, "configured_launcher", lambda: "test")
        attempted = api.post("/api/runs", json={
            "revision": revision["id"], "deck": job["id"], "name": "Stale symmetry deck",
            "mode": "ABAQUS", "token": str(uuid4()), "cpus": 1,
        })
        assert attempted.status_code == 409 and "symmetry" in attempted.text


@pytest.mark.parametrize("angle", [0, 37.40914, 90, 135, 180])
def test_axial_maximum_applies_separately_on_arc_and_tangent(angle):
    spec = Extrusion(length=100, radius=40, tangent_angle=angle, axial_size=2.8)
    values = stations(spec)
    assert max(b-a for a,b in zip(values, values[1:])) <= 2.8 + 1e-10
    assert values[-1] == pytest.approx(100)
    assert any(abs(s - 40*abs(math.radians(90-angle))) < 1e-10 for s in values)
    spec.subdivisions = 100
    assert values == stations(spec)


def test_legacy_welt_mesh_identity_and_axial_size_mode():
    from packages.engineering.identity import mesh_inputs
    spec = seal()
    assert "axial_size" not in mesh_inputs(spec)["sweep"]
    spec.extrusion.axial_size = 2
    first = mesh_compat(spec)
    spec.extrusion.subdivisions += 1
    assert mesh_compat(spec) == first
    spec.extrusion.axial_size = 3
    assert mesh_compat(spec) != first
    spec.extrusion.length = 100000
    spec.extrusion.axial_size = 0.01
    with pytest.raises(ValueError, match="mesh budget"):
        stations(spec.extrusion)
