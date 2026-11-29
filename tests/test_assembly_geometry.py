"""Shared assembly geometry: material domain, placement, swept path and orientation.

These are mathematically controlled fixtures, not production CAD files. They
cover the defects fixed by the assembly-validation work:

* arbitrary-direction motion without vertical-only rejections;
* exact complete-path clearance instead of an endpoint comparison;
* robust material intersection (thin lip, full crossing, cavity);
* stationary panels at zero clearance with a resolved contact side;
* independent verification of the emitted R2D2 surface orientation.

No solver is launched. Geometric contact predictions are not Abaqus results.
"""

import math

import pytest
from shapely.affinity import rotate
from shapely.geometry import Polygon

from integrations.abaqus import deck
from integrations.abaqus.deck import PreparationError
from packages.engineering import generate_mesh, synthetic, two_panel_section
from packages.engineering.assembly import (
    CONTACT_UNCERTAINTY_MM,
    classify_placement,
    material_domain,
)
from packages.engineering.motion import delta as motion_delta
from packages.engineering.model import Motion


# ---------------------------------------------------------------------------
# Fixtures and helpers
# ---------------------------------------------------------------------------


def ring_segments(ring):
    points = [(float(x), float(y)) for x, y in ring]
    return [
        (a[0], a[1], b[0], b[1])
        for a, b in zip(points, points[1:] + points[:1])
    ]


def rectangle(x0, y0, x1, y1):
    return ring_segments([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])


def hollow_box():
    """10 x 4 block with a 6 x 2 cavity: outer ring plus a hole ring."""
    return rectangle(0, 0, 10, 4) + ring_segments(
        [(2, 1), (2, 3), (8, 3), (8, 1)]
    )


def seal_box():
    """Deck-level seal: nodes 1..4 and a closed boundary mapping."""
    nodes = {
        1: (0.0, 0.0, 0.0),
        2: (10.0, 0.0, 0.0),
        3: (10.0, 2.0, 0.0),
        4: (0.0, 2.0, 0.0),
    }
    boundary = {
        (1, 2): (1, 1),
        (2, 3): (2, 1),
        (3, 4): (3, 1),
        (4, 1): (4, 1),
    }
    return nodes, boundary


def add_profile(nodes, points, first_id=100):
    """Add one or more R2D2 elements through ``points`` and return the elements."""
    elements = []
    ids = []
    for index, (x, y) in enumerate(points):
        node = first_id + index
        nodes[node] = (float(x), float(y), 0.0)
        ids.append(node)
    for index, (a, b) in enumerate(zip(ids, ids[1:])):
        elements.append({"id": 1000 + index, "nodes": [a, b]})
    return elements


def assessment(nodes, boundary, elements, *, stroke=0.0, angle=-90.0, offset=0.0):
    return deck.motion_assessment(
        nodes,
        boundary,
        elements,
        Motion(offset=offset, stroke=stroke, angle=angle, duration=1.0),
        role="door",
        instance="PANEL-1",
        label="door",
        schema_version=4,
    )


# ---------------------------------------------------------------------------
# Gate A/2: material domain and initial placement classification
# ---------------------------------------------------------------------------


def test_solid_rectangle_placement_states():
    material = material_domain(rectangle(0, 0, 10, 2))
    assert material.area == pytest.approx(20.0)
    above = classify_placement([(0.0, 3.0, 10.0, 3.0)], material)
    assert above["kind"] == "separated"
    assert above["clearance_mm"] == pytest.approx(1.0)
    touching = classify_placement([(0.0, 2.0, 10.0, 2.0)], material)
    assert touching["kind"] == "touching"
    assert touching["clearance_mm"] == pytest.approx(0.0)
    coincident = classify_placement([(0.0, 0.0, 10.0, 0.0)], material)
    assert coincident["kind"] == "touching"
    assert coincident["clearance_mm"] == pytest.approx(0.0)


