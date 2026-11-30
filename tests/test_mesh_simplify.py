"""Mesh-only simplification of dense seal chords: spans, ownership and checks."""

import math

import pytest

from packages.engineering import generate_mesh, simplify, synthetic
from packages.engineering.fixture import from_edges
from packages.engineering.geometry import Builder, example_materials
from packages.engineering.identity import mesh_compat
from packages.engineering.model import (
    Component,
    Face,
    Project,
    Selection,
    Source,
)


def dense_bulb(chords=360, radius=9.0, base=0.0):
    """A closed bulb with a dense semicircular crown and coarse sides.

    The crown is made of short straight chords, exactly the modified APLR's
    pattern; the two 90-degree corners at the springing lines are real corners.
    """
    builder = Builder()
    bottom = builder.edge((-radius, base, 0), (radius, base, 0), "seal", name="bottom")
    right = builder.edge((radius, base, 0), (radius, base + 1.0, 0), "seal", name="right wall")
    left = builder.edge((-radius, base + 1.0, 0), (-radius, base, 0), "seal", name="left wall")
    points = [
        (
            radius * math.cos(math.pi * index / chords),
            base + 1.0 + radius * math.sin(math.pi * index / chords),
            0.0,
        )
        for index in range(chords + 1)
    ]
    crown = []
    for index, (first, second) in enumerate(zip(points, points[1:])):
        crown.append(
            builder.edge(
                first,
                second,
                "seal",
                name=f"crown {index + 1}",
                handle=f"P{index + 1}",
            )
        )
    builder.edge(
        (-radius, base + 2 * radius + 3.0, 0),
        (radius, base + 2 * radius + 3.0, 0),
        "panel",
        name="panel",
    )
    loop = [bottom, right, *crown, left]
    return Project(
        schema_version=4,
        name="Dense bulb",
        vertices=builder.vertices,
        edges=builder.edges,
        faces=[Face(id="bulb", name="Dense bulb", component="seal", material="base_rubber", loops=[loop])],
        components=[
            Component(id="seal", name="Weatherstrip", role="seal"),
            Component(id="panel", name="Door", role="moving_panel"),
        ],
        materials=example_materials(),
        selections=[Selection(id="mount", name="Mounting", entities=[bottom])],
        source=Source(kind="synthetic", filename="Dense bulb"),
    )


def test_dense_crown_is_meshed_through_spans():
    project = dense_bulb()
    plan = simplify.plan(project)
    assert plan.spans, "the dense crown must produce mesh-only spans"
    assert len(plan.spans) < len(project.edges) / 3
    assert plan.max_deviation <= simplify.TOLERANCE_MM + 1e-9
    # Canonical geometry is untouched: every CAD edge keeps its identity.
    assert len(project.edges) == 364
    assert [edge.id for edge in project.edges] == [f"e{index + 1}" for index in range(364)]
    # The real 90-degree bottom corners are never merged away: each is a span
    # endpoint. The crown is tangent to the side walls by construction, so the
    # springing points are a smooth continuation, not a corner.
    corners = {"v1", "v2"}
    assert corners <= {span.a_id for span in plan.spans} | {span.b_id for span in plan.spans}

    mesh = generate_mesh(project)
    assert mesh["meshing"]["span_count"] == len(plan.spans)
    assert mesh["meshing"]["simplified_edges"] == len(plan.edge_span)
    assert mesh["meshing"]["max_deviation_mm"] <= simplify.TOLERANCE_MM + 1e-9
    assert mesh["boundary"]["worst"] <= 0.02
    assert mesh["boundary"]["simplification"]["measured_mm"] <= simplify.TOLERANCE_MM + 1e-9
    deformable = mesh["counts"].get("CPS4R", 0) + mesh["counts"].get("CPS3", 0)
    assert 0 < deformable < 2500
    seal_edges = [edge.id for edge in project.edges if edge.component == "seal"]
    assert all(mesh["edge_nodes"].get(edge) for edge in seal_edges)
    labels = from_edges(mesh, ["e1"])
    assert labels and all(label.startswith("WS-1:") for label in labels)


