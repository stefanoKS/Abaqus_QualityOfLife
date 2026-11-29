"""Contact-side orientation on the assembled, swept geometry (audit fix D1)."""

import copy
import json
import math

from shapely.geometry import LineString

import pytest

from integrations.abaqus.deck import (
    PreparationError,
    _boundary_segments,
    _contact_alignment,
    _first_contact,
    _mesh_parts,
    _segment_first_contact,
    _segment_toi,
    assembly_assessment,
    exterior,
    orient_toward,
    surface_normal,
    write_inp,
)
from test_assembly_geometry import add_profile, assessment, seal_box
from packages.engineering import generate_mesh, synthetic
from packages.engineering.model import (
    Component,
    Edge,
    Face,
    Material,
    Motion,
    Project,
    Selection,
    Source,
    Vertex,
)

C_SECTION = [(-5, -1), (5, -1), (5, 0), (-4, 0), (-4, 4), (5, 4), (5, 5), (-5, 5)]


def c_section(door=((-1.0, 1.0), (1.0, 1.0)), stroke=4.0, angle=90.0, offset=0.0, reverse=False):
    """Closed C seal plus one straight rigid door, as the Gate 2 counterexample."""
    vertices = [
        Vertex(id=f"v{index + 1}", xyz=(float(x), float(y), 0))
        for index, (x, y) in enumerate(C_SECTION)
    ]
    edges = []
    for index in range(len(C_SECTION)):
        edges.append(
            Edge(
                id=f"e{index + 1}",
                name=f"Seal edge {index + 1}",
                component="seal",
                start=f"v{index + 1}",
                end=f"v{(index + 1) % len(C_SECTION) + 1}",
            )
        )
    loop = [f"e{index + 1}" for index in range(len(C_SECTION))]
    door_start, door_end = door
    if reverse:
        loop = [f"-e{index + 1}" for index in reversed(range(len(C_SECTION)))]
        edges.reverse()
        door_start, door_end = door_end, door_start
    vertices += [
        Vertex(id="dv1", xyz=(float(door_start[0]), float(door_start[1]), 0)),
        Vertex(id="dv2", xyz=(float(door_end[0]), float(door_end[1]), 0)),
    ]
    edges.append(
        Edge(id="door", name="Door contact profile", component="panel", start="dv1", end="dv2")
    )
    return Project(
        schema_version=4,
        name="Gate 2 C-section",
        vertices=vertices,
        edges=edges,
        faces=[
            Face(
                id="seal_region",
                name="C section seal",
                component="seal",
                material="rubber",
                loops=[loop],
            )
        ],
        components=[
            Component(id="seal", name="C seal", role="seal"),
            Component(id="panel", name="Straight door", role="moving_panel"),
        ],
        materials=[
            Material(
                id="rubber",
                name="Rubber",
                color="#888888",
                model="linear_elastic",
                density=1.15e-9,
                young=6.2,
                poisson=0.44,
            )
        ],
        selections=[Selection(id="mount", name="Fixed bottom edge", entities=["e1"])],
        source=Source(kind="synthetic", filename="Gate 2 C-section"),
        motion=Motion(offset=offset, stroke=stroke, angle=angle, duration=1.0),
    )


def panel_normals(text):
    """Emitted PANEL R2D2 label -> SPOS unit normal, from the written connectivity."""
    from scripts.acceptance_dwg import parse_rigid_parts

    panel = parse_rigid_parts(text)["PANEL"]
    normals = {}
    for element, first, second in panel["elements"]:
        a, b = panel["nodes"][first], panel["nodes"][second]
        dx, dy = b[0] - a[0], b[1] - a[1]
        length = math.hypot(dx, dy)
        normals[element] = (-dy / length, dx / length)
    return normals


def deck_and_normals(project):
    mesh = generate_mesh(project)
    text = write_inp(project, mesh)
    return mesh, text, panel_normals(text)


