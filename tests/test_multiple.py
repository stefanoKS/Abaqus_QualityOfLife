"""Two independently fixed seals with synchronized door and body motions."""

import json

import pytest

from integrations.abaqus import deck, results
from packages.engineering import fixture
from packages.engineering.geometry import Builder, example_materials
from packages.engineering.mesh import generate_mesh
from packages.engineering.model import Component, Face, Project, Selection, Source


def compression_section(count=2):
    builder = Builder()
    components, faces, mounts = [], [], []
    for i in range(1, count + 1):
        x = 12 * (i - 1)
        seal, door, body = f"ws{i}", f"door{i}", f"body{i}"
        for key, role in ((seal, "seal"), (door, "moving_panel"), (body, "vehicle_body")):
            components.append(Component(id=key, name=key, role=role))
        ring = [(x, 0, 0), (x + 4, 0, 0), (x + 4, 3, 0), (x, 3, 0)]
        edges = [builder.edge(a, b, seal) for a, b in zip(ring, ring[1:] + ring[:1])]
        mounts.append(edges[0])
        faces.append(
            Face(id=f"face{i}", name=seal, component=seal, loops=[edges], material="base_rubber")
        )
        gap = 0.2 if i % 2 else 0.4
        builder.edge((x - 1, 3 + gap, 0), (x + 5, 3 + gap, 0), door)
        builder.edge((x - 1, -1, 0), (x + 5, -1, 0), body)
    p = Project(
        schema_version=4,
        name="Shared motion",
        source=Source(kind="synthetic", filename="Shared motion"),
        vertices=builder.vertices,
        edges=builder.edges,
        faces=faces,
        components=components,
        selections=[Selection(id="mount", name="Mounts", entities=mounts)],
        materials=example_materials(),
    )
    p.motion.stroke = 0.6
    p.motion.body.stroke = 0.2
    p.motion.body.angle = 90
    p.mesh.size = 0.8
    return p


def test_multiple_parts_and_fixture_ownership(tmp_path):
    project = compression_section()
    mesh = generate_mesh(project)
    fixed = fixture.from_edges(mesh, project.selections[0].entities)
    inp = deck.write_inp(project, mesh, fixed)
    assert inp.count("*Rigid Body,") == 4
    assert inp.count("*Step,") == 2
    assert "ASSEMBLY_WS-1_SEAL_EXTERIOR, ASSEMBLY_WS-2_SEAL_EXTERIOR, SEAL_SELF" in inp
    assert set(mesh["component_instances"].values()) == {
        "WS-1",
        "WS-2",
        "PANEL-1",
        "PANEL-2",
        "BODY-1",
        "BODY-2",
    }
    with pytest.raises(ValueError, match="ws2"):
        deck.write_inp(project, mesh, [n for n in fixed if n.startswith("WS-1:")])
    with pytest.raises(ValueError):
        fixture.normalize([fixed[0].replace("WS-1:", "WS-2:")], mesh)
    results.write_metadata(project, mesh, tmp_path, fixed)
    meta = json.loads((tmp_path / "result-metadata.json").read_text())
    assert all(len(step["references"]) == 2 for step in meta["steps"])
    assert [p["instance"] for p in meta["door_pressure"]["instances"]] == ["PANEL-1", "PANEL-2"]
    nset = meta["door_pressure"]["request"]["nset"]
    assert [line for line in inp.splitlines() if line.startswith(f"*Nset, nset={nset},")] == [
        f"*Nset, nset={nset}, instance=PANEL-{i}" for i in (1, 2)
    ]
    assert inp.count(f"*Contact Output, nset={nset}") == 2
    assert meta["sets"]["regions"]["face2"].startswith("WS-2.")