def test_span_intervals_cover_every_source_edge_once():
    project = dense_bulb()
    plan = simplify.plan(project)
    covered = []
    for span in plan.spans:
        assert span.edges
        values = [value for _edge, value, _other in span.edges]
        assert values == sorted(values)
        assert 0.0 <= values[0] and values[-1] <= 1.0 + 1e-9
        covered.extend(edge for edge, _t0, _t1 in span.edges)
    assert len(covered) == len(set(covered))
    assert set(covered) <= {edge.id for edge in project.edges}


def test_simplification_is_reported_in_mesh_compatibility():
    project = dense_bulb()
    baseline = mesh_compat(project)
    renamed = project.model_dump()
    renamed["edges"] = [{**edge, "name": "renamed"} for edge in renamed["edges"]]
    assert mesh_compat(Project.model_validate(renamed)) == baseline

    # Protecting a run through a selection changes the effective policy and
    # therefore the mesh identity, never silently reusing the old boundary.
    moved = project.model_dump()
    protected = project.edges[10].id
    moved["selections"][0]["entities"] = ["e1", protected]
    assert mesh_compat(Project.model_validate(moved)) != baseline
    replanned = simplify.plan(Project.model_validate(moved))
    assert protected not in replanned.edge_span


def test_bonded_material_interface_and_local_sizes_are_never_simplified():
    faces_at_edge = simplify._faces_at_edge(synthetic())
    protected = simplify._protected_edges(synthetic(), faces_at_edge)
    shared = next(edge_id for edge_id, uses in faces_at_edge.items() if len(uses) > 1)
    assert shared in protected

    project = dense_bulb()
    local = project.edges[5].id
    project.mesh.local[local] = 0.1
    plan = simplify.plan(Project.model_validate(project.model_dump()))
    assert local not in plan.edge_span


def test_open_dense_profile_stays_selectable_and_unspanned():
    """An open dense profile is a curve, not a material region."""
    builder = Builder()
    first = builder.edge((0, 0, 0), (10, 0, 0), "seal", name="bottom")
    second = builder.edge((10, 0, 0), (10, 5, 0), "seal", name="right")
    third = builder.edge((10, 5, 0), (0, 5, 0), "seal", name="top")
    fourth = builder.edge((0, 5, 0), (0, 0, 0), "seal", name="left")
    points = [(float(index) * 0.1, 8.0 + 0.1 * math.sin(index), 0.0) for index in range(100)]
    open_edges = []
    for index, (a, b) in enumerate(zip(points, points[1:])):
        open_edges.append(
            builder.edge(a, b, "curve", name=f"open {index}", handle=f"O{index}")
        )
    builder.edge((-2, 12, 0), (12, 12, 0), "panel", name="panel")
    project = Project(
        schema_version=4,
        name="Open profile",
        vertices=builder.vertices,
        edges=builder.edges,
        faces=[
            Face(
                id="box",
                name="Box",
                component="seal",
                material="base_rubber",
                loops=[[first, second, third, fourth]],
            )
        ],
        components=[
            Component(id="seal", name="Seal", role="seal"),
            Component(id="curve", name="Open curve", role="moving_panel"),
            Component(id="panel", name="Panel", role="unassigned"),
        ],
        materials=example_materials(),
        selections=[Selection(id="mount", name="Mounting", entities=[first])],
        source=Source(kind="synthetic", filename="Open profile"),
    )
    plan = simplify.plan(project)
    assert all(edge not in plan.edge_span for edge in open_edges)