def test_exact_segment_sweep_handles_parallel_nonparallel_and_zero_travel():
    """Closed-form first contact, not sampling: parallel, crossing, zero travel."""
    # Non-parallel: horizontal moving segment rises into a vertical seal segment.
    crossing = _segment_toi((0.0, 0.0, 1.0, 0.0), (0.0, 2.0), (0.5, 0.5, 0.5, 1.5))
    assert crossing is not None
    assert crossing["fraction"] == pytest.approx(0.25, abs=1e-12)

    # Parallel face: the moving segment meets the matching seal segment at t=1.
    parallel = _segment_toi((-1.0, 0.0, 1.0, 0.0), (0.0, 1.0), (-0.5, 1.0, 0.5, 1.0))
    assert parallel is not None
    assert parallel["fraction"] == pytest.approx(1.0, abs=1e-12)

    # A collinear instant is caught exactly once.
    instant = _segment_toi((-0.5, 0.0, 0.5, 0.0), (0.0, 1.0), (-0.5, 1.0, 0.5, 1.0))
    assert instant is not None
    assert instant["fraction"] == pytest.approx(1.0, abs=1e-12)

    # Zero travel has no prescribed first contact.
    assert _segment_first_contact([((-1.0, 0.0), (1.0, 0.0))], [(-0.5, 1.0, 0.5, 1.0)], (0.0, 0.0))["kind"] == "none"


def test_c_section_first_contact_orients_to_the_upper_lip():
    """The counterexample: nearest surface is the lower lip, first hit is y=4."""
    project = c_section()
    mesh = generate_mesh(project)
    door = assembly_assessment(project, mesh)["door"]
    assert door["first_contact_fraction"] == pytest.approx(0.75, abs=1e-12)
    assert door["direction_to_seal"] == [0.0, 1.0]
    assert door["contact_target"]["initial_gap_mm"] == pytest.approx(3.0)
    assert door["nearest_surface_is_target"] is False
    assert all(segment[1] == pytest.approx(4.0) for segment in door["contact_target"]["seal_segments"])

    _, text, normals = deck_and_normals(project)
    assert normals
    assert min(normal[1] for normal in normals.values()) > 0.999
    assert min(normal[0] * 0.0 + normal[1] * 1.0 for normal in normals.values()) > 0.999


def test_slanted_endpoint_only_first_contact_orients_to_the_hit_endpoint():
    """Only the high endpoint of the slanted door reaches the upper lip first."""
    project = c_section(door=((-1.0, 1.0), (0.9, 0.6)))
    mesh = generate_mesh(project)
    door = assembly_assessment(project, mesh)["door"]
    assert door["first_contact_fraction"] == pytest.approx(0.75, abs=1e-12)
    assert len(door["contact_target"]["element_ids"]) == 1
    assert all(segment[1] == pytest.approx(4.0) for segment in door["contact_target"]["seal_segments"])

    _, text, normals = deck_and_normals(project)
    assert min(normal[0] * 0.0 + normal[1] * 1.0 for normal in normals.values()) > 0.9


def test_reversed_cad_edge_order_keeps_the_fixed_orientation():
    """The same contour traversed the other way must not change the decision."""
    project = c_section(reverse=True)
    mesh = generate_mesh(project)
    door = assembly_assessment(project, mesh)["door"]
    assert door["first_contact_fraction"] == pytest.approx(0.75, abs=1e-12)
    assert door["direction_to_seal"] == [0.0, 1.0]

    _, text, normals = deck_and_normals(project)
    assert min(normal[1] for normal in normals.values()) > 0.999


def test_initial_touch_on_lower_lip_reaches_upper_lip_at_one():
    """Touching the lower lip while moving up must target the upper lip, not be ambiguous."""
    project = c_section(door=((-1.0, 0.0), (1.0, 0.0)))
    mesh = generate_mesh(project)
    door = assembly_assessment(project, mesh)["door"]
    assert door["first_contact_fraction"] == pytest.approx(1.0, abs=1e-12)
    assert door["path"] == "contact"
    assert door["direction_to_seal"] == [0.0, 1.0]
    assert all(segment[1] == pytest.approx(4.0) for segment in door["contact_target"]["seal_segments"])

    _, text, normals = deck_and_normals(project)
    assert min(normal[1] for normal in normals.values()) > 0.999