def test_24_sets_keep_every_fixture_and_panel_reference(tmp_path):
    project = compression_section(24)
    mesh = generate_mesh(project)
    fixed = fixture.from_edges(mesh, project.selections[0].entities)
    expected = {f"WS-{i}" for i in range(1, 25)}
    assert {node.split(":")[0] for node in fixed} == expected
    inp = deck.write_inp(project, mesh, fixed)
    assert inp.count("*Rigid Body,") == 48
    assert inp.count("*Step,") == 2
    results.write_metadata(project, mesh, tmp_path, fixed)
    meta = json.loads((tmp_path / "result-metadata.json").read_text())
    for step, prefix in zip(meta["steps"], ("BODY", "PANEL"), strict=True):
        assert {ref["instance"] for ref in step["references"]} == {
            f"{prefix}-{i}" for i in range(1, 25)
        }
    assert {p["instance"] for p in meta["door_pressure"]["instances"]} == {
        f"PANEL-{i}" for i in range(1, 25)
    }


def test_batch_export_keeps_instance_labels_and_missing_samples_separate():
    import csv
    import io
    from zipfile import ZipFile

    from services.component_exports import export

    components = [
        {"instance": name, "component": name, "alias": name, "role": role}
        for name, role in (
            ("WS-1", "seal"),
            ("WS-2", "seal"),
            ("PANEL-1", "door"),
            ("PANEL-2", "door"),
        )
    ]
    step = {"id": "closing", "name": "Closing", "references": components[2:]}
    # Both physical seals use local node 1. One is missing U, the other moves.
    seals = [
        {
            "name": c["instance"],
            "nodes": [[1, 0, 0], [2, 1, 0], [3, 0, 1]],
            "elements": [{"type": "CPS3", "connectivity": [1, 2, 3]}],
        }
        for c in components[:2]
    ]
    index = {
        "components": components,
        "steps": [step],
        "force_unit": "N/mm",
        "instances": seals,
        "panel_history": {
            c["instance"]: [{"step_id": "closing", "time": 1, "displacement": 1, "force": v}]
            for c, v in zip(components[2:], (2, 3))
        },
    }
    index["panel_history"]["PANEL-1"].append(
        {"step_id": "closing", "time": 2, "displacement": 2, "force": 4}
    )
    frame = {
        "step": "Closing",
        "time": 1,
        "displacements": {"WS-2": [[n, 2, 0] for n in (1, 2, 3)]},
    }
    selected = {c["instance"] for c in components}
    with ZipFile(io.BytesIO(export(index, frame, selected, 2, {}))) as zipfile:
        rows = list(csv.reader(io.StringIO(zipfile.read("forces/closing.csv").decode())))
        assert rows[1][-1] == "5"
        assert rows[2][-2:] == ["", ""]
        assert "deformation/WS-1.svg" not in zipfile.namelist()
        assert "deformation/WS-2.dxf" in zipfile.namelist()
        assert json.loads(zipfile.read("manifest.json"))["missing_deformation"] == ["WS-1"]
        nodes = list(csv.DictReader(io.StringIO(zipfile.read("deformation/WS-2.csv").decode())))
        assert nodes[0]["deformed_X_mm"] == "2"
    with ZipFile(io.BytesIO(export(index, frame, {"PANEL-2"}, 1, {}))) as zipfile:
        assert (
            list(csv.reader(io.StringIO(zipfile.read("forces/closing.csv").decode())))[1][-1] == "3"
        )
        assert "forces/closing-PANEL-1.svg" not in zipfile.namelist()


@pytest.mark.parametrize("include_body", [True, False])
def test_shared_motion_supports_door_only_and_stationary_bodies(tmp_path, include_body):
    project = compression_section()
    project.motion.body.stroke = 0
    if not include_body:
        bodies = {c.id for c in project.components if c.role == "vehicle_body"}
        project.components = [c for c in project.components if c.id not in bodies]
        project.edges = [e for e in project.edges if e.component not in bodies]
    project = Project.model_validate(project.model_dump())
    mesh = generate_mesh(project)
    inp = deck.write_inp(project, mesh)
    results.write_metadata(project, mesh, tmp_path)
    meta = json.loads((tmp_path / "result-metadata.json").read_text())
    assert [s["name"] for s in meta["steps"]] == (
        ["Body seating", "Closing"] if include_body else ["Closing"]
    )
    assert len(meta["steps"][-1]["references"]) == 2
    assert inp.count("*Step,") == (2 if include_body else 1)
    if include_body:
        for i in (1, 2):
            assert inp.count(f"BODY_{i}_RP, 2, 2, 0\n") == 2
    else:
        assert "BODY_" not in inp