def test_endpoint_and_full_crossing_penetration():
    material = material_domain(rectangle(0, 0, 10, 2))
    endpoint = classify_placement([(5.0, 1.0, 15.0, 1.0)], material)
    assert endpoint["kind"] == "penetrating"
    assert endpoint["intersection_length_mm"] == pytest.approx(5.0, abs=1e-9)
    # Every original endpoint is outside the material and no midpoint sample
    # lies on the line; the full crossing must still be detected.
    crossing = classify_placement([(-5.0, 1.0, 15.0, 1.0)], material)
    assert crossing["kind"] == "penetrating"
    assert crossing["intersection_length_mm"] == pytest.approx(10.0, abs=1e-9)
    inside = classify_placement([(2.0, 1.0, 4.0, 1.0)], material)
    assert inside["kind"] == "penetrating"
    assert "depth" not in inside
    assert inside["interior_depth_mm"] == pytest.approx(1.0, abs=1e-9)


def test_thin_lip_between_sampled_points_is_detected():
    """A 0.02 mm lip at x = 2.5 mm: profile endpoints and midpoint miss it."""
    lip_x = 2.5
    loop = [
        (0.0, 0.0),
        (10.0, 0.0),
        (10.0, 2.0),
        (lip_x + 0.01, 2.0),
        (lip_x + 0.01, 3.0),
        (lip_x - 0.01, 3.0),
        (lip_x - 0.01, 2.0),
        (0.0, 2.0),
    ]
    material = material_domain(ring_segments(loop))
    assert material.area == pytest.approx(20.0 + 0.02 * 1.0, abs=1e-9)
    panel = [(0.0, 2.5, 10.0, 2.5)]
    result = classify_placement(panel, material)
    assert result["kind"] == "penetrating"
    assert result["intersection_length_mm"] == pytest.approx(0.02, abs=1e-9)
    # The old sampled-profile test only had x = 0, 5 and 10: all outside.
    assert all(
        not (lip_x - 0.01 <= x <= lip_x + 0.01) for x in (0.0, 5.0, 10.0)
    )


def test_cavity_is_not_penetration_and_crossing_a_wall_is():
    material = material_domain(hollow_box())
    assert material.area == pytest.approx(40.0 - 12.0)
    inside = classify_placement([(3.0, 2.0, 7.0, 2.0)], material)
    assert inside["kind"] == "cavity"
    assert inside["clearance_mm"] > 0
    crossing = classify_placement([(1.0, 2.0, 3.0, 2.0)], material)
    assert crossing["kind"] == "penetrating"


def test_concave_region_does_not_fill_the_notch():
    # U shape: material on the left, bottom and right, open notch at the top.
    loop = [
        (0.0, 0.0),
        (4.0, 0.0),
        (4.0, 4.0),
        (3.0, 4.0),
        (3.0, 1.0),
        (1.0, 1.0),
        (1.0, 4.0),
        (0.0, 4.0),
    ]
    material = material_domain(ring_segments(loop))
    notch = classify_placement([(1.5, 2.5, 2.5, 2.5)], material)
    assert notch["kind"] == "separated"
    assert notch["clearance_mm"] == pytest.approx(0.5)
    wall = classify_placement([(0.5, 2.5, 2.0, 2.5)], material)
    assert wall["kind"] == "penetrating"


def test_multiple_material_regions_are_unioned():
    material = material_domain(rectangle(0, 0, 2, 2) + rectangle(5, 0, 7, 2))
    assert material.area == pytest.approx(8.0)
    between = classify_placement([(3.0, 3.0, 4.0, 3.0)], material)
    assert between["kind"] == "separated"
    in_left = classify_placement([(1.0, 1.0, 1.5, 1.0)], material)
    assert in_left["kind"] == "penetrating"
    in_right = classify_placement([(6.0, 1.0, 6.5, 1.0)], material)
    assert in_right["kind"] == "penetrating"


def test_corner_touch_is_touching_not_penetration():
    material = material_domain(rectangle(0, 0, 10, 2))
    corner = classify_placement([(10.0, 2.0, 15.0, 5.0)], material)
    assert corner["kind"] == "touching"


def test_near_tolerance_is_reported_as_uncertain():
    material = material_domain(rectangle(0, 0, 10, 2))
    near = classify_placement([(0.0, 2.0 + CONTACT_UNCERTAINTY_MM / 2, 10.0, 2.0 + CONTACT_UNCERTAINTY_MM / 2)], material)
    assert near["kind"] == "uncertain"
    clear = classify_placement([(0.0, 2.001, 10.0, 2.001)], material)
    assert clear["kind"] == "separated"
    assert clear["clearance_mm"] == pytest.approx(0.001, abs=1e-9)
    assert near["uncertainty_mm"] == pytest.approx(CONTACT_UNCERTAINTY_MM)


