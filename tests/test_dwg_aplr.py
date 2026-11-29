"""Native APLR door geometry and reflected-OCS regressions.

The original proprietary drawing is only read when it exists locally; it is never
copied into the repository. The synthetic cases use the same inventory contract as
``integrations/dwg/bin/dwg-inventory.exe`` and are redistributable.
"""

import math
from pathlib import Path
import subprocess

import pytest

from integrations import dwg
from packages.engineering.dwg import import_inventory
from packages.engineering.geometry import sample_edges

ROOT = Path(__file__).resolve().parents[1]
APLR = ROOT / "examples" / "APLR.dwg"
APLR_BACKUP = ROOT / "examples" / "APLR.bak"
EDITED_SHA256 = "d4f4d58e7ef8982b7ff35830dfae8fb6e07c922aa8921373f8af4c0307f20169"
ARCHIVED_SHA256 = "18ef6c7a12f558dd882ddeba21f2e0e25a1ddea03465ce2ca50d43f1e97434fa"


def resolve_fixture(prefix):
    """The local file whose bytes have ``prefix``; the filename is not identity."""
    from hashlib import sha256

    for candidate in (APLR, APLR_BACKUP):
        if candidate.is_file() and sha256(candidate.read_bytes()).hexdigest().startswith(prefix):
            return candidate
    return None


EDITED = resolve_fixture(EDITED_SHA256[:8])
ARCHIVED = resolve_fixture(ARCHIVED_SHA256[:8])

# Native properties measured directly from ACadSharp on the original bytes.
NEGATIVE_NORMAL_ARCS = {"FA", "FC", "FE", "FF", "101"}


def inventory(entities, warnings=None):
    return {
        "reader": {"name": "ACadSharp", "version": "3.8.35", "license": "MIT"},
        "source": {
            "path": "synthetic.dwg",
            "bytes": 4096,
            "sha256": "0" * 64,
            "version": "AC1032",
            "insUnits": 4,
            "insUnitsName": "Millimeters",
        },
        "counts": {},
        "unknown": {},
        "unknownHandles": [],
        "layers": [],
        "blocks": [],
        "entities": entities,
        "warnings": warnings or [],
    }


def wcs_arc(handle, center, radius, start_angle, sweep, normal):
    """An ARC entity as the native helper now serializes it (WCS).

    ``start_angle`` and ``sweep`` are already WCS quantities; a reflected source
    plane produces a negative sweep.
    """
    cx, cy = center
    end_angle = start_angle + sweep
    start = [cx + radius * math.cos(start_angle), cy + radius * math.sin(start_angle), 0.0]
    end = [cx + radius * math.cos(end_angle), cy + radius * math.sin(end_angle), 0.0]
    mid_angle = start_angle + sweep / 2.0
    mid = [cx + radius * math.cos(mid_angle), cy + radius * math.sin(mid_angle), 0.0]
    return {
        "handle": handle,
        "type": "ARC",
        "layer": "0",
        "center": [cx, cy, 0.0],
        "radius": radius,
        "start": start,
        "end": end,
        "mid": mid,
        "sweep": sweep,
        "normal": list(normal),
        "startAngle": start_angle,
        "endAngle": end_angle,
    }


def line(handle, start, end):
    return {
        "handle": handle,
        "type": "LINE",
        "layer": "0",
        "start": [start[0], start[1], 0.0],
        "end": [end[0], end[1], 0.0],
    }


def degree_one(project, component):
    counts = {}
    for edge in project.edges:
        if edge.component == component:
            for vertex in (edge.start, edge.end):
                counts[vertex] = counts.get(vertex, 0) + 1
    vertices = {vertex.id: vertex.xyz for vertex in project.vertices}
    return [
        vertices[vertex]
        for vertex, degree in counts.items()
        if degree == 1
    ]


def assert_endpoints(actual, expected, tolerance=1e-6):
    assert len(actual) == len(expected)
    for point in expected:
        assert min(math.dist(tuple(item), point) for item in actual) <= tolerance, (point, actual)