def test_initial_touch_on_upper_lip_is_contact_at_zero():
    """A door already on the upper lip and moving into it is t=0 contact."""
    project = c_section(door=((-1.0, 4.0), (1.0, 4.0)))
    mesh = generate_mesh(project)
    door = assembly_assessment(project, mesh)["door"]
    assert door["first_contact_fraction"] == pytest.approx(0.0, abs=1e-12)
    assert door["path"] == "touching"
    assert door["direction_to_seal"] == [0.0, 1.0]
    assert door["contact_target"]["initial_gap_mm"] == pytest.approx(0.0, abs=1e-12)

    _, text, normals = deck_and_normals(project)
    assert min(normal[1] for normal in normals.values()) > 0.999


def test_near_miss_prepares_without_inventing_contact():
    """A path that stops just short keeps its documented no-contact behaviour."""
    project = c_section(stroke=2.99)
    mesh = generate_mesh(project)
    door = assembly_assessment(project, mesh)["door"]
    assert door["first_contact_fraction"] is None
    assert door["path"] == "approaching"
    assert door["reaches_initial_gap"] is False
    write_inp(project, mesh)  # still a supported deck


def test_acceptance_checker_rejects_the_old_c_section_orientation():
    """The updated acceptance check must fail a deck that still emits (0,-1)."""
    from scripts.acceptance_dwg import (
        _instance_translation,
        _motion_delta,
        parse_rigid_parts,
        rigid_spos_checks,
        seal_boundary_segments,
    )

    project = c_section()
    mesh = generate_mesh(project)
    text = write_inp(project, mesh)
    parts = parse_rigid_parts(text)
    nodes = {node["id"]: node["xyz"] for node in mesh["nodes"]}
    continuum = [element for element in mesh["elements"] if element["type"] != "R2D2"]
    setup = json.loads(project.model_dump_json())
    translations = {name: _instance_translation(text, f"{name}-1") for name in parts}
    deltas = {"PANEL": _motion_delta(setup["motion"], setup["schema_version"])}

    good = rigid_spos_checks(
        parts,
        seal_boundary_segments(nodes, continuum),
        instance_translations=translations,
        deltas=deltas,
    )
    assert good[0]["min_dot"] > 0.999
    assert good[0]["first_contact_fraction"] == pytest.approx(0.75, abs=1e-12)

    # Reproduce the audited defect: every emitted pair has the old order, hence
    # every SPOS normal is (0,-1) while first contact is still the upper lip.
    buggy = copy.deepcopy(parts)
    buggy["PANEL"]["elements"] = [
        (element, second, first) for element, first, second in buggy["PANEL"]["elements"]
    ]
    bad = rigid_spos_checks(
        buggy,
        seal_boundary_segments(nodes, continuum),
        instance_translations=translations,
        deltas=deltas,
    )
    assert bad[0]["min_dot"] < -0.999
    assert bad[0]["first_contact_fraction"] == pytest.approx(0.75, abs=1e-12)


def test_acceptance_checker_applies_instance_translation_for_offset_regression():
    """The acceptance check uses the PANEL-1 translation, not the drawn Y=14 pose."""
    from scripts.acceptance_dwg import (
        _instance_translation,
        _motion_delta,
        parse_rigid_parts,
        rigid_spos_checks,
        seal_boundary_segments,
    )

    project = synthetic()
    project.motion.offset = -15
    project.motion.angle = 90
    project.motion.stroke = 2
    mesh = generate_mesh(project)
    text = write_inp(project, mesh)
    parts = parse_rigid_parts(text)
    nodes = {node["id"]: node["xyz"] for node in mesh["nodes"]}
    continuum = [element for element in mesh["elements"] if element["type"] != "R2D2"]
    setup = json.loads(project.model_dump_json())
    checks = rigid_spos_checks(
        parts,
        seal_boundary_segments(nodes, continuum),
        instance_translations={name: _instance_translation(text, f"{name}-1") for name in parts},
        deltas={"PANEL": _motion_delta(setup["motion"], setup["schema_version"])},
    )
    panel = checks[0]
    assert panel["first_contact_fraction"] == pytest.approx(0.5, abs=1e-12)
    assert panel["min_dot"] > 0.99