def test_placement_is_translation_invariant():
    ring = [(0.0, 0.0), (10.0, 0.0), (10.0, 2.0), (0.0, 2.0)]
    panel = [(-5.0, 1.0, 15.0, 1.0)]
    reference = classify_placement(panel, material_domain(ring_segments(ring)))
    shift = (1000.0, -250.0)
    moved_ring = [(x + shift[0], y + shift[1]) for x, y in ring]
    moved_panel = [
        (p[0] + shift[0], p[1] + shift[1], p[2] + shift[0], p[3] + shift[1])
        for p in panel
    ]
    moved = classify_placement(moved_panel, material_domain(ring_segments(moved_ring)))
    assert moved["kind"] == reference["kind"]
    assert moved["clearance_mm"] == pytest.approx(reference["clearance_mm"], abs=1e-9)
    assert moved["intersection_length_mm"] == pytest.approx(
        reference["intersection_length_mm"], abs=1e-9
    )


def test_placement_is_rotation_invariant():
    from shapely.geometry import Point

    panel = [(-5.0, 1.0, 15.0, 1.0)]
    reference = classify_placement(panel, material_domain(rectangle(0, 0, 10, 2)))
    angle = 37.0
    rotated_ring = list(
        rotate(
            Polygon([(0.0, 0.0), (10.0, 0.0), (10.0, 2.0), (0.0, 2.0)]),
            angle,
            origin=(0, 0),
        ).exterior.coords
    )[:-1]
    rotated_material = material_domain(ring_segments(rotated_ring))
    rotated_panel = []
    for x0, y0, x1, y1 in panel:
        first = rotate(Point(x0, y0), angle, origin=(0, 0))
        second = rotate(Point(x1, y1), angle, origin=(0, 0))
        rotated_panel.append((first.x, first.y, second.x, second.y))
    rotated = classify_placement(rotated_panel, rotated_material)
    assert rotated["kind"] == reference["kind"]
    assert rotated["intersection_length_mm"] == pytest.approx(
        reference["intersection_length_mm"], rel=1e-9
    )
    assert rotated["clearance_mm"] == pytest.approx(reference["clearance_mm"], rel=1e-9)


def test_segment_subdivision_keeps_the_classification():
    material = material_domain(rectangle(0, 0, 10, 2))
    single = classify_placement([(-5.0, 1.0, 15.0, 1.0)], material)
    pieces = [
        (-5.0 + index, 1.0, -4.0 + index, 1.0) for index in range(20)
    ]
    split = classify_placement(pieces, material)
    assert split["kind"] == single["kind"] == "penetrating"
    assert split["intersection_length_mm"] == pytest.approx(
        single["intersection_length_mm"], abs=1e-9
    )


def test_assessment_is_repeatable_and_deterministic():
    material = material_domain(hollow_box())
    first = classify_placement([(1.0, 2.0, 3.0, 2.0)], material)
    second = classify_placement([(1.0, 2.0, 3.0, 2.0)], material)
    assert first == second


def test_mesh_resolution_keeps_the_classification():
    """Coarse and fine FE approximations agree away from the tolerance band."""
    results = []
    for size in (0.5, 0.25):
        project = synthetic("Resolution " + str(size))
        project.mesh.size = size
        mesh = generate_mesh(project)
        results.append(deck.assembly_assessment(project, mesh)["door"])
    coarse, fine = results
    assert coarse["placement_kind"] == fine["placement_kind"] == "separated"
    assert coarse["side"] == fine["side"] == "above"
    assert coarse["path"] == fine["path"] == "contact"
    # The mesher's boundary tolerance is 0.02 mm; the measured clearance may
    # differ by that approximation, never by a classification reversal.
    assert fine["initial_clearance_mm"] == pytest.approx(
        coarse["initial_clearance_mm"], abs=0.02
    )
    assert fine["first_contact_fraction"] == pytest.approx(
        coarse["first_contact_fraction"], abs=0.02
    )