def thin_lip(gap=0.015, depth=3.0, width=20.0, height=10.0):
    """A filled block with a deep, narrower-than-the-guard notch.

    The two notch sides are 0.015 mm apart, so the near-wall guard sees them,
    but they are connected along the ring around the tip. That is a real lip:
    the connected arc turns through ~135 degrees and bulges 7.5 um from the
    shortcut, so it must stay a wall.
    """
    half = gap / 2.0
    bottom = height - depth
    apex = bottom - half
    builder = Builder()
    bottom_edge = builder.edge((0, 0, 0), (width, 0, 0), "seal", name="bottom")
    right_edge = builder.edge((width, 0, 0), (width, height, 0), "seal", name="right")
    top_right = builder.edge((width, height, 0), (10 + half, height, 0), "seal")
    right_a = builder.edge((10 + half, height, 0), (10 + half, bottom + depth / 2, 0), "seal")
    right_b = builder.edge((10 + half, bottom + depth / 2, 0), (10 + half, bottom, 0), "seal")
    tip_right = builder.edge((10 + half, bottom, 0), (10, apex, 0), "seal")
    tip_left = builder.edge((10, apex, 0), (10 - half, bottom, 0), "seal")
    left_a = builder.edge((10 - half, bottom, 0), (10 - half, bottom + depth / 2, 0), "seal")
    left_b = builder.edge((10 - half, bottom + depth / 2, 0), (10 - half, height, 0), "seal")
    top_left = builder.edge((10 - half, height, 0), (0, height, 0), "seal")
    left_edge = builder.edge((0, height, 0), (0, 0, 0), "seal")
    builder.edge((-2, height + 5, 0), (width + 2, height + 5, 0), "panel", name="panel")
    loop = [
        bottom_edge,
        right_edge,
        top_right,
        right_a,
        right_b,
        tip_right,
        tip_left,
        left_a,
        left_b,
        top_left,
        left_edge,
    ]
    project = Project(
        schema_version=4,
        name="Thin lip",
        vertices=builder.vertices,
        edges=builder.edges,
        faces=[
            Face(
                id="lip",
                name="Thin lip",
                component="seal",
                material="base_rubber",
                loops=[loop],
            )
        ],
        components=[
            Component(id="seal", name="Weatherstrip", role="seal"),
            Component(id="panel", name="Door", role="moving_panel"),
        ],
        materials=example_materials(),
        selections=[Selection(id="mount", name="Mounting", entities=[bottom_edge])],
        source=Source(kind="synthetic", filename="Thin lip"),
    )
    return project, [right_a, right_b, tip_right, tip_left, left_a, left_b]


def spiked_strip(chords=1000, width=1.0, height=0.2, spike=0.001):
    """A straight dense boundary with a sub-tolerance 1 um spike.

    The spike turns sharply (about 90 degrees at the tip) but every chord near
    it is 1 um long, so the whole feature is far inside the simplification
    budget: it is a mesh-only dogleg that the span may absorb, and it must be
    recorded instead of silently removed.
    """
    builder = Builder()
    points = [(width * index / chords, 0.0, 0.0) for index in range(chords + 1)]
    middle = chords // 2
    base = points[middle]
    spike_tip = (base[0], base[1] + spike, 0.0)
    points[middle] = spike_tip
    bottom = [
        builder.edge(first, second, "seal", name=f"bottom {index + 1}")
        for index, (first, second) in enumerate(zip(points, points[1:]))
    ]
    right = builder.edge((width, 0, 0), (width, height, 0), "seal", name="right")
    top = builder.edge((width, height, 0), (0, height, 0), "seal", name="top")
    left = builder.edge((0, height, 0), (0, 0, 0), "seal", name="left")
    builder.edge((-1, height + 2, 0), (width + 1, height + 2, 0), "panel", name="panel")
    project = Project(
        schema_version=4,
        name="Spiked strip",
        vertices=builder.vertices,
        edges=builder.edges,
        faces=[
            Face(
                id="strip",
                name="Spiked strip",
                component="seal",
                material="base_rubber",
                loops=[[*bottom, right, top, left]],
            )
        ],
        components=[
            Component(id="seal", name="Weatherstrip", role="seal"),
            Component(id="panel", name="Door", role="moving_panel"),
        ],
        materials=example_materials(),
        selections=[Selection(id="mount", name="Mounting", entities=[left])],
        source=Source(kind="synthetic", filename="Spiked strip"),
    )
    return project, spike_tip


def test_same_ring_continuation_is_not_an_opposing_wall():
    """A connected, smooth, same-ring arc is the local continuation, not a wall."""
    project = dense_bulb(chords=1500)
    plan = simplify.plan(project)
    assert plan.guard["candidates"] > 0
    assert plan.guard["real_wall"] == 0, "the smooth dense crown has no opposing wall"
    # The old Euclidean-only guard rejected these candidates; the classification
    # must count them explicitly for the artifact.
    assert plan.guard["same_ring_only"] > 0
    assert len(plan.edge_span) > len(project.edges) * 0.8

    protected = simplify._protected_edges(project, simplify._faces_at_edge(project))
    guard = simplify.Guard(project, protected, 0.02)
    ring = guard.rings[(project.material_regions[0].id, 0)]
    first, last, owner = 100, 101, 104
    points = [ring["points"][first], ring["points"][last + 1]]
    chain = [ring["ids"][first], ring["ids"][last]]
    assert guard._same_ring_continuation(chain, ring["ids"][owner], points)