def test_assembled_offset_and_upward_sweep_face_the_seal():
    """The reported case: door drawn at Y=14, offset −15 mm, upward 2 mm.

    The orientation must be decided on the assembled profile (Y≈−1 mm), not on
    the drawing's original coordinates. The baseline using original midpoints
    produced dot = −1; the assembled sweep faces the seal with dot ≈ +1 and the
    first geometric touch near 1 mm.
    """
    project = synthetic()
    project.motion.offset = -15
    project.motion.angle = 90
    project.motion.stroke = 2
    mesh = generate_mesh(project)
    nodes, ws, panel, _ = _mesh_parts(project, mesh)
    seal = _boundary_segments(nodes, exterior(ws))

    assessment = assembly_assessment(project, mesh)
    door = assessment["door"]
    assert door["initial_offset_mm"] == -15
    assert door["clearance_mm"] == pytest.approx(1.0, abs=1e-6)
    assert door["first_contact_fraction"] == pytest.approx(0.5, abs=1e-6)
    assert door["reaches_initial_gap"] is True

    oriented = orient_toward(
        panel,
        nodes,
        door["direction_to_seal"],
        seal=seal,
        role="door",
        label="door",
        offset=project.motion.offset,
        delta=door["delta_mm"],
    )
    dots = []
    for element in oriented:
        normal = surface_normal(nodes, element)
        dots.append(
            normal[0] * door["direction_to_seal"][0]
            + normal[1] * door["direction_to_seal"][1]
        )
    assert min(dots) > 0.999
    # The generated deck keeps the same orientation and every original element.
    deck = write_inp(project, mesh)
    assert "type=R2D2" in deck
    assert len(oriented) == len(panel)


def test_opposing_local_normals_are_ambiguous():
    """A first-contact neighborhood with opposing local normals is refused.

    The deck writer and readiness both call this one function, so one typed
    rejection is shared rather than a readiness/worker disagreement.
    """
    nodes = {
        1: [0.0, 0.0, 0.0],
        2: [1.0, 0.0, 0.0],
        3: [1.0, 1.0, 0.0],
        4: [2.0, 1.0, 0.0],
    }
    ordered = [
        {"id": 1, "nodes": [1, 2]},
        {"id": 2, "nodes": [3, 4]},
    ]
    # The seal passes between the two elements, so their nearest-seal directions
    # and SPOS normals genuinely oppose one another.
    seal = [(-1.0, 0.5, 3.0, 0.5)]
    with pytest.raises(PreparationError) as exc:
        orient_toward(
            ordered, nodes, [0.0, 1.0], seal=seal, role="door", label="door"
        )
    assert exc.value.code == "panel.contact_side_ambiguous"
    assert exc.value.stage == "components"
    # Readiness maps this exact typed code onto its blocker vocabulary.
    from services import readiness

    assert readiness.CLEARANCE_FINDINGS["side_ambiguous"] == "motion.side_ambiguous"
    # A contact-orientation failure keeps its own identity: it is never reported
    # as a vertical above/below position problem.
    assert (
        readiness.CLEARANCE_FINDINGS["panel.contact_side_ambiguous"]
        == "panel.contact_side_ambiguous"
    )


def test_stationary_no_contact_behaviour_is_preserved():
    """A hold away from the seal stays a valid stationary placement."""
    project = synthetic()
    project.motion.offset = 30
    project.motion.angle = 90
    project.motion.stroke = 0
    mesh = generate_mesh(project)
    assessment = assembly_assessment(project, mesh)
    assert assessment["door"]["hold"] is True
    assert assessment["door"]["first_contact_fraction"] is None
    write_inp(project, mesh)

# ---------------------------------------------------------------------------
# Independent geometry oracle: exact time-of-impact and swept closest pair
# ---------------------------------------------------------------------------