# ---------------------------------------------------------------------------
# Gate 1: arbitrary-direction motion and complete-path clearance
# ---------------------------------------------------------------------------


def test_horizontal_movement_is_not_a_hold_and_is_tangential():
    nodes, boundary = seal_box()
    elements = add_profile(nodes, [(0.0, 3.0), (10.0, 3.0)])
    result = assessment(nodes, boundary, elements, stroke=10.0, angle=0.0)
    assert result["hold"] is False
    assert result["stroke_mm"] == pytest.approx(10.0)
    assert result["delta_mm"] == pytest.approx([10.0, 0.0])
    # travel_mm keeps its historical meaning: the signed Y component only.
    assert result["travel_mm"] == pytest.approx(0.0)
    assert result["path"] == "tangential"
    assert result["first_contact_fraction"] is None
    assert result["minimum_clearance_mm"] == pytest.approx(1.0, abs=1e-9)


@pytest.mark.parametrize(
    "side_x,angle,expected_path",
    [
        (-20.0, 0.0, "contact"),
        (30.0, 180.0, "contact"),
    ],
)
def test_panel_beside_the_seal_reaches_it_without_initial_x_overlap(
    side_x, angle, expected_path
):
    nodes, boundary = seal_box()
    elements = add_profile(nodes, [(side_x, 1.0), (side_x + 1.0, 1.0)])
    result = assessment(nodes, boundary, elements, stroke=25.0, angle=angle)
    assert result["x_overlap_mm"] == 0.0
    assert result["first_contact_fraction"] is not None
    assert result["path"] == expected_path
    assert 0.0 <= result["first_contact_fraction"] <= 1.0


@pytest.mark.parametrize("angle", [45.0, 135.0, -45.0, -135.0])
def test_oblique_motion_uses_the_canonical_displacement(angle):
    nodes, boundary = seal_box()
    elements = add_profile(nodes, [(20.0, 20.0), (21.0, 20.0)])
    result = assessment(nodes, boundary, elements, stroke=4.0, angle=angle)
    assert result["delta_mm"] == pytest.approx(motion_delta(4.0, angle), abs=1e-12)
    assert result["direction"] == pytest.approx(
        [math.cos(math.radians(angle)), math.sin(math.radians(angle))], abs=1e-12
    )
    assert result["path"] in {
        "away",
        "tangential",
        "approaching",
        "contact",
        "touching",
    }


def test_path_that_stops_short_reports_the_closest_approach():
    nodes, boundary = seal_box()
    elements = add_profile(nodes, [(-5.0, 10.0), (15.0, 10.0)])
    result = assessment(nodes, boundary, elements, stroke=5.0, angle=-90.0)
    assert result["first_contact_fraction"] is None
    assert result["path"] == "approaching"
    assert result["minimum_clearance_mm"] == pytest.approx(3.0, abs=1e-9)
    assert result["final_clearance_mm"] == pytest.approx(3.0, abs=1e-9)
    assert result["minimum_clearance_fraction"] == pytest.approx(1.0, abs=1e-6)


def test_motion_away_is_reported_not_reversed():
    nodes, boundary = seal_box()
    elements = add_profile(nodes, [(0.0, 3.0), (10.0, 3.0)])
    result = assessment(nodes, boundary, elements, stroke=5.0, angle=90.0)
    assert result["path"] == "away"
    assert result["first_contact_fraction"] is None
    assert result["final_clearance_mm"] > result["initial_clearance_mm"]


def test_closest_approach_occurs_midway_and_then_separates():
    nodes, boundary = seal_box()
    # Vertical panel 3 mm above the seal, swept horizontally across it.
    elements = add_profile(nodes, [(20.0, 5.0), (20.0, 7.0)])
    result = assessment(nodes, boundary, elements, stroke=40.0, angle=180.0)
    assert result["first_contact_fraction"] is None
    assert result["path"] == "approaching"
    assert result["minimum_clearance_mm"] == pytest.approx(3.0, abs=1e-9)
    # The minimum occurs while crossing the flat top face. The face is a whole
    # interval of equal distance, so the witness fraction lies in [0.25, 0.5]
    # (x = 10 mm to x = 0 mm) rather than at an endpoint (0 or 1).
    assert 0.25 <= result["minimum_clearance_fraction"] <= 0.5
    assert result["initial_clearance_mm"] > result["minimum_clearance_mm"]
    assert result["final_clearance_mm"] > result["minimum_clearance_mm"]
    # An endpoint-only comparison would have called this "not approaching".