def test_fold_back_lip_on_the_same_ring_stays_a_wall():
    """A narrow notch folds back on the same ring and must never be bridged."""
    project, lip_edges = thin_lip()
    plan = simplify.plan(project)
    assert plan.guard["real_wall"] > 0
    assert all(edge not in plan.edge_span for edge in lip_edges)

    protected = simplify._protected_edges(project, simplify._faces_at_edge(project))
    guard = simplify.Guard(project, protected, 0.02)
    ring = guard.rings[(project.material_regions[0].id, 0)]
    index = {edge_id: position for position, edge_id in enumerate(ring["ids"])}
    right = index[lip_edges[0]]
    left = index[lip_edges[4]]
    chain = [ring["ids"][right], ring["ids"][right + 1]]
    points = [ring["points"][right], ring["points"][right + 2]]
    assert not guard._same_ring_continuation(chain, ring["ids"][left], points)
    assert guard.near_wall(
        [ring["points"][right], ring["points"][right + 2]],
        chain,
    )


def test_sub_tolerance_spike_is_absorbed_and_recorded():
    project, spike_tip = spiked_strip()
    plan = simplify.plan(project)
    assert plan.max_deviation <= simplify.TOLERANCE_MM + 1e-9
    assert plan.absorbed_doglegs, "the 1 um spike must be recorded, not silently removed"
    nearest = min(
        plan.absorbed_doglegs,
        key=lambda item: math.dist(item["xy"], spike_tip[:2]),
    )
    assert math.dist(nearest["xy"], spike_tip[:2]) <= 1e-9
    assert nearest["turn_deg"] >= simplify.CORNER_DEGREES
    assert nearest["deviation_mm"] <= simplify.TOLERANCE_MM + 1e-9
    artifact = simplify.as_dict(plan)
    assert artifact["absorbed_doglegs"]
    assert artifact["absorbed_doglegs"][0]["deviation_mm"] <= simplify.TOLERANCE_MM
    # A sub-tolerance dogleg is not a wall.
    assert plan.guard["real_wall"] == 0


def test_grading_is_bounded_and_only_for_a_simplified_boundary():
    coarse = dense_bulb(chords=8, radius=9.0)
    assert simplify.policy(coarse) is None
    assert simplify.grading_sizes(coarse, simplify.plan(coarse)) == {}

    project = dense_bulb(chords=360)
    # Protect one dense crown chord so it is retained as a short chord.
    short = project.edges[3].id
    project.selections.append(Selection(id="short", name="Short", entities=[short]))
    project = Project.model_validate(project.model_dump())
    plan = simplify.plan(project)
    assert short not in plan.edge_span
    sizes = simplify.grading_sizes(project, plan)
    assert sizes, "a retained short chord must produce a graded local ramp"
    assert min(sizes.values()) >= simplify.GRADE_MIN_MM - 1e-9
    assert max(sizes.values()) <= project.mesh.size
    assert len(sizes) < len(project.vertices) / 4, "the ramp stays local"

    mesh = generate_mesh(project)
    assert mesh["meshing"]["grading"]["graded_vertices"] == len(sizes)
    assert mesh["meshing"]["grading"]["growth"] == simplify.GRADE_GROWTH
    assert mesh["counts"].get("CPS3", 0) + mesh["counts"].get("CPS4R", 0) > 0