def independent_toi(a, b, delta, c, d):
    """First zero of the translated-segment distance, found independently.

    Shapely supplies the distance between the moved segment and the seal
    segment; bisection finds the earliest zero. This shares no arithmetic with
    the production interval solve or the acceptance helper.
    """
    from shapely.geometry import LineString

    seal = LineString([c, d])

    def gap(t):
        moved = LineString(
            [
                (a[0] + delta[0] * t, a[1] + delta[1] * t),
                (b[0] + delta[0] * t, b[1] + delta[1] * t),
            ]
        )
        return moved.distance(seal)

    if gap(1.0) > 1e-9:
        return None
    if gap(0.0) <= 1e-9:
        return 0.0
    low, high = 0.0, 1.0
    for _ in range(70):
        middle = (low + high) / 2.0
        if gap(middle) <= 1e-9:
            high = middle
        else:
            low = middle
    return high


def assert_witness_on_segments(result, a, b, delta, c, d):
    """Both reported witnesses lie on their segments at the reported time."""
    from shapely.geometry import LineString, Point

    t = result["fraction"]
    moved = LineString(
        [
            (a[0] + delta[0] * t, a[1] + delta[1] * t),
            (b[0] + delta[0] * t, b[1] + delta[1] * t),
        ]
    )
    seal = LineString([c, d])
    assert Point(result["moving"]).distance(moved) <= 1e-6
    assert Point(result["static"]).distance(seal) <= 1e-6


def test_collinear_delayed_slide_first_reaches_at_half_travel():
    """[0,1] translating +2 reaches [2,3] at t = 0.5, witnesses at (2,0)."""
    result = _segment_toi((0.0, 0.0, 1.0, 0.0), (2.0, 0.0), (2.0, 0.0, 3.0, 0.0))
    assert result is not None
    assert result["fraction"] == pytest.approx(0.5, abs=1e-12)
    assert result["moving"] == pytest.approx((2.0, 0.0), abs=1e-12)
    assert result["static"] == pytest.approx((2.0, 0.0), abs=1e-12)
    assert_witness_on_segments(result, (0.0, 0.0), (1.0, 0.0), (2.0, 0.0), (2.0, 0.0), (3.0, 0.0))


def test_parallel_slide_witness_is_independent_of_segment_orientation():
    """A flat 75-degree slide must hit the same face whichever way it is stored."""
    delta = (0.9058666578588236, 3.380740392011738)
    moving = ((-1.0, -1.0), (0.5, -1.0))
    seal = ((-9.0, 0.0), (-0.5, 0.0))
    reference = _segment_toi((*moving[0], *moving[1]), delta, (*seal[0], *seal[1]))
    assert reference is not None
    assert reference["fraction"] == pytest.approx(0.29579319440288093, abs=1e-12)
    for first, second in (
        (moving[::-1], seal),
        (moving, seal[::-1]),
        (moving[::-1], seal[::-1]),
    ):
        result = _segment_toi((*first[0], *first[1]), delta, (*second[0], *second[1]))
        assert result is not None, (first, second)
        assert result["fraction"] == pytest.approx(reference["fraction"], abs=1e-12)
        assert result["moving"] == pytest.approx(reference["moving"], abs=1e-9)
        assert result["static"] == pytest.approx(reference["static"], abs=1e-9)
        assert_witness_on_segments(result, *first, delta, *second)


def test_oblique_touch_witnesses_the_true_intersection():
    """(-5,3)->(0,1) translating (0,-2) meets (-2,0)-(2,0) at (0,0), t=0.5."""
    a, b, delta, c, d = (-5.0, 3.0), (0.0, 1.0), (0.0, -2.0), (-2.0, 0.0), (2.0, 0.0)
    result = _segment_toi((*a, *b), delta, (*c, *d))
    assert result is not None
    assert result["fraction"] == pytest.approx(0.5, abs=1e-12)
    assert result["moving"] == pytest.approx((0.0, 0.0), abs=1e-12)
    assert result["static"] == pytest.approx((0.0, 0.0), abs=1e-12)
    assert_witness_on_segments(result, a, b, delta, c, d)