def test_midway_contact_is_found_exactly():
    nodes, boundary = seal_box()
    elements = add_profile(nodes, [(20.0, 1.0), (20.0, 3.0)])
    result = assessment(nodes, boundary, elements, stroke=25.0, angle=180.0)
    # The right wall is at x = 10 mm: (20 - 10) / 25 = 0.4.
    assert result["first_contact_fraction"] == pytest.approx(0.4, abs=1e-9)
    assert result["path"] == "contact"
    assert result["reaches_initial_gap"] is True


def test_zero_stroke_is_a_true_hold_with_no_displacement():
    nodes, boundary = seal_box()
    elements = add_profile(nodes, [(0.0, 3.0), (10.0, 3.0)])
    result = assessment(nodes, boundary, elements, stroke=0.0, angle=0.0)
    assert result["hold"] is True
    assert result["delta_mm"] == [0.0, 0.0]
    assert result["path"] == "hold"
    assert result["first_contact_fraction"] is None


def test_deck_displacement_matches_the_assessed_delta():
    project = synthetic("Oblique deck")
    project.motion.stroke = 4.0
    project.motion.angle = 30.0
    mesh = generate_mesh(project)
    nodes, ws, panel, _ = deck._mesh_parts(project, mesh)
    boundary = deck.exterior(ws)
    result = deck.motion_assessment(
        nodes,
        boundary,
        panel,
        project.motion,
        role="door",
        instance="PANEL-1",
        label="door",
        schema_version=4,
    )
    text = deck.write_inp(project, mesh)
    dx, dy = result["delta_mm"]
    assert f"PANEL_RP, 1, 1, {deck.scalar(dx)}" in text
    assert f"PANEL_RP, 2, 2, {deck.scalar(dy)}" in text
    assert result["delta_mm"] == pytest.approx(motion_delta(4.0, 30.0))


def test_legacy_signed_vertical_travel_is_preserved():
    nodes, boundary = seal_box()
    elements = add_profile(nodes, [(0.0, 3.0), (10.0, 3.0)])

    class Legacy:
        offset = 0.0
        travel = -5.5
        duration = 1.3

    result = deck.motion_assessment(
        nodes, boundary, elements, Legacy(), role="door", instance="PANEL-1",
        label="door", schema_version=3,
    )
    assert result["legacy"] is True
    assert result["stroke_mm"] == pytest.approx(5.5)
    assert result["angle_deg"] == -90.0
    assert result["delta_mm"] == [0.0, -5.5]
    assert result["path"] == "prescribed"


# ---------------------------------------------------------------------------
# Gate 3: stationary panels, zero clearance and material-side resolution
# ---------------------------------------------------------------------------


def test_stationary_panel_exactly_touching_above_resolves_downward():
    nodes, boundary = seal_box()
    elements = add_profile(nodes, [(0.0, 2.0), (10.0, 2.0)])
    result = assessment(nodes, boundary, elements, stroke=0.0, angle=0.0)
    assert result["hold"] is True
    assert result["placement_kind"] == "touching"
    assert result["side"] == "above"
    assert result["direction_to_seal"] == pytest.approx([0.0, -1.0], abs=1e-12)
    oriented = deck.orient_toward(
        elements,
        nodes,
        result["direction_to_seal"],
        seal=deck._boundary_segments(nodes, boundary),
        role="door",
        label="door",
        delta=result["delta_mm"],
    )
    assert all(deck.surface_normal(nodes, element)[1] < -0.999 for element in oriented)


def test_stationary_panel_exactly_touching_below_resolves_upward():
    nodes, boundary = seal_box()
    elements = add_profile(nodes, [(0.0, 0.0), (10.0, 0.0)])
    result = assessment(nodes, boundary, elements, stroke=0.0, angle=0.0)
    assert result["placement_kind"] == "touching"
    assert result["side"] == "below"
    assert result["direction_to_seal"] == pytest.approx([0.0, 1.0], abs=1e-12)