def dense_banded_strip(chords=200, width=1.0, height=0.5):
    """A low strip whose bottom boundary is densely chorded.

    The whole strip lies in the mounting band (lowest point + 0.5 mm), so a
    simplified boundary must keep its support resolution there instead of
    collapsing it to a single nominal-size span.
    """
    builder = Builder()
    points = [(width * index / chords, 0.0, 0.0) for index in range(chords + 1)]
    bottom = [
        builder.edge(first, second, "seal", name=f"band {index + 1}")
        for index, (first, second) in enumerate(zip(points, points[1:]))
    ]
    right = builder.edge((width, 0, 0), (width, height, 0), "seal", name="right")
    top = builder.edge((width, height, 0), (0, height, 0), "seal", name="top")
    left = builder.edge((0, height, 0), (0, 0, 0), "seal", name="left")
    builder.edge((-1, height + 2, 0), (width + 1, height + 2, 0), "panel", name="panel")
    project = Project(
        schema_version=4,
        name="Dense band",
        vertices=builder.vertices,
        edges=builder.edges,
        faces=[
            Face(
                id="band",
                name="Dense band",
                component="seal",
                material="base_rubber",
                loops=[[*bottom, right, top, left]],
            )
        ],
        components=[
            Component(id="seal", name="Weatherstrip", role="seal"),
            Component(id="panel", name="Door", role="moving_panel"),
        ],
        materials=example_materials(),
        selections=[Selection(id="mount", name="Mounting", entities=[bottom[0]])],
        source=Source(kind="synthetic", filename="Dense band"),
    )
    return project, points[0], points[-1]


def test_mounting_band_keeps_its_support_resolution():
    """A densely chorded mounting band is re-meshed locally instead of collapsed."""
    project, first_point, last_point = dense_banded_strip()
    plan = simplify.plan(project)
    assert plan.spans, "the dense bottom must be simplified"
    band_top, band_size, median = simplify.fixture_band(project)
    assert band_top == pytest.approx(0.5)
    assert median < simplify.FIXTURE_DENSE_MM
    assert band_size == simplify.FIXTURE_SIZE_MM

    sizes = simplify.grading_sizes(project, plan)
    first = next(v.id for v in project.vertices if v.xyz[:2] == first_point[:2])
    last = next(v.id for v in project.vertices if v.xyz[:2] == last_point[:2])
    assert sizes[first] == pytest.approx(simplify.FIXTURE_SIZE_MM)
    assert sizes[last] == pytest.approx(simplify.FIXTURE_SIZE_MM)
    assert max(sizes.values()) <= project.mesh.size

    mesh = generate_mesh(project)
    grading = mesh["meshing"]["grading"]
    assert grading["fixture_band_size_mm"] == simplify.FIXTURE_SIZE_MM
    assert grading["fixture_band_median_chord_mm"] < simplify.FIXTURE_DENSE_MM
    coordinates = {node["id"]: node["xyz"] for node in mesh["nodes"]}
    band_nodes = [node for node, xyz in coordinates.items() if xyz[1] <= 0.05]
    assert len(band_nodes) >= 8, "the band must keep the reviewed support spacing"


def test_coarse_mounting_band_is_not_re_densified():
    project = dense_bulb(chords=360)
    band_top, band_size, median = simplify.fixture_band(project)
    assert band_top is not None and median >= simplify.FIXTURE_DENSE_MM
    assert band_size is None
    assert simplify.grading_sizes(project, simplify.plan(project)) == {}


def test_guard_rejection_classes_are_recorded_in_the_artifact():
    plan = simplify.plan(dense_bulb())
    artifact = simplify.as_dict(plan)
    for key in ("candidates", "same_ring_only", "same_ring_hits", "real_wall", "shared_vertex_segments"):
        assert key in artifact["guard"]
    assert artifact["guard"]["candidates"] == plan.guard["candidates"]
    assert artifact["guard"]["real_wall"] == plan.guard["real_wall"]
    assert artifact["guard"]["guard_mm"] == 0.02
    assert artifact["guard"]["continuation_mm"] > artifact["guard"]["guard_mm"]
    assert artifact["guard"]["material_rings"] >= 1


@pytest.mark.parametrize("offset", [0.001, 0.05])
def test_simplify_deviation_uses_nearest_segment_both_directions(offset):
    from packages.engineering.simplify import _deviation

    cad = [(0, 0), (4, 4), (0, 4)]
    fe_ring = [(0, 0), (4, 4), (2, 4 - offset), (0, 4)]

    assert _deviation(cad, fe_ring) == pytest.approx(offset)
    assert _deviation(fe_ring, cad) == pytest.approx(offset)