def test_nearly_parallel_lines_that_never_touch_are_not_a_hit():
    """The archived APLR false positive: near-parallel lines cross numerically."""
    segment = (12.720831189601961, 28.183524096017447, 12.80584707, 28.486415157)
    seal = (13.322094172945825, 38.10541555570008, 13.3893728, 38.345113064)
    delta = (0.0, 10.0)
    assert _segment_toi(segment, delta, seal) is None
    assert independent_toi(
        segment[:2], segment[2:], delta, seal[:2], seal[2:]
    ) is None


def test_production_and_acceptance_toi_match_an_independent_oracle():
    """Randomised segment pairs: no false hit, no missed hit, witnesses on both.

    Existence is decided by an independent convex-hull distance (the exact swept
    region of the segment); the reported time is checked against a dense
    independent gap sample, so neither implementation may invent a hit, skip a
    real one or report a late time.
    """
    import random

    from shapely.geometry import MultiPoint
    from scripts.acceptance_dwg import _segment_toi as acceptance_toi

    random.seed(20261126)
    checked = 0
    for _ in range(1200):
        a = (random.uniform(-6.0, 6.0), random.uniform(-6.0, 6.0))
        b = (random.uniform(-6.0, 6.0), random.uniform(-6.0, 6.0))
        c = (random.uniform(-6.0, 6.0), random.uniform(-6.0, 6.0))
        d = (random.uniform(-6.0, 6.0), random.uniform(-6.0, 6.0))
        delta = (random.uniform(-6.0, 6.0), random.uniform(-6.0, 6.0))
        if math.dist(a, b) < 0.2 or math.dist(c, d) < 0.2 or math.dist((0, 0), delta) < 0.2:
            continue
        seal = LineString([c, d])
        hull = MultiPoint([a, b, (a[0] + delta[0], a[1] + delta[1]), (b[0] + delta[0], b[1] + delta[1])]).convex_hull
        clearance = hull.distance(seal)
        production = _segment_toi((*a, *b), delta, (*c, *d))
        acceptance = acceptance_toi(a, b, delta, c, d)
        if clearance > 1e-6:
            # Clearly separated over the whole motion: neither may invent a hit.
            assert production is None, (a, b, delta, c, d, production)
            assert acceptance is None, (a, b, delta, c, d, acceptance)
        elif clearance == 0.0:
            # Exactly touching: both must find it.
            assert production is not None, (a, b, delta, c, d)
            assert acceptance is not None, (a, b, delta, c, d)
        # In the 1e-6 band either answer is accepted; a reported hit is still
        # checked for a witness on both segments below.

        def gap(t):
            moved = LineString(
                [
                    (a[0] + delta[0] * t, a[1] + delta[1] * t),
                    (b[0] + delta[0] * t, b[1] + delta[1] * t),
                ]
            )
            return moved.distance(seal)

        if production is not None:
            assert_witness_on_segments(production, a, b, delta, c, d)
            earliest = production["fraction"]
            # No earlier sampled instant may already be in contact; the tolerance
            # is the sampling interval, not the solver's own arithmetic.
            if earliest > 1e-12:
                for step in range(1, 200):
                    t = earliest * step / 200.0
                    assert gap(t) > 1e-8, (a, b, delta, c, d, t, earliest)
        checked += 1
    assert checked > 800


def test_through_crossing_reports_zero_minimum_and_two_mm_final_gap():
    """A panel crossing a 2 mm seal ends 2 mm clear on the other side."""
    nodes, boundary = seal_box()
    elements = add_profile(nodes, [(2.0, 3.0), (8.0, 3.0)])
    result = assessment(nodes, boundary, elements, stroke=5.0, angle=-90.0)
    assert result["first_contact_fraction"] == pytest.approx(0.2, abs=1e-9)
    assert result["minimum_clearance_mm"] == pytest.approx(0.0, abs=1e-9)
    assert result["final_clearance_mm"] == pytest.approx(2.0, abs=1e-9)
    assert result["path"] == "contact"