def test_reflected_normals_join_as_one_open_profile_and_preserve_the_midpoint():
    # Two quarter arcs meet at (0, 2): the left one has a -Z extrusion and must be
    # traversed clockwise in WCS, the right one is a plain +Z arc. A line extends
    # the right end; the left end is deliberately separated from the next line by
    # a real 0.01 mm gap, which must stay a gap.
    left = wcs_arc("A1", (0.0, 0.0), 2.0, math.pi, -math.pi / 2, (0.0, 0.0, -1.0))
    right = wcs_arc("A2", (0.0, 0.0), 2.0, 0.0, math.pi / 2, (0.0, 0.0, 1.0))
    entities = [
        left,
        right,
        line("L1", (2.0, 0.0), (4.0, 0.0)),
        # starts 0.01 mm away from the reflected arc's free end at (-2, 0)
        line("L2", (-2.0, 0.01), (-4.0, 0.01)),
    ]
    project, report = import_inventory(inventory(entities), "Mixed normals")
    assert report["openChains"] == 2, report
    assert report["regions"] == 0 and report["cavities"] == 0
    by_handle = {}
    vertices = {vertex.id: vertex.xyz for vertex in project.vertices}
    for edge in project.edges:
        by_handle.setdefault(edge.source_handle, []).append(
            (vertices[edge.start], vertices[edge.end], edge.center, edge.sweep)
        )
    # The reflected quarter is canonicalized as a CCW sub-arc with its true WCS
    # midpoint at (-sqrt(2), sqrt(2)) and endpoints (-2, 0) and (0, 2).
    points = {point for start, end, _center, _sweep in by_handle["A1"] for point in (start, end)}
    assert any(math.dist(point, (-2.0, 0.0, 0.0)) < 1e-9 for point in points)
    assert any(math.dist(point, (0.0, 2.0, 0.0)) < 1e-9 for point in points)
    assert all(abs(edge[3] - math.pi / 2) < 1e-9 for edge in by_handle["A1"])
    samples = sample_edges(project)
    reflected_points = [
        point for edge in project.edges if edge.source_handle == "A1" for point in samples[edge.id]
    ]
    assert min(
        math.dist(point, (-math.sqrt(2.0), math.sqrt(2.0), 0.0)) for point in reflected_points
    ) < 0.1  # fixed 4-degree tessellation may not land exactly on the 135-degree midpoint
    # The deliberate gap is not snapped: the two components keep distinct ends.
    assert (-2.0, 0.01, 0.0) in {tuple(round(v, 9) for v in edge[0]) for edge in by_handle["L2"]}


def test_nonplanar_extrusion_is_a_typed_skip():
    entity = {
        "handle": "T1",
        "type": "ARC",
        "layer": "0",
        "transformError": "unsupported-nonplanar",
        "center": [0.0, 0.0, 0.0],
        "radius": 1.0,
    }
    project, report = import_inventory(
        inventory([entity, line("L1", (0.0, 0.0), (1.0, 0.0))]), "Tilted"
    )
    assert [item["reason"] for item in report["skipped"]] == ["unsupported-nonplanar"]
    assert any("unsupported-nonplanar" in warning for warning in report["warnings"])