@pytest.mark.parametrize(
    "panel_points,expected_direction",
    [
        ([(10.0, 0.0), (10.0, 2.0)], [-1.0, 0.0]),
        ([(-1.0, 0.0), (1.0, 0.0)], None),
    ],
)
def test_stationary_vertical_side_contact_and_ambiguous_bowtie(
    panel_points, expected_direction
):
    if expected_direction is None:
        # Two material squares meeting at one point: the panel on the shared
        # edge has material on opposing sides, which is a genuine ambiguity.
        bowtie = rectangle(-2, 0, 0, 2) + rectangle(0, -2, 2, 0)
        nodes = {
            1: (-2.0, 0.0, 0.0),
            2: (0.0, 0.0, 0.0),
            3: (0.0, 2.0, 0.0),
            4: (-2.0, 2.0, 0.0),
            5: (0.0, -2.0, 0.0),
            6: (2.0, -2.0, 0.0),
            7: (2.0, 0.0, 0.0),
        }
        boundary = {
            (1, 2): (1, 1),
            (2, 3): (2, 1),
            (3, 4): (3, 1),
            (4, 1): (4, 1),
            (5, 6): (5, 1),
            (6, 7): (6, 1),
            (7, 2): (7, 1),
            (2, 5): (8, 1),
        }
        elements = add_profile(nodes, panel_points)
        with pytest.raises(PreparationError) as error:
            assessment(nodes, boundary, elements, stroke=0.0, angle=0.0)
        assert error.value.code == "panel.contact_side_ambiguous"
        # The material domain itself is not corrupted by the touching regions.
        assert material_domain(bowtie).area == pytest.approx(8.0)
        return
    nodes, boundary = seal_box()
    elements = add_profile(nodes, panel_points)
    result = assessment(nodes, boundary, elements, stroke=0.0, angle=0.0)
    assert result["placement_kind"] == "touching"
    assert result["side"] == "right"
    assert result["direction_to_seal"] == pytest.approx(expected_direction, abs=1e-12)


def test_stationary_panel_on_a_slanted_boundary_uses_the_local_material_side():
    nodes = {1: (0.0, 0.0, 0.0), 2: (4.0, 0.0, 0.0), 3: (0.0, 4.0, 0.0)}
    boundary = {(1, 2): (1, 1), (2, 3): (2, 1), (3, 1): (3, 1)}
    # The panel is coincident with the hypotenuse from (4, 0) to (0, 4).
    elements = add_profile(nodes, [(4.0, 0.0), (0.0, 4.0)])
    result = assessment(nodes, boundary, elements, stroke=0.0, angle=0.0)
    assert result["placement_kind"] == "touching"
    inward = [-1.0 / math.sqrt(2.0), -1.0 / math.sqrt(2.0)]
    assert result["direction_to_seal"] == pytest.approx(inward, abs=1e-12)


def test_stationary_penetration_is_still_rejected():
    nodes, boundary = seal_box()
    elements = add_profile(nodes, [(2.0, 1.0), (8.0, 1.0)])
    with pytest.raises(deck.ClearanceError) as error:
        assessment(nodes, boundary, elements, stroke=0.0, angle=0.0)
    assert error.value.code == "initial_penetration"
    assert error.value.details["intersection_length_mm"] > 0


def test_stationary_body_touching_the_seal_is_a_valid_deck():
    project = two_panel_section(body_y=0.0, body_travel=0.0)
    mesh = generate_mesh(project)
    assembly = deck.assembly_assessment(project, mesh)
    body = assembly["body"]
    assert body["hold"] is True
    assert body["placement_kind"] == "touching"
    assert body["side"] == "below"
    # A touching hold is at the seal at time zero; that is not a contact pressure.
    assert body["reaches_initial_gap"] is True
    assert assembly["issues"] == []
    text = deck.write_inp(project, mesh)
    normals = rigid_normals(text)
    assert all(normal[1] > 0.999 for normal in normals["BODY"])
    assert all(normal[1] < -0.999 for normal in normals["PANEL"])
    # A true zero displacement, never an epsilon.
    for step in steps_of(text):
        assert "BODY_RP, 2, 2, 0" in "\n".join(step)