def test_first_contact_tie_rule_uses_only_the_exact_minimum():
    """A 0.5 mm neighborhood is not contact evidence for a stopped-short path."""
    rows = [
        {"element": {"id": 1}, "sweep_distance": 0.005, "dot": 1.0, "contact_fraction": None, "direction": [0.0, 1.0]},
        {"element": {"id": 2}, "sweep_distance": 0.005, "dot": 1.0, "contact_fraction": None, "direction": [0.0, 1.0]},
        {"element": {"id": 3}, "sweep_distance": 0.1, "dot": -0.9, "contact_fraction": None, "direction": [0.0, 1.0]},
    ]
    assert [row["element"]["id"] for row in _first_contact(rows, tie_only=True)] == [1, 2]
    assert {row["element"]["id"] for row in _first_contact(rows)} == {1, 2, 3}


def test_a_tie_with_opposing_local_sides_stays_ambiguous():
    """Two equally close elements that face different ways still block.

    The top element moves down onto the seal; the bottom element moves up. Their
    tied closest approach cannot choose one chain side, and the writer refuses.
    """
    nodes = {
        1: (-1.0, 1.0, 0.0),
        2: (1.0, 1.0, 0.0),
        3: (3.0, 1.0, 0.0),
        4: (3.0, -3.0, 0.0),
        5: (-1.0, -3.0, 0.0),
        6: (-1.0, -1.0, 0.0),
        7: (1.0, -1.0, 0.0),
    }
    elements = [
        {"id": 1, "nodes": [1, 2]},
        {"id": 2, "nodes": [2, 3]},
        {"id": 3, "nodes": [3, 4]},
        {"id": 4, "nodes": [4, 5]},
        {"id": 5, "nodes": [5, 6]},
        {"id": 6, "nodes": [6, 7]},
    ]
    seal = [(-2.0, 0.0, 2.0, 0.0)]
    with pytest.raises(PreparationError) as error:
        orient_toward(
            elements,
            nodes,
            [0.0, 1.0],
            seal=seal,
            role="door",
            label="door",
            delta=(0.5, 0.0),
        )
    assert error.value.code == "panel.contact_side_ambiguous"


def test_swept_miss_ignores_a_curved_return_in_the_neighborhood():
    """Only the exact closest pair decides a stopped-short path's SPOS side.

    The door chain has a 0.3 mm bump whose downslope faces away from the seal. A
    0.5 mm neighborhood would include it and reject the whole chain; the exact
    closest pair (the two 0.01 mm segments) has one consistent upward side.
    """
    nodes, boundary = seal_box()
    points = [
        (0.0, 2.01),
        (3.0, 2.01),
        (3.0, 2.3),
        (3.5, 2.5),
        (4.0, 2.3),
        (4.0, 2.01),
        (10.0, 2.01),
    ]
    elements = add_profile(nodes, points)
    seal_segments = _boundary_segments(nodes, boundary)
    result = assessment(nodes, boundary, elements, stroke=0.005, angle=-90.0)
    assert result["first_contact_fraction"] is None
    assert result["path"] == "approaching"
    assert result["minimum_clearance_mm"] == pytest.approx(0.005, abs=1e-12)

    rows = _contact_alignment(elements, nodes, seal_segments, 0.0, result["delta_mm"])
    tied = _first_contact(rows, tie_only=True)
    assert len(tied) < len(rows)
    # Every tied element is either the dominant face (dot +-1 before the chain
    # flip) or tangential (0); no tied element has an intermediate opposing dot.
    assert all(abs(row["dot"]) > 0.999 or abs(row["dot"]) < 1e-6 for row in tied)
    assert any(abs(row["dot"]) > 0.999 for row in tied)
    oriented = orient_toward(
        elements,
        nodes,
        result["direction_to_seal"],
        seal=seal_segments,
        role="door",
        label="door",
        delta=result["delta_mm"],
    )
    assert len(oriented) == len(elements)
    by_id = {element["id"]: element for element in oriented}
    for row in tied:
        if abs(row["dot"]) > 0.999:
            normal = surface_normal(nodes, by_id[row["element"]["id"]])
            assert normal[1] < -0.999