@pytest.mark.skipif(ARCHIVED is None, reason="archived APLR bytes are not present locally")
def test_archived_aplr_imports_one_door_one_body_and_two_cavities():
    from hashlib import sha256

    assert sha256(ARCHIVED.read_bytes()).hexdigest() == ARCHIVED_SHA256
    native = dwg.read(ARCHIVED)
    assert native["source"]["bytes"] == 18946
    assert native["source"]["version"] == "AC1032"
    assert native["counts"] == {"ARC": 48, "LINE": 31}
    arcs = [entity for entity in native["entities"] if entity["type"] == "ARC"]
    assert {entity["handle"] for entity in arcs if entity["normal"][2] < 0} == NEGATIVE_NORMAL_ARCS
    assert all(abs(entity["normal"][2]) > 0.999999 for entity in arcs)

    project, report = import_inventory(native, "APLR", digest=ARCHIVED_SHA256)
    assert len(project.components) == 3
    assert {component.id for component in project.components} == {"section", "section2", "section3"}
    assert report["openChains"] == 2
    assert report["regions"] == 1 and report["cavities"] == 2
    assert report["filledArea"] == pytest.approx(121.06283, abs=1e-4)

    handles = {}
    for edge in project.edges:
        handles.setdefault(edge.component, set()).add(edge.source_handle)
    door = next(component for component in handles if handles[component] == {
        "FA", "FB", "FC", "FD", "FE", "FF", "100", "101"
    })
    body = next(component for component in handles if handles[component] >= {
        "102", "104", "106", "108", "10A", "10C", "10E", "110", "111"
    })
    seal = next(component for component in handles if component not in (door, body))
    assert len(handles[body]) >= 16
    assert sum(1 for edge in project.edges if edge.component == seal) >= 60

    # Exact measured free endpoints from the native source bytes (mm).
    assert_endpoints(
        degree_one(project, door),
        [(11.517131474, 62.337321442, 0.0), (30.741156722, 62.326254097, 0.0)],
    )
    assert_endpoints(
        degree_one(project, body),
        [(12.805847070, 28.486415157, 0.0), (36.317131474, 31.326254097, 0.0)],
    )

    # The mid-arc WCS point of every reflected handle is independently derived
    # from the native OCS centre, radius, angle and extrusion: for -Z the WCS
    # transform is (x, y) -> (-x, y).
    for entity in arcs:
        if entity["handle"] not in NEGATIVE_NORMAL_ARCS:
            continue
        # Independent of the helper's world conversion: take the native OCS
        # centre and angles it also reports, evaluate the interior point at half
        # the OCS sweep, then apply the -Z basis (x, y) -> (-x, y).
        ocs = entity["ocs"]
        start = ocs["startAngle"]
        sweep = (ocs["endAngle"] - start) % math.tau
        mid_angle = start + sweep / 2
        expected = (
            -(ocs["center"][0] + entity["radius"] * math.cos(mid_angle)),
            ocs["center"][1] + entity["radius"] * math.sin(mid_angle),
            0.0,
        )
        assert entity["sweep"] < 0
        assert math.dist(entity["mid"], expected) < 1e-6, entity["handle"]


@pytest.mark.skipif(EDITED is None, reason="edited APLR drawing is not present locally")
def test_shipped_helper_reports_planar_wcs_for_every_supported_primitive():
    completed = subprocess.run(
        [str(dwg.helper()), str(EDITED)], capture_output=True, check=True, timeout=120
    )
    import json

    payload = json.loads(completed.stdout.decode("utf-8"))
    assert payload["reader"]["name"] == "ACadSharp"
    for entity in payload["entities"]:
        if entity["type"] in {"ARC", "CIRCLE", "LWPOLYLINE"}:
            assert "normal" in entity
            assert "transformError" not in entity
        if entity["type"] == "ARC":
            assert "sweep" in entity and "mid" in entity
            assert abs(entity["sweep"]) > 0

# ---------------------------------------------------------------------------
# Edited dense APLR: mesh-only spans and both 10 mm Prepare cases
# ---------------------------------------------------------------------------


def configured_aplr(path, body_stroke=10.0):
    """Import a native APLR drawing and assign the operator's 10 mm setup."""
    from hashlib import sha256

    from packages.engineering.model import Project

    digest = sha256(path.read_bytes()).hexdigest()
    native = dwg.read(path)
    project, _report = import_inventory(native, path.name, digest=digest)
    seal_component = next(face.component for face in project.faces if not face.cavity)
    panels = sorted({edge.component for edge in project.edges} - {seal_component})
    vertices = {vertex.id: vertex.xyz for vertex in project.vertices}
    means = {
        component: sum(
            vertices[edge.start][1]
            for edge in project.edges
            if edge.component == component
        )
        / len([edge for edge in project.edges if edge.component == component])
        for component in panels
    }
    door = max(panels, key=lambda component: means[component])
    body = next(component for component in panels if component != door)
    for component in project.components:
        component.role = (
            "seal"
            if component.id == seal_component
            else "moving_panel"
            if component.id == door
            else "vehicle_body"
        )
    from packages.engineering.geometry import example_materials
    project.materials = example_materials()
    for face in project.faces:
        face.material = "bulb_foam" if not face.cavity else None
    project.motion.stroke = 10.0
    project.motion.angle = -90.0
    project.motion.body.stroke = body_stroke
    project.motion.body.angle = 90.0
    project.analysis.mode = "body_then_door"
    return Project.model_validate(project.model_dump()), seal_component


def lowest_band_fixture(project, mesh, seal_component, band=0.5):
    seal_edges = {edge.id for edge in project.edges if edge.component == seal_component}
    coordinates = {node["id"]: node["xyz"] for node in mesh["nodes"]}
    candidates = sorted(
        {
            node
            for edge_id, nodes in mesh["edge_nodes"].items()
            if edge_id in seal_edges
            for node in nodes
        }
    )
    lowest = min(coordinates[node][1] for node in candidates)
    return [
        f"WS-1:{node}"
        for node in candidates
        if coordinates[node][1] <= lowest + band
    ]