def test_stationary_door_on_the_crown_is_a_valid_deck():
    project = synthetic("Door on crown")
    project.motion.offset = -1.8  # drawn at Y = 14, assembled at Y = 12.2
    project.motion.stroke = 0.0
    mesh = generate_mesh(project)
    assembly = deck.assembly_assessment(project, mesh)
    door = assembly["door"]
    assert door["hold"] is True
    assert door["placement_kind"] == "touching"
    assert door["reaches_initial_gap"] is True
    text = deck.write_inp(project, mesh)
    assert all(normal[1] < -0.999 for normal in rigid_normals(text)["PANEL"])


def test_stationary_body_touching_from_above_resolves_downward():
    project = two_panel_section(body_y=12.2, body_travel=0.0)
    mesh = generate_mesh(project)
    body = deck.assembly_assessment(project, mesh)["body"]
    assert body["hold"] is True
    assert body["placement_kind"] == "touching"
    assert body["side"] == "above"
    text = deck.write_inp(project, mesh)
    assert all(normal[1] < -0.999 for normal in rigid_normals(text)["BODY"])


def test_bonded_material_interface_is_not_an_external_contact_boundary():
    project = synthetic("Bonded interface")
    mesh = generate_mesh(project)
    nodes, ws, _, _ = deck._mesh_parts(project, mesh)
    segments = deck._boundary_segments(nodes, deck.exterior(ws))
    # The foot/bulb bonded interface is at Y = 3.2 between X = -9 and X = 9.
    interface = [
        segment
        for segment in segments
        if abs(segment[1] - 3.2) <= 1e-9
        and abs(segment[3] - 3.2) <= 1e-9
        and segment[0] < 8.0
        and segment[2] > -8.0
    ]
    assert interface == []


def test_zero_body_and_door_strokes_write_true_zero_and_not_a_hold_epsilon():
    project = two_panel_section(body_y=-1.0, body_travel=0.0)
    project.motion.stroke = 0.0
    mesh = generate_mesh(project)
    text = deck.write_inp(project, mesh)
    steps = steps_of(text)
    assert len(steps) == 2
    for step in steps:
        block = "\n".join(step)
        assert "BODY_RP, 2, 2, 0" in block
        assert "PANEL_RP, 2, 2, 0" in block
        assert "2, 2, 1e-" not in block


# ---------------------------------------------------------------------------
# Gate 4: emitted contact surface is independently verified
# ---------------------------------------------------------------------------


def test_folded_and_curved_panel_chains_keep_one_consistent_spos_side():
    nodes, boundary = seal_box()
    chains = {
        "folded": [(0.0, 3.0), (5.0, 3.0), (5.0, 5.0)],
        "curved": [(-5.0, 3.0), (-2.5, 3.5), (0.0, 4.0), (2.5, 3.5), (5.0, 3.0)],
    }
    seal_segments = deck._boundary_segments(nodes, boundary)
    for name, points in chains.items():
        local = dict(nodes)
        elements = add_profile(local, points, first_id=300)
        result = assessment(local, boundary, elements, stroke=2.0, angle=-90.0)
        assert result["first_contact_fraction"] == pytest.approx(0.5, abs=1e-9), name
        oriented = deck.orient_toward(
            elements,
            local,
            result["direction_to_seal"],
            seal=seal_segments,
            role="door",
            label="door",
            delta=result["delta_mm"],
        )
        # The whole connected chain is reversed or kept: no element identity is
        # lost or duplicated, and every element normals points toward the seal.
        assert sorted(element["id"] for element in oriented) == sorted(
            element["id"] for element in elements
        )
        dots = [deck.surface_normal(local, element)[1] * -1.0 for element in oriented]
        assert min(dots) > -0.5, (name, dots)
        contact_rows = deck._first_contact(
            deck._contact_alignment(
                oriented, local, seal_segments, 0.0, result["delta_mm"]
            )
        )
        assert contact_rows
        # A folded return can meet the seal edge-on (dot 0) while the contacting
        # face still faces the rubber; a reversed chain would give a negative dot.
        assert min(row["dot"] for row in contact_rows) > -0.5, (name, contact_rows)
        assert max(row["dot"] for row in contact_rows) > 0.5, (name, contact_rows)