@pytest.mark.parametrize("include_body", [False, True])
def test_single_set_export_uses_the_measured_history_for_each_step(include_body):
    import csv
    import io
    from zipfile import ZipFile

    from services.component_exports import export

    geometry = {"nodes": [[1, 0, 1], [2, 4, 1]],
                "elements": [{"type": "R2D2", "connectivity": [1, 2]}]}
    steps = [{"id": "closing", "name": "Closing", "instance": "PANEL-1", "reference_label": 3}]
    if include_body:
        steps.insert(0, {"id": "bodyseating", "name": "Body seating", "instance": "BODY-1", "reference_label": 4})
    index = {
        "mode": "ABAQUS", "force_unit": "N",
        "instances": [dict(geometry, name=step["instance"]) for step in steps],
        "closing": {"instance": "PANEL-1", "panel_name": "Door"},
        "body": {"instance": "BODY-1", "panel_name": "Body"} if include_body else None,
        "steps": steps,
        "history": [
            {"step": s["name"], "time": i + 1, "displacement": 0.1, "force": i + 11}
            for i, s in enumerate(steps)
        ],
    }
    shifts = {s["instance"]: [[1, 0, 0.1], [2, 0, 0.1]] for s in steps}
    frame = {"step": "Closing", "time": len(steps), "displacements": shifts}
    before = json.dumps(index, sort_keys=True)
    with ZipFile(io.BytesIO(export(index, frame, set(shifts), 1, {}))) as archive:
        for i, s in enumerate(steps):
            rows = list(csv.DictReader(io.StringIO(archive.read(f"forces/{s['id']}.csv").decode())))
            assert len(rows) == 1
            assert float(rows[0][s["instance"] + "_N"]) == float(rows[0]["selected_total_N"]) == i + 11
            assert f"deformation/{s['instance']}.dxf" in archive.namelist()
    assert json.dumps(index, sort_keys=True) == before


def test_individual_deformation_image_fits_each_strip_in_a_wide_assembly():
    import io
    from xml.etree import ElementTree
    from zipfile import ZipFile

    from services.component_exports import export

    components, instances, shifts = [], [], {}
    for name, offset in (("WS-1", 0), ("WS-24", 276)):
        components.append({"instance": name, "alias": name, "role": "seal"})
        instances.append({
            "name": name,
            "nodes": [[1, offset, 0], [2, offset + 4, 0], [3, offset, 3]],
            "elements": [{"type": "CPS3", "connectivity": [1, 2, 3]}],
        })
        shifts[name] = [[i, 0, 0.1] for i in (1, 2, 3)]
    index = {"force_unit": "N", "components": components, "instances": instances}
    frame = {"step": "Closing", "time": 1, "displacements": shifts}

    def widths(archive, name):
        root = ElementTree.fromstring(archive.read(f"deformation/{name}.svg"))
        spans = []
        for polygon in root.findall(".//{http://www.w3.org/2000/svg}polygon"):
            xs = [float(point.split(",")[0]) for point in polygon.attrib["points"].split()]
            spans.append(max(xs) - min(xs))
        return spans

    with ZipFile(io.BytesIO(export(index, frame, set(shifts), 1, {}))) as archive:
        assert widths(archive, "WS-1") == widths(archive, "WS-24")
        assert widths(archive, "WS-24")[0] > 400
        assert len(widths(archive, "assembly")) == 2
        assert max(widths(archive, "assembly")) < 20