@pytest.mark.skipif(EDITED is None, reason="edited APLR drawing is not present locally")
def test_edited_aplr_imports_dense_seal_without_splines():
    from hashlib import sha256

    assert sha256(EDITED.read_bytes()).hexdigest() == EDITED_SHA256
    native = dwg.read(EDITED)
    project, report = import_inventory(native, EDITED.name, digest=EDITED_SHA256)
    assert len(project.components) == 3
    assert [face.cavity for face in project.faces] == [False, True, True]
    seal_component = project.faces[0].component
    seal_edges = [edge for edge in project.edges if edge.component == seal_component]
    assert len(seal_edges) == 2820
    assert all(edge.kind == "line" for edge in seal_edges)
    assert not any(edge.kind == "spline" for edge in project.edges)
    assert report["filledArea"] == pytest.approx(119.59967, abs=1e-4)
    assert report["cavities"] == 2


@pytest.mark.skipif(EDITED is None, reason="edited APLR drawing is not present locally")
def test_edited_aplr_mesh_is_fast_and_10mm_prepares_with_a_short_gap():
    from integrations.abaqus import deck
    from packages.engineering import generate_mesh, simplify

    project, seal_component = configured_aplr(EDITED)
    plan = simplify.plan(project)
    assert plan.spans
    assert plan.max_deviation <= simplify.TOLERANCE_MM + 1e-9
    mesh = generate_mesh(project)
    deformable = mesh["counts"].get("CPS4R", 0) + mesh["counts"].get("CPS3", 0)
    assert deformable < 20000  # 78,201 for the unsimplified dense drawing
    assert mesh["boundary"]["worst"] <= 0.02
    assert mesh["meshing"]["span_count"] == len(plan.spans)
    labels = lowest_band_fixture(project, mesh, seal_component)
    assert len(labels) >= 2

    assessment = deck.assembly_assessment(project, mesh)
    assert assessment["issues"] == []
    body = assessment["body"]
    assert body["path"] == "approaching"
    assert body["first_contact_fraction"] is None
    # The source reference clearance is unchanged by meshing. The FE witness is
    # the same closest pair on the mesh-only boundary, which may move it by less
    # than the 0.005 mm simplification budget.
    assert body["reference_near_contact"]["minimum_clearance_mm"] == pytest.approx(
        0.0076203, abs=2e-4
    )
    assert body["minimum_clearance_mm"] == pytest.approx(
        body["reference_near_contact"]["minimum_clearance_mm"], abs=5e-3
    )
    assert body["closest_pair"]["element"] is not None
    assert deck.write_inp(project, mesh, labels).count("*Step, name=Body seating") == 1

    # The 10.1 mm control is a separate positive case: the same mesh reaches the
    # seal and the first contact is at the measured 10.00857 mm travel.
    control, _seal = configured_aplr(EDITED, body_stroke=10.1)
    reached = deck.assembly_assessment(control, mesh)
    assert reached["issues"] == []
    fraction = reached["body"]["first_contact_fraction"]
    assert fraction is not None
    assert fraction * 10.1 == pytest.approx(10.00857, abs=2e-3)
    text = deck.write_inp(control, mesh, labels)
    assert "BODY_RP, 2, 2, 10.1" in text


@pytest.mark.skipif(ARCHIVED is None, reason="archived APLR bytes are not present locally")
def test_archived_aplr_10mm_prepares_with_its_measured_short_gap():
    from integrations.abaqus import deck
    from packages.engineering import generate_mesh

    project, seal_component = configured_aplr(ARCHIVED)
    mesh = generate_mesh(project)
    labels = lowest_band_fixture(project, mesh, seal_component)
    assessment = deck.assembly_assessment(project, mesh)
    assert assessment["issues"] == []
    body = assessment["body"]
    assert body["first_contact_fraction"] is None
    assert body["minimum_clearance_mm"] == pytest.approx(0.0033028, abs=2e-4)
    assert body["closest_pair"]["element"] is not None
    text = deck.write_inp(project, mesh, labels)
    assert "*Step, name=Body seating" in text
    assert "*Step, name=Closing" in text