def test_emitted_surface_orientation_is_independently_parsed():
    from scripts.acceptance_dwg import (
        _instance_translation,
        _motion_delta,
        parse_rigid_parts,
        rigid_spos_checks,
        seal_boundary_segments,
    )

    project = two_panel_section(body_y=0.0, body_travel=0.0)
    mesh = generate_mesh(project)
    text = deck.write_inp(project, mesh)
    parts = parse_rigid_parts(text)
    nodes = {node["id"]: node["xyz"] for node in mesh["nodes"]}
    continuum = [element for element in mesh["elements"] if element["type"] != "R2D2"]
    setup = project.model_dump(mode="json")
    checks = rigid_spos_checks(
        parts,
        seal_boundary_segments(nodes, continuum),
        instance_translations={
            name: _instance_translation(text, f"{name}-1") for name in parts
        },
        deltas={
            "PANEL": _motion_delta(setup["motion"], setup["schema_version"]),
            "BODY": _motion_delta(setup["motion"]["body"], setup["schema_version"]),
        },
    )
    assert {row["part"] for row in checks} == {"PANEL", "BODY"}
    for row in checks:
        assert row["min_dot"] > 0.99, row


# ---------------------------------------------------------------------------
# Two-step provisional prediction and role isolation
# ---------------------------------------------------------------------------


def test_door_miss_in_two_step_is_provisional_not_a_blocker():
    project = two_panel_section(body_y=-1.0, body_travel=5.0)
    project.motion.stroke = 1.0  # cannot cross the 1.8 mm undeformed gap
    mesh = generate_mesh(project)
    assembly = deck.assembly_assessment(project, mesh)
    door = assembly["door"]
    assert door["reaches_initial_gap"] is False
    assert door["path"] == "approaching"
    assert door["assessment_basis"] == "undeformed_reference_conditional"
    assert door["conditional_on_previous_deformation"] is True
    assert assembly["body"]["assessment_basis"] == "undeformed_reference"
    assert assembly["issues"] == []
    deck.write_inp(project, mesh)  # a supported deck
    # The stored result metadata carries the same provisional basis, so a later
    # reader cannot present the door prediction as an exact Step-2 result.
    from integrations.abaqus import results

    nodes, ws, panel, body = deck._mesh_parts(project, mesh)
    metadata = results._metadata(project, nodes, ws, panel, body=body)
    assert metadata["assembly"]["door"]["assessment_basis"] == (
        "undeformed_reference_conditional"
    )
    assert metadata["placement"]["door_contact_conditional"] is True


def test_initial_door_penetration_still_blocks_in_two_step():
    project = two_panel_section(body_y=-1.0, body_travel=5.0)
    project.motion.offset = -3.0
    mesh = generate_mesh(project)
    with pytest.raises(deck.ClearanceError) as error:
        deck.write_inp(project, mesh)
    assert error.value.code == "initial_penetration"
    assert error.value.details["label"] == "door"


def test_role_failure_does_not_hide_the_other_measurement(monkeypatch):
    project = two_panel_section(body_y=0.0, body_travel=0.0)
    mesh = generate_mesh(project)
    original = deck.orient_toward

    def selective(ordered, nodes, direction, **kwargs):
        if kwargs.get("role") == "door":
            raise PreparationError(
                "panel.contact_side_ambiguous",
                "door orientation cannot be resolved",
                stage="components",
                role="door",
                label="door",
            )
        return original(ordered, nodes, direction, **kwargs)

    monkeypatch.setattr(deck, "orient_toward", selective)
    assembly = deck.assembly_assessment(project, mesh)
    assert assembly["door"] is None
    assert assembly["body"] is not None
    assert assembly["body"]["placement_kind"] == "touching"
    assert [issue["role"] for issue in assembly["issues"]] == ["door"]
    assert assembly["code"] == "panel.contact_side_ambiguous"


# ---------------------------------------------------------------------------
# Small deck helpers shared with the existing two-step tests
# ---------------------------------------------------------------------------


def rigid_normals(text):
    from test_two_step import rigid_normals as shared

    return shared(text)


def steps_of(text):
    from test_two_step import steps_of as shared

    return shared(text)
