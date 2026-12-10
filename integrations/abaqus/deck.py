"""Supported 2-D vertical closing template. User strings never become INP keywords."""

from collections import defaultdict
from math import hypot, isfinite

from packages.engineering import fixture as fixtures
from packages.engineering.assembly import (
    COINCIDENCE_TOLERANCE_MM,
    CONTACT_UNCERTAINTY_MM,
    classify_placement,
    combine_directions,
    element_static_approach,
    initial_direction,
    material_domain,
    probe_step,
    swept_clearance,
)
from shapely.geometry import Point

from packages.engineering import motion as motion_policy

ELEMENT_SIZES = {"CPS3": 3, "CPS4": 4, "CPS4R": 4, "R2D2": 2}

# mm. A profile closer than this counts as touching. Anything deeper into the
# seal is a genuine initial penetration and is rejected, never clamped. The
# shared policy (and its uncertainty and mesh-boundary tiers) lives in
# ``packages.engineering.assembly`` so readiness, the writer and diagnostics use
# one value.
CLEARANCE_TOLERANCE = COINCIDENCE_TOLERANCE_MM


class PreparationError(ValueError):
    """A deck-preparation rejection with one shared, typed explanation.

    ``code`` is stable and localized by the browser; ``stage`` names the
    workflow stage that owns the repair and ``role`` the engineering role
    (``door``/``body``/``seal``) when the condition belongs to one. ``details``
    carries measured quantities only, never prose the caller has to parse.

    Readiness and the deck worker both raise and catch this type, so the app
    cannot say "Ready to prepare" for geometry the writer will refuse.
    """

    def __init__(self, code, message, *, stage="action", role=None, **details):
        super().__init__(message)
        self.code = code
        self.stage = stage
        self.role = role
        # The browser localizes ``label`` (door/body) in the structured params.
        # A typed rejection with a role always carries it so no raw ``{label}``
        # placeholder can reach the interface.
        if role is not None:
            details.setdefault("label", role)
        self.details = details


class ClearanceError(PreparationError):
    """A geometric clearance/motion rejection, owned by the Motion stage."""

    def __init__(self, code, message, **details):
        super().__init__(
            code,
            message,
            stage="motion",
            role=details.get("label"),
            **details,
        )


def scalar(value):
    value = float(value)
    if not isfinite(value):
        raise ValueError("Input data must contain only finite numbers.")
    return format(value, ".15g")


def set_lines(keyword, labels):
    labels = sorted(set(labels))
    if not labels:
        raise ValueError("An empty mesh set cannot define a solver assignment.")
    return [keyword] + [", ".join(map(str, labels[i : i + 16])) for i in range(0, len(labels), 16)]


def panel_order(panel, nodes, role="moving_panel", label="moving panel"):
    """Follow one open R2D2 chain and return its elements in walk order.

    This function is deliberately *only* topological. A curved panel may turn
    back in X, contain vertical portions, or have two endpoints with the same X;
    none of those change which element comes next in a degree-two open chain.
    Contact-side orientation is a separate decision made against the measured
    seal geometry (``orient_toward``), never by rejecting a local X reversal.

    The walk starts at the endpoint with the largest ``(x, y, label)`` to keep
    the historical door/body element order for straight profiles. Because the
    station axis used by Results is derived from the assembled ODB connectivity
    (lexicographic-minimum endpoint), reversing these element pairs later never
    moves a reported station.
    """
    neighbors = defaultdict(list)
    seen_elements = {}
    for element in panel:
        try:
            a, b = element["nodes"]
        except (KeyError, TypeError, ValueError) as exc:
            raise PreparationError(
                "panel.malformed_profile",
                f"The {label} profile has an element without two nodes.",
                stage="components",
                role=role,
                element=element.get("id"),
            ) from exc
        if a == b:
            raise PreparationError(
                "panel.degenerate_profile",
                f"The {label} profile element {element['id']} has repeated nodes.",
                stage="components",
                role=role,
                element=element["id"],
            )
        if element["id"] in seen_elements:
            raise PreparationError(
                "panel.repeated_element",
                f"The {label} profile repeats element {element['id']}; every original "
                "element must appear exactly once.",
                stage="components",
                role=role,
                element=element["id"],
            )
        seen_elements[element["id"]] = element
        first, second = nodes.get(a), nodes.get(b)
        if first is None or second is None:
            raise PreparationError(
                "panel.missing_coordinates",
                f"The {label} profile element {element['id']} refers to a node "
                "without coordinates.",
                stage="components",
                role=role,
                element=element["id"],
            )
        length = hypot(second[0] - first[0], second[1] - first[1])
        if length <= CLEARANCE_TOLERANCE:
            raise PreparationError(
                "panel.degenerate_profile",
                f"The {label} profile element {element['id']} has zero length.",
                stage="components",
                role=role,
                element=element["id"],
            )
        neighbors[a].append((b, element))
        neighbors[b].append((a, element))

    if not neighbors:
        raise PreparationError(
            "panel.missing_profile",
            f"The {label} profile has no elements.",
            stage="components",
            role=role,
        )

    # Disconnected islands and branches are actual topology defects with a
    # different repair from a curved (but valid) chain.
    reached = set()
    components = 0
    for start in sorted(neighbors):
        if start in reached:
            continue
        components += 1
        stack = [start]
        reached.add(start)
        while stack:
            node = stack.pop()
            for neighbour, _ in neighbors[node]:
                if neighbour not in reached:
                    reached.add(neighbour)
                    stack.append(neighbour)
    if components > 1:
        raise PreparationError(
            "panel.disconnected_profile",
            f"The {label} profile contains {components} disconnected chains; the "
            "template needs one connected open profile.",
            stage="components",
            role=role,
            components=components,
        )
    branched = sorted(node for node, adjacent in neighbors.items() if len(adjacent) > 2)
    if branched:
        raise PreparationError(
            "panel.branched_profile",
            f"The {label} profile branches at node {branched[0]}; the template needs "
            "one open chain without branches.",
            stage="components",
            role=role,
            node=branched[0],
            count=len(branched),
        )
    ends = sorted(
        (node for node, adjacent in neighbors.items() if len(adjacent) == 1),
        key=lambda node: (nodes[node][0], nodes[node][1], node),
    )
    if len(ends) != 2:
        raise PreparationError(
            "panel.closed_profile",
            f"The {label} profile is closed; the template needs one open chain with "
            "two endpoints.",
            stage="components",
            role=role,
            endpoints=len(ends),
        )

    current = ends[-1]
    previous = None
    ordered = []
    visited = set()
    while True:
        next_segment = [(n, e) for n, e in neighbors[current] if n != previous]
        if not next_segment:
            break
        n, element = next_segment[0]
        if element["id"] in visited:
            raise PreparationError(
                "panel.repeated_element",
                f"The {label} profile revisits element {element['id']}; every original "
                "element must appear exactly once.",
                stage="components",
                role=role,
                element=element["id"],
            )
        visited.add(element["id"])
        ordered.append(dict(element, nodes=[current, n]))
        previous, current = current, n
    if len(ordered) != len(panel):
        raise PreparationError(
            "panel.disconnected_profile",
            f"The {label} profile has {len(panel) - len(ordered)} element(s) outside "
            "its open chain.",
            stage="components",
            role=role,
        )
    _reject_self_intersection(ordered, nodes, role, label)
    return ordered


def _reject_self_intersection(ordered, nodes, role, label):
    """A self-intersecting moving profile has no single physical contact side."""
    from shapely.geometry import LineString

    points = [nodes[ordered[0]["nodes"][0]]] + [nodes[element["nodes"][1]] for element in ordered]
    line = LineString([(float(point[0]), float(point[1])) for point in points])
    if not line.is_simple:
        raise PreparationError(
            "panel.self_intersecting_profile",
            f"The {label} profile intersects itself; the template cannot assign one "
            "contact side along a self-crossing chain.",
            stage="components",
            role=role,
        )


def surface_normal(nodes, element):
    """Unit normal of the SPOS side of one R2D2 segment.

    Abaqus puts SPOS on the local-2 side, i.e. 90 degrees counter-clockwise
    from the node-1-to-node-2 direction in the XY plane. The tests verify the
    generated connectivity against this definition rather than trusting the
    ``SPOS`` keyword.
    """
    a, b = nodes[element["nodes"][0]], nodes[element["nodes"][1]]
    dx, dy = b[0] - a[0], b[1] - a[1]
    length = hypot(dx, dy)
    if length <= 0:
        raise ValueError("A rigid segment has zero length.")
    return (-dy / length, dx / length)


def orient_for_contact(ordered, side):
    """Order R2D2 connectivity so the SPOS side of every segment faces the seal.

    ``panel_order`` walks right-to-left, so SPOS faces down: correct for a door
    above the seal, wrong for a body below it. Reversing both the element order
    and each node pair turns the chain around without changing its node set or
    its element set, and leaves the body's SPOS side facing up toward the seal.
    """
    if side == "above":
        return ordered
    if side == "below":
        return [
            dict(element, nodes=[element["nodes"][1], element["nodes"][0]])
            for element in reversed(ordered)
        ]
    raise ValueError("Unsupported rigid profile contact side: " + str(side))


def mesh_parts(project, mesh):
    nodes, ws, panel, _ = _mesh_parts(project, mesh)
    return nodes, ws, panel


def _mesh_parts(project, mesh):
    nodes, ws, panel, body = _validated_elements(project, mesh)
    return (
        nodes, ws, panel_order(panel, nodes, role="door", label="door"),
        panel_order(body, nodes, role="body", label="body") if body else [],
    )


def _validated_elements(project, mesh):
    if project.dimension != "2D" or project.formulation != "plane_stress":
        raise PreparationError(
            "template.unsupported",
            "Only the 2D plane-stress closing template can generate a solver input.",
            stage="import",
        )
    if project.units != "N-mm-s-tonne":
        raise PreparationError(
            "template.units",
            "Confirm N-mm-s-tonne units before generating this input.",
            stage="import",
        )
    # Travel 0 is a valid hold; a nonzero travel is checked against the measured
    # contact side below, so the template never substitutes an epsilon motion.
    nodes = {n["id"]: n["xyz"] for n in mesh["nodes"]}
    if len(nodes) != len(mesh["nodes"]):
        raise PreparationError(
            "mesh.duplicate_node",
            "Duplicate mesh node label.",
            stage="mesh",
        )
    roles = {c.id: c.role for c in project.components}
    faces = {f.id: f for f in project.faces}
    materials = {m.id: m for m in project.materials}
    if "moving_panel" not in roles.values():
        raise PreparationError(
            "components.one_moving_panel",
            "Assign at least one door panel.",
            stage="components",
        )
    if any(role not in ("seal", "moving_panel", "vehicle_body") for role in roles.values()):
        raise PreparationError(
            "components.unsupported_role",
            "Assign each component the seal, door panel or body panel role.",
            stage="components",
        )
    ws, panel, body = [], [], []
    element_ids = set()
    for e in mesh["elements"]:
        node_ids = e["nodes"]
        kind = e["type"]
        if (
            kind not in ELEMENT_SIZES
            or len(node_ids) != ELEMENT_SIZES[kind]
            or len(set(node_ids)) != len(node_ids)
            or any(n not in nodes for n in node_ids)
            or e["id"] in element_ids
            or e["id"] <= 0
            or min(node_ids) <= 0
        ):
            raise PreparationError(
                "mesh.invalid_element",
                "Unsupported element type, duplicate label, or invalid connectivity.",
                stage="mesh",
                element=e.get("id"),
            )
        element_ids.add(e["id"])
        if kind == "R2D2":
            role = roles.get(e["component"])
            if role == "moving_panel":
                panel.append(e)
            elif role == "vehicle_body" and project.analysis.mode in ("body_then_door", "holding_force"):
                body.append(e)
            else:
                raise PreparationError(
                    "components.rigid_role",
                    "A rigid edge must belong to an analysed rigid profile.",
                    stage="components",
                )
        else:
            face = faces.get(e["entity"])
            if (
                face is None
                or roles.get(e["component"]) != "seal"
                or face.component != e["component"]
            ):
                raise PreparationError(
                    "mesh.invalid_region",
                    "Every continuum element must refer to a CAD region of its seal.",
                    stage="mesh",
                    element=e["id"],
                )
            # Rubber quadrilaterals are always reduced integration. A forged or
            # legacy mesh that reaches the writer as CPS4 is rejected rather
            # than silently relabelled.
            material = materials.get(face.material) if face.material else None
            if (
                kind == "CPS4"
                and material is not None
                and material.model in ("hyperfoam_test", "neo_hookean")
            ):
                raise PreparationError(
                    "mesh.integration_rule",
                    f"Rubber quadrilateral element {e['id']} is CPS4; rubber uses "
                    "reduced integration (CPS4R). Regenerate the mesh.",
                    stage="mesh",
                    element=e["id"],
                )
            if (
                kind == "CPS4R"
                and material is not None
                and getattr(material, "family", "polymer") == "metal"
            ):
                raise PreparationError(
                    "mesh.integration_rule",
                    f"Metal quadrilateral element {e['id']} is CPS4R; deformable metal uses "
                    "full integration (CPS4). Regenerate the mesh.",
                    stage="mesh",
                    element=e["id"],
                )
            points = [nodes[n] for n in node_ids]
            for i, point in enumerate(points):
                prev, nxt = points[i - 1], points[(i + 1) % len(points)]
                cross = (point[0] - prev[0]) * (nxt[1] - point[1]) - (point[1] - prev[1]) * (
                    nxt[0] - point[0]
                )
                if not isfinite(cross) or cross <= 0:
                    raise PreparationError(
                        "mesh.inverted_element",
                        "A seal element has inverted or degenerate connectivity.",
                        stage="mesh",
                        element=e["id"],
                    )
            ws.append(e)
    if not ws or not panel:
        raise PreparationError(
            "mesh.missing_part",
            "Both a deformable seal mesh and a moving rigid profile are required.",
            stage="mesh",
        )
    if project.analysis.mode == "body_then_door" and not body:
        raise PreparationError(
            "components.no_moving_body",
            "Body-then-door analysis needs a meshed moving body profile.",
            stage="components",
            role="body",
        )
    return nodes, ws, panel, body


def exterior(ws):
    sides = defaultdict(list)
    for e in ws:
        for i, n in enumerate(e["nodes"]):
            side = tuple(sorted((n, e["nodes"][(i + 1) % len(e["nodes"])])))
            sides[side].append((e["id"], i + 1))
    if any(len(entries) > 2 for entries in sides.values()):
        raise ValueError("Non-manifold seal mesh.")
    return {side: entries[0] for side, entries in sides.items() if len(entries) == 1}


def _segments(nodes, pairs):
    """Piecewise-linear segments as ``(x0, y0, x1, y1)`` with ``x0 <= x1``."""
    segments = []
    for first, second in pairs:
        a, b = nodes[first], nodes[second]
        x0, y0, x1, y1 = float(a[0]), float(a[1]), float(b[0]), float(b[1])
        if x0 > x1:
            x0, y0, x1, y1 = x1, y1, x0, y0
        segments.append((x0, y0, x1, y1))
    segments.sort()
    return segments


def _boundary_segments(nodes, boundary):
    """Exterior seal sides as left-to-right segments on the assembled mesh."""
    return _segments(nodes, list(boundary))


def _profile_segments(nodes, elements):
    """A rigid profile's FE surface as left-to-right segments."""
    return _segments(nodes, [element["nodes"] for element in elements])


def _height(segment, x, choose):
    """Y of one segment at ``x``; a vertical segment yields its extreme Y.

    A vertical seal side is a Y interval at a single X. The nearest point for a
    panel above is the top of that interval, so ``choose`` selects ``max`` for
    the minimum separation and ``min`` for the maximum.
    """
    x0, y0, x1, y1 = segment
    if x1 - x0 <= CLEARANCE_TOLERANCE:
        return choose(y0, y1)
    return y0 + (y1 - y0) * (x - x0) / (x1 - x0)


def _separation(profile, seal, label):
    """Extremes of ``profile_y - seal_y`` over the profiles' shared X range.

    ``minimum`` is the closest approach when the profile is above the seal and
    ``-maximum`` is the closest approach when it is below. No absolute value is
    taken: a profile drawn on the wrong side keeps a negative separation. Each
    difference is affine between segment endpoints, so its extreme lies at an
    endpoint of the overlap; sloped and curved FE segments are evaluated
    exactly at those endpoints.
    """
    if not profile or not seal:
        raise ClearanceError(
            "unsupported_geometry",
            f"The {label} profile or the seal boundary has no measurable surface.",
            label=label,
        )
    left = max(min(s[0] for s in profile), min(s[0] for s in seal))
    right = min(max(s[2] for s in profile), max(s[2] for s in seal))
    if right - left <= CLEARANCE_TOLERANCE:
        raise ClearanceError(
            "no_x_overlap",
            f"The {label} profile does not overlap the seal in X, so no vertical "
            "clearance can be measured.",
            label=label,
            overlap=round(max(0.0, right - left), 9),
        )
    minimum, maximum = float("inf"), float("-inf")
    for p in profile:
        for s in seal:
            low = max(p[0], s[0])
            high = min(p[2], s[2])
            if high < low - CLEARANCE_TOLERANCE:
                continue
            samples = (low,) if high - low <= CLEARANCE_TOLERANCE else (low, high)
            for x in samples:
                minimum = min(minimum, _height(p, x, min) - _height(s, x, max))
                maximum = max(maximum, _height(p, x, max) - _height(s, x, min))
    return minimum, maximum


def _profile_points(profile):
    """Sample points along the assembled profile, including segment midpoints.

    Retained for legacy vertical checks. Modern placement classification uses the
    exact material region in ``packages.engineering.assembly`` instead of sampled
    points, so a thin lip between samples can no longer be missed.
    """
    points = []
    for x0, y0, x1, y1 in profile:
        points.append((x0, y0))
        points.append(((x0 + x1) / 2.0, (y0 + y1) / 2.0))
    if profile:
        points.append((profile[-1][2], profile[-1][3]))
    return points


def _inside_material(points, seal, material=None):
    """True when any point lies strictly inside the rubber material region.

    ``seal`` is the exterior boundary linework; it is converted to a cached
    material region (outer boundaries minus cavities). A point exactly on the
    boundary is touching, not penetrating.
    """
    if material is None:
        material = material_domain(seal)
    for x, y in points:
        if _point_on_boundary(x, y, seal):
            continue
        if material.domain.contains(Point(x, y)):
            return True
    return False


def _assembled_side(profile, seal, minimum, maximum, label):
    """Assembled contact side, or a specific intersection/ambiguity rejection."""
    if minimum >= -CLEARANCE_TOLERANCE:
        return "above"
    if maximum <= CLEARANCE_TOLERANCE:
        return "below"
    # The profile has points on both sides of some exterior surface. If it
    # actually enters the material it is an initial penetration; a profile that
    # only lies between the upper and lower surfaces (for example inside a
    # cavity) has no unambiguous contact side.
    if _inside_material(_profile_points(profile), seal):
        depth = min(-minimum, maximum)
        raise ClearanceError(
            "initial_penetration",
            f"The {label} intersects the seal: {format(depth, '.6g')} mm initial "
            "penetration. Review its initial Y offset.",
            label=label,
            depth=round(depth, 9),
        )
    raise ClearanceError(
        "side_ambiguous",
        f"The {label} profile is neither clearly above nor below the seal, so its "
        "contact side is ambiguous. This template needs one vertical contact side.",
        label=label,
    )


def motion_direction(side):
    """Unit Y motion that moves a profile on ``side`` toward the seal."""
    if side == "above":
        return [0.0, -1.0]
    if side == "below":
        return [0.0, 1.0]
    raise ValueError("Unsupported rigid profile contact side: " + str(side))


def _require_motion_toward_seal(side, travel, label):
    # Zero travel is a hold: the panel keeps its assembled position for the
    # full positive step duration. Only a nonzero travel must point at the seal.
    if travel == 0:
        return
    if (side == "above" and travel < 0) or (side == "below" and travel > 0):
        return
    raise ClearanceError(
        "motion_away",
        f"The {label} travel moves away from the seal: this {label} is {side} the "
        f"seal, so its travel must be {'negative' if side == 'above' else 'positive'}.",
        label=label,
        side=side,
        travel=round(float(travel), 9),
    )


def clearance_report(nodes, boundary, panel, offset, travel=None, label="panel"):
    """Role-aware initial clearance of one rigid profile against the seal.

    The initial Y offset is applied *before* the side and the signed clearance
    are decided: the assembled placement is what the solver and the reader see.
    A horizontal body drawn above the seal and offset below it is therefore a
    valid bottom panel with a positive clearance, not a penetration. A profile
    that genuinely crosses the seal after its offset is reported as an initial
    penetration; an ambiguous side and a missing X overlap have their own
    errors. ``clearance`` is a positive separation convention for both sides.
    """
    profile = _profile_segments(nodes, panel)
    if offset:
        # A rigid translation along Y shifts every segment exactly; it also
        # decides the assembled side, so it cannot be applied afterwards.
        profile = [(x0, y0 + offset, x1, y1 + offset) for x0, y0, x1, y1 in profile]
    seal = _boundary_segments(nodes, boundary)
    minimum, maximum = _separation(profile, seal, label)
    side = _assembled_side(profile, seal, minimum, maximum, label)
    signed = minimum if side == "above" else -maximum
    if travel is not None:
        _require_motion_toward_seal(side, travel, label)
    return {"side": side, "clearance": max(0.0, signed), "direction": motion_direction(side)}


def vertical_gap(nodes, boundary, panel, offset):
    """Minimum positive vertical separation between assembled FE profiles.

    Compatibility wrapper for the door template. The sign follows the measured
    assembled side, so a profile below the seal reports the same positive
    clearance as one above it; it is not an absolute value.
    """
    return clearance_report(nodes, boundary, panel, offset)["clearance"]


def _closest_on_segment(px, py, segment):
    x0, y0, x1, y1 = segment
    dx, dy = x1 - x0, y1 - y0
    length2 = dx * dx + dy * dy
    if length2 <= CLEARANCE_TOLERANCE**2:
        return x0, y0
    t = ((px - x0) * dx + (py - y0) * dy) / length2
    t = max(0.0, min(1.0, t))
    return x0 + t * dx, y0 + t * dy


def _segment_distance(first, second):
    """Minimum Euclidean distance between two segments and its closest pair."""
    best = None
    for px, py, other in (
        (first[0], first[1], second),
        (first[2], first[3], second),
        (second[0], second[1], first),
        (second[2], second[3], first),
    ):
        cx, cy = _closest_on_segment(px, py, other)
        distance = hypot(px - cx, py - cy)
        if best is None or distance < best[0]:
            best = (distance, (px, py), (cx, cy))
    return best


# Fraction of the prescribed stroke that counts as the same first-contact instant.
# A flat face can produce many equal fractions; 1e-6 of a 4 mm stroke is 4e-6 mm,
# far below the mesh tolerance but wide enough for floating-point ties.
CONTACT_TIE_FRACTION = 1e-6
# A hit at or below this fraction is present in the initial pose, not reached by
# the prescribed motion.
CONTACT_INITIAL_FRACTION = 1e-9
# Pull the moving segment back by this fraction of the stroke before measuring
# the approaching side, so a corner/endpoint hit is measured in open space.
CONTACT_BACKOFF_FRACTION = 1e-6
# Tied hits within this much of the dominant motion alignment are the same
# contact face. A corner/side hit at a flat-face tie is far less aligned and is
# not allowed to make the whole contact ambiguous.
CONTACT_ALIGNMENT_TOLERANCE = 1e-3


def _cross(ax, ay, bx, by):
    return ax * by - ay * bx


def _unit(dx, dy):
    length = hypot(dx, dy)
    if length <= CLEARANCE_TOLERANCE:
        return None
    return [dx / length, dy / length]


def _segment_normal(segment):
    x0, y0, x1, y1 = segment
    return _unit(-(y1 - y0), x1 - x0)


def _translate_segment(segment, delta, fraction):
    dx, dy = delta
    return (
        segment[0] + dx * fraction,
        segment[1] + dy * fraction,
        segment[2] + dx * fraction,
        segment[3] + dy * fraction,
    )


def _point_on_boundary(x, y, seal, tolerance=CLEARANCE_TOLERANCE):
    """True when (x, y) lies on a seal boundary segment within tolerance."""
    for segment in seal:
        cx, cy = _closest_on_segment(x, y, segment)
        if hypot(x - cx, y - cy) <= tolerance:
            return True
    return False


def _segment_toi(segment, delta, seal_segment):
    """Earliest ``t`` in [0, 1] where a translated segment meets a seal segment.

    The prescribed translation is linear, so the earliest intersection is solved
    exactly instead of sampled. Parallel and non-parallel pairs are separate
    cases. The returned witnesses are the *actual* intersection point on both
    segments at that time; a witness is never the un-intersected start point.
    """
    ax, ay, bx, by = segment
    cx, cy, ex, ey = seal_segment
    e1x, e1y = bx - ax, by - ay
    e2x, e2y = ex - cx, ey - cy
    len1, len2 = hypot(e1x, e1y), hypot(e2x, e2y)
    if len1 <= CLEARANCE_TOLERANCE or len2 <= CLEARANCE_TOLERANCE:
        return None
    dx, dy = float(delta[0]), float(delta[1])
    den = _cross(e1x, e1y, e2x, e2y)
    if abs(den) > 1e-12 * max(1.0, len1 * len2):
        s0 = _cross(cx - ax, cy - ay, e2x, e2y)
        s1 = -_cross(dx, dy, e2x, e2y)
        u0 = _cross(cx - ax, cy - ay, e1x, e1y)
        u1 = -_cross(dx, dy, e1x, e1y)
        low, high = 0.0, 1.0
        low_value, high_value = (0.0, den) if den > 0 else (den, 0.0)
        for c0, c1 in ((s0, s1), (u0, u1)):
            if abs(c1) <= 1e-12 * max(1.0, abs(c0), abs(low_value), abs(high_value)):
                if not (low_value - 1e-9 <= c0 <= high_value + 1e-9):
                    return None
                continue
            first_t = (low_value - c0) / c1
            last_t = (high_value - c0) / c1
            if c1 < 0:
                first_t, last_t = last_t, first_t
            low = max(low, min(first_t, last_t))
            high = min(high, max(first_t, last_t))
        if high < low - 1e-9:
            return None
        t = min(1.0, max(0.0, low))
        if t > 1.0 + 1e-9:
            return None
        # Solve the intersection point at that time on both segments.
        wx = ax + t * dx - cx
        wy = ay + t * dy - cy
        u = -_cross(wx, wy, e1x, e1y) / den
        s = -_cross(wx, wy, e2x, e2y) / den
        result = {
            "fraction": t,
            "moving": (ax + s * e1x + t * dx, ay + s * e1y + t * dy),
            "static": (cx + u * e2x, cy + u * e2y),
            "method": "nonparallel",
        }
        # Nearly parallel segments make the line intersection ill-conditioned:
        # the two witnesses are then clamped to unrelated endpoints. A genuine
        # intersection has one point on both segments, so the witnesses coincide.
        if hypot(
            result["moving"][0] - result["static"][0],
            result["moving"][1] - result["static"][1],
        ) > CLEARANCE_TOLERANCE:
            return None
        return result
    # Parallel segments. Translation along the common direction closes a gap;
    # translation across it can only touch when the supporting lines coincide.
    dirx, diry = e2x / len2, e2y / len2
    nx, ny = -diry, dirx
    perp = (ax - cx) * nx + (ay - cy) * ny
    dperp = dx * nx + dy * ny
    ua = (ax - cx) * dirx + (ay - cy) * diry
    ub = (bx - cx) * dirx + (by - cy) * diry
    low_move, high_move = min(ua, ub), max(ua, ub)
    move = dx * dirx + dy * diry
    if abs(dperp) > 1e-12 * max(1.0, hypot(dx, dy)):
        t = -perp / dperp
        if t < -1e-9 or t > 1.0 + 1e-9:
            return None
        t = max(0.0, min(1.0, t))
    else:
        if abs(perp) > CLEARANCE_TOLERANCE:
            return None
        if abs(move) <= CLEARANCE_TOLERANCE:
            t = 0.0
        elif move > 0:
            t = (0.0 - high_move) / move
        else:
            t = (len2 - low_move) / move
        if t < -1e-9 or t > 1.0 + 1e-9:
            return None
        t = max(0.0, min(1.0, t))
    lo = low_move + t * move
    hi = high_move + t * move
    if hi < -CLEARANCE_TOLERANCE or lo > len2 + CLEARANCE_TOLERANCE:
        return None
    overlap_low = max(lo, 0.0)
    overlap_high = min(hi, len2)
    location = (overlap_low + overlap_high) / 2.0
    span = hi - lo
    if abs(span) <= 1e-15:
        s = 0.0
    else:
        fraction = (location - lo) / span
        # The projection along the seal direction may decrease with the moving
        # segment's own parameter. Its direction, not an assumed order, decides
        # which end of the overlap the parameter belongs to.
        if e1x * dirx + e1y * diry < 0:
            fraction = 1.0 - fraction
        s = max(0.0, min(1.0, fraction))
    moving = (ax + s * e1x + t * dx, ay + s * e1y + t * dy)
    static = (cx + location * dirx, cy + location * diry)
    if hypot(moving[0] - static[0], moving[1] - static[1]) > CLEARANCE_TOLERANCE:
        return None
    return {
        "fraction": t,
        "moving": moving,
        "static": static,
        "method": "parallel",
    }


def _swept_element_gap(element_segment, seal, delta, material=None):
    """Closest pair on the full moving element over its prescribed translation.

    The swept element is the convex hull of the element and its translated pose,
    exactly the region the R2D2 segment covers during the step. The returned
    direction points from that region toward the seal and is therefore the side
    SPOS must face for a near miss, without inventing contact.
    """
    from shapely.geometry import MultiPoint
    from shapely.ops import nearest_points

    x0, y0, x1, y1 = element_segment
    dx, dy = float(delta[0]), float(delta[1])
    swept = MultiPoint(
        [(x0, y0), (x1, y1), (x0 + dx, y0 + dy), (x1 + dx, y1 + dy)]
    ).convex_hull
    boundary = material.boundary if material is not None else _polyline(seal)
    on_swept, on_seal = nearest_points(swept, boundary)
    distance = on_swept.distance(on_seal)
    direction = _unit(on_seal.x - on_swept.x, on_seal.y - on_swept.y)
    return {
        "distance": float(distance),
        "on_swept": (float(on_swept.x), float(on_swept.y)),
        "on_seal": (float(on_seal.x), float(on_seal.y)),
        "direction": direction,
    }


def _surface_approach(element_segment, delta, seal_segment, seal, hit_point=None, material=None):
    """Direction from the element to the hit seal surface.

    The hit segment's tangent normal is the stable contact side at a face, a
    corner or an endpoint-only hit. A material probe on either side of the hit
    point decides which normal points out of the seal; the returned direction
    points from the element toward the seal (the direction SPOS must face).
    The witness vector is only a fallback for a degenerate probe or a wall so
    thin that both probes land inside the same material.
    """
    normal = _segment_normal(seal_segment)
    if normal is None:
        return None
    x0, y0, x1, y1 = element_segment
    mx, my = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    if hit_point is None:
        hit_point = _closest_on_segment(mx, my, seal_segment)
    hx, hy = float(hit_point[0]), float(hit_point[1])
    cx, cy, dx, dy = seal_segment
    seal_length = hypot(dx - cx, dy - cy)
    step = probe_step(seal_length)
    # At a segment endpoint the normal probe can land on the adjacent boundary
    # and be skipped as "on the boundary". Move the probe base a small distance
    # along this *seal* segment so the material side is well defined. Using the
    # moving element's tangent here would step the wrong way for a reversed
    # element pair.
    if seal_length > CLEARANCE_TOLERANCE:
        ex, ey = dx - cx, dy - cy
        parameter = ((hx - cx) * ex + (hy - cy) * ey) / (seal_length * seal_length)
        margin = min(0.49, step / seal_length)
        if parameter < margin:
            parameter = margin
        elif parameter > 1.0 - margin:
            parameter = 1.0 - margin
        hx, hy = cx + parameter * ex, cy + parameter * ey
    if material is None:
        material = material_domain(seal)
    plus = (hx + normal[0] * step, hy + normal[1] * step)
    minus = (hx - normal[0] * step, hy - normal[1] * step)
    inside_plus = material.domain.contains(Point(*plus))
    inside_minus = material.domain.contains(Point(*minus))
    if inside_plus and not inside_minus:
        return normal
    if inside_minus and not inside_plus:
        return [-normal[0], -normal[1]]
    # Degenerate or thin-seal probe: use the witness vector from the element.
    direction = _unit(hx - mx, hy - my)
    if direction is not None:
        return direction
    along = delta[0] * normal[0] + delta[1] * normal[1]
    if abs(along) <= CLEARANCE_TOLERANCE:
        return None
    return normal if along > 0 else [-normal[0], -normal[1]]


def _initial_touch_approach(element_segment, delta, seal_segment, seal, material=None):
    """Approach direction for a segment already touching the seal at t = 0."""
    x0, y0, x1, y1 = element_segment
    cx, cy = _closest_on_segment((x0 + x1) / 2.0, (y0 + y1) / 2.0, seal_segment)
    return _surface_approach(
        element_segment, delta, seal_segment, seal, (cx, cy), material
    )


def _approach_at_contact(
    element_segment, delta, fraction, seal_segment, seal, hit_point=None, material=None
):
    """Direction from the element to the hit seal surface just before contact."""
    backoff = min(CONTACT_BACKOFF_FRACTION, fraction / 2.0 if fraction > 0 else 0.0)
    before = _translate_segment(element_segment, delta, max(0.0, fraction - backoff))
    if hit_point is None:
        x0, y0, x1, y1 = before
        hit_point = _closest_on_segment(
            (x0 + x1) / 2.0, (y0 + y1) / 2.0, seal_segment
        )
    return _surface_approach(before, delta, seal_segment, seal, hit_point, material)


def _combine_directions(directions):
    """One deterministic direction, or an ambiguity when the hits oppose.

    The implementation is shared with the assembly module so contact-side
    combination never diverges between readiness, orientation and the deck.
    """
    return combine_directions(directions)


def _select_dominant_hits(hits, delta):
    """Pick the tied hits that belong to the dominant contact face.

    ``hits`` is ``[(seal_index, result, direction), ...]``. At a flat-face tie
    the end/corner segments are also touched at the same instant; their tangent
    normals are nearly perpendicular to the motion and must not make the whole
    contact ambiguous. The face with the largest alignment to the prescribed
    motion wins. Genuinely opposing faces at the same alignment stay ambiguous.
    """
    length = hypot(delta[0], delta[1])
    if length <= CLEARANCE_TOLERANCE:
        return [], True
    ux, uy = delta[0] / length, delta[1] / length
    scored = []
    for seal_index, result, direction in hits:
        if direction is None:
            continue
        alignment = abs(direction[0] * ux + direction[1] * uy)
        scored.append((alignment, seal_index, result, direction))
    if not scored:
        return [], True
    best = max(item[0] for item in scored)
    if best <= 1e-9:
        # No component along the motion, but a single (or consistently oriented)
        # side contact is still a valid contact side. Only genuinely opposing
        # tied faces remain ambiguous.
        selected = [(seal_index, result, direction) for _alignment, seal_index, result, direction in scored]
    else:
        selected = [
            (seal_index, result, direction)
            for alignment, seal_index, result, direction in scored
            if alignment >= best - CONTACT_ALIGNMENT_TOLERANCE
        ]
    _combined, ambiguous = _combine_directions([item[2] for item in selected])
    if ambiguous:
        return [], True
    return selected, False


def _segment_first_contact(profile_segments, seal_segments, delta, material=None):
    """Exact first contact of a translating segment list with the seal.

    Initial hits that move *into* the touched surface are a t = 0 contact.
    Initial hits that move away are ignored; the first new hit at t > 0 is the
    target (the lower-lip case). If there is no new hit, the path has no contact.
    Candidate pairs are prefiltered by the swept bounding box, so a large seal
    boundary does not multiply the exact segment solve by its full size.
    """
    if hypot(delta[0], delta[1]) <= CLEARANCE_TOLERANCE:
        return {"kind": "none", "fraction": None, "hits": [], "all": []}
    if material is None:
        material = material_domain(seal_segments)
    from shapely import STRtree
    from shapely.geometry import box

    seal_boxes = [
        box(min(s[0], s[2]), min(s[1], s[3]), max(s[0], s[2]), max(s[1], s[3]))
        for s in seal_segments
    ]
    tree = STRtree(seal_boxes) if seal_boxes else None
    all_hits = []
    for profile_index, profile_segment in enumerate(profile_segments):
        x0, y0, x1, y1 = profile_segment
        candidates = None
        if tree is not None:
            swept_box = box(
                min(x0, x1, x0 + delta[0], x1 + delta[0]),
                min(y0, y1, y0 + delta[1], y1 + delta[1]),
                max(x0, x1, x0 + delta[0], x1 + delta[0]),
                max(y0, y1, y0 + delta[1], y1 + delta[1]),
            )
            candidates = tree.query(swept_box)
        for seal_index, seal_segment in enumerate(seal_segments):
            if candidates is not None and seal_index not in candidates:
                continue
            result = _segment_toi(profile_segment, delta, seal_segment)
            if result is not None:
                all_hits.append((profile_index, seal_index, result))
    if not all_hits:
        return {"kind": "none", "fraction": None, "hits": [], "all": []}
    initial = [hit for hit in all_hits if hit[2]["fraction"] <= CONTACT_INITIAL_FRACTION]
    later = [hit for hit in all_hits if hit[2]["fraction"] > CONTACT_INITIAL_FRACTION]
    initial_into = []
    for profile_index, seal_index, result in initial:
        approach = _initial_touch_approach(
            profile_segments[profile_index],
            delta,
            seal_segments[seal_index],
            seal_segments,
            material,
        )
        if approach is not None and (
            delta[0] * approach[0] + delta[1] * approach[1] > CLEARANCE_TOLERANCE
        ):
            initial_into.append((profile_index, seal_index, result))
    if initial_into:
        return {"kind": "touching", "fraction": 0.0, "hits": initial_into, "all": all_hits}
    if later:
        fraction = min(hit[2]["fraction"] for hit in later)
        tied = [
            hit for hit in later if hit[2]["fraction"] <= fraction + CONTACT_TIE_FRACTION
        ]
        return {"kind": "contact", "fraction": fraction, "hits": tied, "all": all_hits}
    return {"kind": "none", "fraction": None, "hits": [], "all": all_hits}


def _element_contact_target(nodes, elements, seal, offset=0.0, delta=(0.0, 0.0), material=None):
    """First-contact target keyed by element, with the approach at contact time.

    ``element_approaches`` is per element's own first non-initial contact. For an
    element that belongs to the global first-contact set the global hit is used
    (so an initial touch that moves away does not win over the new contact).
    """
    if material is None:
        material = material_domain(seal)
    segments = []
    for element in elements:
        first = nodes[element["nodes"][0]]
        second = nodes[element["nodes"][1]]
        segments.append(
            (
                float(first[0]),
                float(first[1]) + offset,
                float(second[0]),
                float(second[1]) + offset,
            )
        )
    first = _segment_first_contact(segments, seal, delta, material)
    by_element = defaultdict(list)
    for profile_index, seal_index, result in first["all"]:
        by_element[profile_index].append((seal_index, result))
    target_hits_by_element = defaultdict(list)
    for profile_index, seal_index, result in first["hits"]:
        target_hits_by_element[profile_index].append((seal_index, result))
    target_ids = []
    for profile_index, _seal_index, _result in first["hits"]:
        element_id = elements[profile_index]["id"]
        if element_id not in target_ids:
            target_ids.append(element_id)
    approaches = {}
    for profile_index, hits in by_element.items():
        element_id = elements[profile_index]["id"]
        later = [(seal_index, result) for seal_index, result in hits if result["fraction"] > CONTACT_INITIAL_FRACTION]
        if element_id in target_ids:
            tied = target_hits_by_element[profile_index]
            fraction = first["fraction"]
            pairs = []
            if first["kind"] == "touching":
                for seal_index, _result in tied:
                    pairs.append(
                        (
                            seal_index,
                            _result,
                            _initial_touch_approach(
                                segments[profile_index],
                                delta,
                                seal[seal_index],
                                seal,
                                material,
                            ),
                        )
                    )
                fraction = 0.0
            else:
                for seal_index, result in tied:
                    pairs.append(
                        (
                            seal_index,
                            result,
                            _approach_at_contact(
                                segments[profile_index],
                                delta,
                                fraction,
                                seal[seal_index],
                                seal,
                                result["static"],
                                material,
                            ),
                        )
                    )
            selected, selection_ambiguous = _select_dominant_hits(pairs, delta)
            direction, combine_ambiguous = _combine_directions(
                [item[2] for item in selected]
            )
            approaches[element_id] = {
                "fraction": fraction,
                "direction": direction,
                "ambiguous": selection_ambiguous or combine_ambiguous,
                "initial_only": False,
                "target": True,
                "seal_segments": [seal[item[0]] for item in selected],
            }
        elif later:
            fraction = min(result["fraction"] for _seal_index, result in later)
            tied = [
                (seal_index, result)
                for seal_index, result in later
                if result["fraction"] <= fraction + CONTACT_TIE_FRACTION
            ]
            pairs = [
                (
                    seal_index,
                    result,
                    _approach_at_contact(
                        segments[profile_index],
                        delta,
                        fraction,
                        seal[seal_index],
                        seal,
                        result["static"],
                        material,
                    ),
                )
                for seal_index, result in tied
            ]
            selected, selection_ambiguous = _select_dominant_hits(pairs, delta)
            direction, combine_ambiguous = _combine_directions(
                [item[2] for item in selected]
            )
            approaches[element_id] = {
                "fraction": fraction,
                "direction": direction,
                "ambiguous": selection_ambiguous or combine_ambiguous,
                "initial_only": False,
                "target": False,
                "seal_segments": [seal[item[0]] for item in selected],
            }
        else:
            pairs = [
                (
                    seal_index,
                    _result,
                    _initial_touch_approach(
                        segments[profile_index], delta, seal[seal_index], seal, material
                    ),
                )
                for seal_index, _result in hits
            ]
            selected, selection_ambiguous = _select_dominant_hits(pairs, delta)
            direction, combine_ambiguous = _combine_directions(
                [item[2] for item in selected]
            )
            approaches[element_id] = {
                "fraction": 0.0,
                "direction": direction,
                "ambiguous": selection_ambiguous or combine_ambiguous,
                "initial_only": True,
                "target": False,
                "seal_segments": [seal[item[0]] for item in selected],
            }
    target_directions = [
        approaches[element_id]["direction"]
        for element_id in target_ids
        if element_id in approaches and approaches[element_id]["direction"] is not None
    ]
    if target_directions:
        # A flat-face tie also touches an end/corner element whose local normal
        # is tangential to the motion. Keep only the contact face most aligned
        # with the prescribed motion; genuinely opposing faces at the same
        # alignment remain ambiguous.
        length = hypot(float(delta[0]), float(delta[1]))
        if length > CLEARANCE_TOLERANCE:
            ux, uy = delta[0] / length, delta[1] / length
            scored = [
                (abs(direction[0] * ux + direction[1] * uy), direction)
                for direction in target_directions
            ]
            best = max(item[0] for item in scored)
            if best > 1e-9:
                target_directions = [
                    direction
                    for alignment, direction in scored
                    if alignment >= best - CONTACT_ALIGNMENT_TOLERANCE
                ]
    target_direction, target_ambiguous = _combine_directions(target_directions)
    ambiguous = target_ambiguous or any(
        approaches[element_id]["ambiguous"]
        for element_id in target_ids
        if element_id in approaches
    )
    return {
        "kind": first["kind"],
        "fraction": first["fraction"],
        "hits": first["hits"],
        "all_hits": first["all"],
        "element_ids": target_ids,
        "element_approaches": approaches,
        "direction": target_direction,
        "ambiguous": ambiguous,
    }


def _polyline(segments):
    """A multi-segment polyline for geometric distance and nearest-point work."""
    from shapely.geometry import MultiLineString

    return MultiLineString([[(s[0], s[1]), (s[2], s[3])] for s in segments])


def _side_from_direction(direction):
    """Describe where the profile sits relative to the seal surface it faces."""
    if direction is None:
        return None
    if abs(direction[1]) >= abs(direction[0]):
        # The seal lies below an "above" profile, so the direction points down.
        return "above" if direction[1] < 0 else "below"
    return "left" if direction[0] > 0 else "right"


def side_phrase(side):
    """Readable placement phrase for headings and diagnostics."""
    return {
        "above": "above the seal",
        "below": "below the seal",
        "left": "to the left of the seal",
        "right": "to the right of the seal",
    }.get(side, str(side))


def _initial_penetration_error(placement, label):
    """Typed initial material intersection with measured, non-fabricated details.

    The reported quantities are the intersecting panel length, the number of
    affected R2D2 elements and the deepest measured interior witness. No vertical
    "penetration depth" is invented for an arbitrary panel direction.
    """
    witness = placement.get("witness_mm") or [None, None]
    return ClearanceError(
        "initial_penetration",
        f"The {label} panel intersects the rubber material at its initial assembled "
        "position. Review the imported geometry or retained placement offset.",
        label=label,
        placement=placement.get("kind"),
        intersection_length_mm=round(float(placement.get("intersection_length_mm", 0.0)), 9),
        interior_depth_mm=round(float(placement.get("interior_depth_mm", 0.0)), 9),
        affected_elements=int(placement.get("affected_elements", 0)),
        witness_x_mm=witness[0],
        witness_y_mm=witness[1],
        tolerance_mm=placement.get("tolerance_mm"),
    )


def directional_motion_assessment(
    nodes, boundary, elements, motion, role, instance, label, reference=None
):
    """Stage B/C geometry for an arbitrary in-plane prescribed translation.

    Initial placement, the complete swept path and the first geometric contact
    are separate results. A profile beside the seal, a path that stops short, a
    tangential move or a move away from the seal is *reported*, never rejected:
    the deck writer can emit the prescribed motion, and readiness explains it as
    a non-blocking engineering warning. Genuine initial material penetration and
    an unresolvable seal-facing side remain typed blockers.
    """
    profile = _profile_segments(nodes, elements)
    offset = float(motion.offset)
    if offset:
        profile = [(x0, y0 + offset, x1, y1 + offset) for x0, y0, x1, y1 in profile]
    seal = _boundary_segments(nodes, boundary)
    if not profile or not seal:
        raise ClearanceError(
            "unsupported_geometry",
            f"The {label} profile or the seal boundary has no measurable surface.",
            label=label,
        )
    material = material_domain(seal)
    resolved = motion_policy.resolve(motion, 4)
    delta = resolved["delta"]
    stroke = resolved["stroke"]

    # Stage B: the assembled initial placement against undeformed rubber.
    placement = classify_placement(profile, material)
    if placement["kind"] == "penetrating":
        raise _initial_penetration_error(placement, label)

    # Stage D evidence: a touching panel has no nearest-point vector, so the
    # local material-facing boundary normal supplies the intended contact side.
    direction, direction_ambiguous, initial_witness = initial_direction(profile, material)
    if direction is None or direction_ambiguous:
        raise _ambiguous_error(
            None,
            role,
            label,
            placement=placement["kind"],
            witness_mm=initial_witness,
            initial_clearance_mm=placement.get("clearance_mm"),
        )
    initial_side = _side_from_direction(direction)
    initial_vector = direction

    # Stage C: exact first contact along the prescribed translation.
    target = _element_contact_target(
        nodes, elements, seal, offset, delta, material=material
    )
    contact = target["kind"] in ("contact", "touching")
    first_t = target["fraction"] if contact else None
    contact_direction = target["direction"] if contact else None
    if contact and (target["ambiguous"] or contact_direction is None):
        raise _ambiguous_error(target, role, label, placement=placement["kind"])
    contact_side = _side_from_direction(contact_direction)
    if contact:
        direction = contact_direction

    # Complete-path minimum separation, not an endpoint comparison: the closest
    # approach can occur midway and then separate again.
    sweep = swept_clearance(profile, material, delta)
    initial_clearance = float(placement["clearance_mm"])
    minimum_clearance = 0.0 if contact else float(sweep["minimum_mm"])
    # The final gap is a real measurement even when the path touched earlier: a
    # through-crossing can end clear on the other side, and reporting 0 would
    # invent a contact that no longer exists at the end of the stroke.
    final_clearance = float(sweep["final_mm"])
    reference_contact = None
    if (
        not contact
        and reference is not None
        and minimum_clearance <= NEAR_CONTACT_REFERENCE_MM
    ):
        # The FE boundary may differ from the drawing by the mesher's documented
        # bound. Re-measure this near miss on the canonical source geometry and
        # keep both values; the stroke and the step order are never changed.
        reference_contact = reference_near_contact(reference, label, delta)
    closest_pair = None
    if not contact:
        index = sweep.get("segment_index")
        closest_pair = {
            "distance_mm": minimum_clearance,
            "on_seal_mm": sweep["witness_mm"],
            "on_profile_mm": sweep.get("on_profile_mm"),
            "element": elements[index]["id"] if index is not None else None,
            "fraction": sweep["fraction"],
        }
    if stroke == 0:
        path = "hold"
    elif contact:
        path = "touching" if first_t == 0.0 else "contact"
    elif minimum_clearance < initial_clearance - CLEARANCE_TOLERANCE:
        path = "approaching"
    elif final_clearance > initial_clearance + max(
        CONTACT_UNCERTAINTY_MM, CLEARANCE_TOLERANCE
    ):
        path = "away"
    else:
        path = "tangential"

    side = initial_side if initial_side is not None else contact_side
    left = max(min(s[0] for s in profile), min(s[0] for s in seal))
    right = min(max(s[2] for s in profile), max(s[2] for s in seal))
    x_overlap = round(max(0.0, right - left), 9)

    contact_target = None
    nearest_surface_is_target = None
    if contact:
        element_segments = {}
        for element in elements:
            first = nodes[element["nodes"][0]]
            second = nodes[element["nodes"][1]]
            element_segments[element["id"]] = (
                float(first[0]),
                float(first[1]) + offset,
                float(second[0]),
                float(second[1]) + offset,
            )
        gaps = []
        witness = None
        hit_segments = []
        for profile_index, seal_index, _result in target["hits"]:
            element_id = elements[profile_index]["id"]
            element_segment = element_segments[element_id]
            gaps.append(_segment_distance(element_segment, seal[seal_index])[0])
            if tuple(seal[seal_index]) not in hit_segments:
                hit_segments.append(tuple(seal[seal_index]))
            if witness is None:
                if first_t > 0:
                    before = _translate_segment(
                        element_segment, delta, max(0.0, first_t - CONTACT_BACKOFF_FRACTION)
                    )
                    _distance, _on_element, on_seal = _segment_distance(
                        before, seal[seal_index]
                    )
                    witness = [on_seal[0], on_seal[1]]
                else:
                    x0, y0, x1, y1 = element_segment
                    cx, cy = _closest_on_segment(
                        (x0 + x1) / 2.0, (y0 + y1) / 2.0, seal[seal_index]
                    )
                    witness = [cx, cy]
        contact_target = {
            "element_ids": target["element_ids"],
            "seal_segments": [list(segment) for segment in hit_segments],
            "approach": contact_direction,
            "fraction": first_t,
            "travel_mm": first_t * hypot(delta[0], delta[1]),
            "initial_gap_mm": min(gaps) if gaps else None,
            "witness_mm": witness,
        }
        same_distance = (
            contact_target["initial_gap_mm"] is not None
            and abs(initial_clearance - contact_target["initial_gap_mm"])
            <= max(1e-6, 1e-3 * max(initial_clearance, contact_target["initial_gap_mm"]))
        )
        same_direction = (
            initial_witness is None
            or contact_direction is None
            or (
                initial_vector[0] * contact_direction[0]
                + initial_vector[1] * contact_direction[1]
                > 0.99
            )
        )
        nearest_surface_is_target = bool(same_distance and same_direction)

    # A zero stroke is a hold: report the assembled role direction (the way the
    # panel faces the seal) rather than an arbitrary draft angle.
    if stroke == 0:
        shown_direction = direction
        shown_angle = motion_policy.angle_of(direction)
    else:
        shown_direction = motion_policy.unit_vector(resolved["angle"])
        shown_angle = resolved["angle"]
    return {
        "role": role,
        "instance": instance,
        "side": side,
        "direction": shown_direction,
        "direction_to_seal": direction,
        "angle_deg": shown_angle,
        "stroke_mm": stroke,
        "delta_mm": delta,
        "initial_offset_mm": offset,
        "clearance_mm": max(0.0, initial_clearance),
        "travel_mm": delta[1],
        "duration_s": motion.duration,
        "hold": stroke == 0,
        "first_contact_fraction": first_t,
        "closest_after_mm": minimum_clearance,
        # True when the prescribed path reaches the seal, including a panel that
        # is already touching at t = 0 (a hold with zero initial clearance).
        "reaches_initial_gap": first_t is not None
        or initial_clearance <= CLEARANCE_TOLERANCE,
        "path": path,
        "legacy": False,
        # Structured Stage B/C results consumed by readiness and diagnostics.
        "placement_kind": placement["kind"],
        "initial_clearance_mm": initial_clearance,
        "minimum_clearance_mm": minimum_clearance,
        "final_clearance_mm": final_clearance,
        "minimum_clearance_fraction": None if contact else sweep["fraction"],
        "clearance_witness_mm": initial_witness or placement.get("witness_mm"),
        "x_overlap_mm": x_overlap,
        "tangential": path == "tangential",
        "uncertainty_mm": CONTACT_UNCERTAINTY_MM,
        "assessment_basis": "undeformed_reference",
        "contact_side": contact_side,
        "initial_side": initial_side,
        "initial_direction_to_seal": initial_vector,
        "contact_target": contact_target,
        "nearest_surface_is_target": nearest_surface_is_target,
        # A separated path's exact closest pair over the full motion, in model
        # coordinates. It is the measured gap the warning and marker report.
        "closest_pair": closest_pair,
        "reference_near_contact": reference_contact,
        "reference_uncertainty_mm": NEAR_CONTACT_REFERENCE_MM,
    }


def motion_assessment(
    nodes, boundary, elements, motion, role, instance, label, schema_version=3, reference=None
):
    """Clearance, assembled side, direction and hold/gap reach for one profile."""
    if schema_version >= 4:
        return directional_motion_assessment(
            nodes, boundary, elements, motion, role, instance, label, reference=reference
        )
    # Zero travel is a hold and has no direction check; measuring it here must
    # not be reported as motion away from the seal.
    report = clearance_report(
        nodes, boundary, elements, motion.offset, motion.travel or None, label
    )
    return {
        "role": role,
        "instance": instance,
        "side": report["side"],
        "direction": report["direction"],
        "initial_offset_mm": motion.offset,
        "clearance_mm": report["clearance"],
        "travel_mm": motion.travel,
        "duration_s": motion.duration,
        "hold": motion.travel == 0,
        # Necessary to cross the measured gap, never a guarantee of contact.
        "reaches_initial_gap": motion.travel != 0
        and abs(motion.travel) >= report["clearance"],
        "angle_deg": motion_policy.legacy_angle(motion.travel),
        "stroke_mm": abs(motion.travel),
        "delta_mm": [0.0, motion.travel],
        "first_contact_fraction": None,
        "path": "hold" if motion.travel == 0 else "prescribed",
        "legacy": True,
        # Legacy signed-Y motion keeps its vertical assessment. The complete-path
        # and arbitrary-direction quantities only exist for schema 4 and later.
        "placement_kind": "separated" if report["clearance"] > CLEARANCE_TOLERANCE else "touching",
        "initial_clearance_mm": report["clearance"],
        "minimum_clearance_mm": None,
        "final_clearance_mm": None,
        "minimum_clearance_fraction": None,
        "clearance_witness_mm": None,
        "x_overlap_mm": None,
        "tangential": False,
        "contact_side": report["side"],
        "initial_side": report["side"],
        "assessment_basis": "legacy_vertical_reference",
        "conditional_on_previous_deformation": False,
    }


def assembly_assessment(project, mesh):
    """Door and body clearance, contact side and motion direction on one mesh.

    Pure geometry on a queued mesh: no deck, artifact or solver state is
    written. Raises :class:`ClearanceError` for a real geometric rejection so
    the caller can report the same condition the deck writer enforces.
    """
    if project.is_holding:
        from .holding import assess
        return assess(project, mesh)
    if mesh.get("component_instances"):
        from .multiple import assess
        return assess(project, mesh)
    nodes, ws, panel, body = _mesh_parts(project, mesh)
    boundary = exterior(ws)
    two_step = project.analysis.mode == "body_then_door"
    basis = (
        "two_step_undeformed_reference" if two_step else "door_only_undeformed_reference"
    )
    seal_segments = _boundary_segments(nodes, boundary) if project.schema_version >= 4 else None
    source = reference_surfaces(project) if seal_segments is not None else None
    result = {
        "door": None,
        "body": None,
        "issues": [],
        "basis": basis,
        "mode": project.analysis.mode,
        "schema_version": project.schema_version,
        "reference_uncertainty_mm": NEAR_CONTACT_REFERENCE_MM,
    }
    roles = [("door", panel, project.motion, "PANEL-1", "door")]
    if body:
        roles.append(("body", body, project.motion.body, "BODY-1", "body"))
    for role, elements, motion, instance, label in roles:
        try:
            assessment = motion_assessment(
                nodes,
                boundary,
                elements,
                motion,
                role=role,
                instance=instance,
                label=label,
                schema_version=project.schema_version,
                reference=source,
            )
            if seal_segments is not None:
                # The deck writer refuses an ambiguous seal-facing side with the
                # same typed code. Readiness runs this exact check, so it can
                # never say "Ready to prepare" for a surface the writer rejects.
                orient_toward(
                    elements,
                    nodes,
                    assessment["direction_to_seal"],
                    seal=seal_segments,
                    role=role,
                    label=label,
                    offset=motion.offset,
                    delta=assessment["delta_mm"],
                    reference=(
                        {"seal": source["seal"], "profile": source[label]}
                        if source and source.get(label)
                        else None
                    ),
                )
            if role == "door" and two_step:
                # Step 1 can deform the seal before the door moves, so the door
                # prediction is against the undeformed reference only.
                assessment["assessment_basis"] = "undeformed_reference_conditional"
                assessment["conditional_on_previous_deformation"] = True
            else:
                assessment["assessment_basis"] = "undeformed_reference"
                assessment["conditional_on_previous_deformation"] = False
            result[role] = assessment
        except PreparationError as exc:
            # A door rejection must not hide valid body measurements, and vice
            # versa. Independent findings are retained in deterministic order.
            issue_details = dict(exc.details)
            issue_details.setdefault("label", label)
            result["issues"].append(
                {
                    "code": exc.code,
                    "stage": exc.stage,
                    "role": exc.role or role,
                    "label": label,
                    "message": str(exc),
                    "details": issue_details,
                }
            )
    if result["issues"]:
        # Compatibility fields for existing consumers: the first issue is the
        # aggregate code/error. ``issues`` carries every independent blocker.
        first = result["issues"][0]
        result.update(
            code=first["code"],
            stage=first["stage"],
            role=first["role"],
            error=first["message"],
            details=first["details"],
        )
    return result


def _table(rows):
    return [", ".join(scalar(value) for value in row) for row in rows]


def _hyperfoam_lines(block):
    """Emit one ``*Hyperfoam`` card exactly as its registered source defines it.

    Test-data input keeps the supplied columns; lateral nominal strain is written
    only when the source says it was measured, never because a storage column was
    zero-filled. Direct coefficients keep their modulus time basis.
    """
    options = [f"n={block.n}"]
    if block.moduli == "INSTANTANEOUS":
        options.append("moduli=INSTANTANEOUS")
    if block.test_data:
        options.append("test data input")
    if block.poisson is not None:
        options.append(f"poisson={scalar(block.poisson)}")
    lines = ["*Hyperfoam, " + ", ".join(options)]
    if block.test_data:
        lines.append("*Uniaxial Test Data")
        return lines + _table(block.uniaxial)
    # The registered row is already in keyword order: mu_1, alpha_1, ...,
    # mu_N, alpha_N, nu_1 ... nu_N. Abaqus reads at most eight values per data
    # line, so the row is packed, not reordered (verified against CAE 2024).
    emitted = []
    for row in block.table:
        for start in range(0, len(row), 8):
            emitted.append(", ".join(scalar(value) for value in row[start : start + 8]))
    return lines + emitted


def _mullins_definition(definition):
    """Map the registered source token to the Abaqus ``*Mullins Effect`` options.

    CAE 2024's material editor stores the direct Ogden-Roxburgh constants as
    "CONSTANTS", but its keyword reader rejects a ``DEFINITION`` parameter on this
    option (verified with writeInput/import): the constants form is the bare
    keyword, and only test-data input adds a parameter.
    """
    return {
        "CONSTANTS": "",
        "TEST_DATA": "test data input",
        "EXPONENTIAL": "definition=EXPONENTIAL",
        "SLOW_DECAY": "definition=SLOW DECAY",
        "USER": "definition=USER",
    }.get(definition, "")


def _hyperelastic_lines(block):
    name = {
        "MARLOW": "marlow",
        "YEOH": "yeoh",
        "OGDEN": "ogden",
        "POLYNOMIAL": "polynomial",
        "NEO_HOOKE": "neo hooke",
    }[block.type]
    options = [name]
    if block.type in ("OGDEN", "POLYNOMIAL") and block.n != 1:
        options.append(f"n={block.n}")
    if block.moduli_time_scale == "INSTANTANEOUS":
        options.append("moduli=INSTANTANEOUS")
    if block.test_data:
        options.append("test data input")
    lines = ["*Hyperelastic, " + ", ".join(options)]
    if block.test_data:
        lines.append("*Uniaxial Test Data")
        return lines + _table(block.uniaxial)
    return lines + _table(block.table)


def material_cards(material, name, *, require_density=True):
    """Emit the exact submitted material definition.

    A card registered from a CAE library reproduces its source law, options,
    active columns and every numerical row. Missing inputs are refused by name
    instead of being substituted; a registered card alone is never evidence that
    its law is complete for this procedure.
    """
    if require_density and (material.density is None or material.density <= 0):
        raise ValueError(
            f"Material {material.name!r} has no density. Add a density in a new "
            "registered library version before preparing an implicit-dynamics deck."
        )
    lines = [f"*Material, name={name}"]
    if material.density is not None:
        lines.extend(["*Density", scalar(material.density)])
    if material.model == "linear_elastic":
        if (
            material.young is None
            or material.poisson is None
            or not (-1 < material.poisson < 0.5)
            or material.young <= 0
        ):
            raise ValueError("Elastic material requires E > 0 and -1 < Poisson ratio < 0.5.")
        lines += ["*Elastic", f"{scalar(material.young)}, {scalar(material.poisson)}"]
    elif material.model == "hyperfoam_test":
        if len(material.test_data) < 3:
            raise ValueError(
                "Supply at least three uniaxial stress, axial strain and lateral strain samples."
            )
        lines += ["*Hyperfoam, N=1, test data input", "*Uniaxial Test Data"]
        lines.extend(", ".join(map(scalar, row)) for row in material.test_data)
    elif material.model == "neo_hookean":
        # Abaqus/Standard 2024 compressible neo-Hookean: C10 in MPa and D1 in
        # MPa^-1 on one data line. D1 > 0 keeps the law compressible.
        if material.c10 is None or material.d1 is None or material.c10 <= 0 or material.d1 <= 0:
            raise ValueError(
                "A compressible neo-Hookean card needs C10 (MPa) and D1 (MPa^-1), both > 0."
            )
        lines += ["*Hyperelastic, neo Hooke", f"{scalar(material.c10)}, {scalar(material.d1)}"]
    elif material.model == "cae_law":
        if not material.structural_law:
            raise ValueError(
                f"Material {material.name!r} has no structural law; only thermal data is "
                "registered. Add an elastic, hyperelastic or hyperfoam law in a new version."
            )
        if material.young is not None and material.poisson is not None:
            lines += ["*Elastic", f"{scalar(material.young)}, {scalar(material.poisson)}"]
        if material.hyperfoam:
            lines += _hyperfoam_lines(material.hyperfoam)
        if material.hyperelastic:
            lines += _hyperelastic_lines(material.hyperelastic)
        if material.viscoelastic:
            options = ["time=" + material.viscoelastic.time]
            lines += ["*Viscoelastic, " + ", ".join(options)]
            lines += _table(material.viscoelastic.table)
        if material.mullins:
            suffix = _mullins_definition(material.mullins.definition)
            lines += ["*Mullins Effect" + (", " + suffix if suffix else "")]
            lines += _table(material.mullins.table)
        if material.plastic:
            lines += [f"*Plastic, hardening={material.plastic.hardening}"]
            lines += _table(material.plastic.table)
        if material.thermal:
            if material.thermal.conductivity:
                lines += ["*Conductivity"] + _table(material.thermal.conductivity)
            if material.thermal.specific_heat:
                lines += ["*Specific Heat"] + _table(material.thermal.specific_heat)
    else:
        raise ValueError("Unsupported material model.")
    return lines


def fixed_nodes(project, mesh, fixture):
    """Return the fixed seal node labels from a reviewed mesh node set.

    ``fixture`` is the list of instance-qualified labels reviewed on this exact
    mesh. ``None`` keeps the editable legacy path: the stored CAD-edge mounting
    selection is resolved to nodes of the known mesh.
    """
    if fixture is None:
        selection = next(
            (s for s in project.selections if s.id == project.mounting.selection), None
        )
        if not selection or not selection.entities:
            raise ValueError(
                "Select the fixed weatherstrip nodes, or a mounting boundary, "
                "before generating the input."
            )
        try:
            labels = fixtures.from_edges(mesh, selection.entities)
        except ValueError as exc:
            raise ValueError(str(exc)) from exc
        nodes = [int(label.split(":")[1]) for label in labels]
    else:
        labels = fixtures.normalize(fixture, mesh)
        if not labels:
            raise ValueError(
                "Select at least one fixed weatherstrip node before preparing the input deck."
            )
        nodes = [int(label.split(":")[1]) for label in labels]
    deformable = fixtures.deformable_nodes(mesh)
    stray = sorted(set(nodes) - deformable)
    if stray:
        raise ValueError(
            "Fixed nodes must belong to the deformable weatherstrip: "
            + ", ".join(map(str, stray[:8]))
            + "."
        )
    return nodes


def _reverse_chain(ordered):
    """Turn a chain around without changing any node or element identity."""
    return [
        dict(element, nodes=[element["nodes"][1], element["nodes"][0]])
        for element in reversed(ordered)
    ]


def _contact_alignment(ordered, nodes, seal, offset=0.0, delta=None, target=None):
    """Signed local alignment of every SPOS normal with its contact-time surface.

    For a prescribed sweep each element is measured at its own exact first
    contact: the direction comes from the witness on the seal segment actually
    hit just before touch, not from the nearest surface in the undeformed pose.
    The persisted placement offset is applied. A static call (``delta`` absent
    or zero) keeps the historical nearest-point measurement.
    """
    from shapely.geometry import LineString, Point
    from shapely.ops import nearest_points

    seal_geom = _polyline(seal)
    material = material_domain(seal)
    swept = delta is not None and hypot(float(delta[0]), float(delta[1])) > CLEARANCE_TOLERANCE
    if swept and target is None:
        target = _element_contact_target(nodes, ordered, seal, offset, delta, material)
    contact_target = target is not None and target["kind"] in ("contact", "touching")
    rows = []
    for element in ordered:
        first = nodes[element["nodes"][0]]
        second = nodes[element["nodes"][1]]
        placed = Point(
            (first[0] + second[0]) / 2.0, (first[1] + second[1]) / 2.0 + offset
        )
        distance = placed.distance(seal_geom)
        sweep_distance = distance
        contact_fraction = None
        direction = None
        ambiguous = False
        hit_segments = []
        witness = None
        if swept:
            segment = (
                float(first[0]),
                float(first[1]) + offset,
                float(second[0]),
                float(second[1]) + offset,
            )
            info = (
                target["element_approaches"].get(element["id"]) if target is not None else None
            )
            if contact_target:
                end = (placed.x + delta[0], placed.y + delta[1])
                path = LineString([(placed.x, placed.y), end])
                sweep_distance = path.distance(seal_geom)
                if info is not None:
                    if not info.get("initial_only"):
                        contact_fraction = info["fraction"]
                    direction = info["direction"]
                    ambiguous = info["ambiguous"]
                    hit_segments = info.get("seal_segments", [])
                if direction is None and distance > CLEARANCE_TOLERANCE:
                    on_profile, on_seal = nearest_points(placed, seal_geom)
                    dx, dy = on_seal.x - on_profile.x, on_seal.y - on_profile.y
                    direction = _unit(dx, dy)
            else:
                # A separated path has no first contact. Its closest pair is
                # measured on the whole moving element over the prescribed
                # translation, never on the midpoint path alone; that pair also
                # supplies the side the oriented chain must face.
                gap = _swept_element_gap(segment, seal, delta, material)
                sweep_distance = gap["distance"]
                direction = gap["direction"]
                ambiguous = direction is None
                witness = list(gap["on_seal"])
        else:
            # A stationary (or zero-clearance) profile: the nearest-point vector
            # is undefined exactly at contact, so the local material-facing
            # boundary normal supplies the seal-facing side.
            segment = (
                float(first[0]),
                float(first[1]) + offset,
                float(second[0]),
                float(second[1]) + offset,
            )
            direction, ambiguous = element_static_approach(segment, material)
            # The static side decision only needs the direction. Material-facing
            # boundary segments are not needed here, and scanning the whole seal
            # for every element made a default body hold readiness take 15 s.
        normal = surface_normal(nodes, element)
        dot = (
            0.0
            if direction is None
            else normal[0] * direction[0] + normal[1] * direction[1]
        )
        rows.append(
            {
                "element": element,
                "distance": distance,
                "sweep_distance": sweep_distance,
                "contact_fraction": contact_fraction,
                "direction": direction,
                "dot": dot,
                "ambiguous": ambiguous,
                "seal_segments": hit_segments,
                "witness": witness,
            }
        )
    return rows


# mm. The predicted first-contact neighborhood: elements within this distance of
# the closest element. Static callers use it; a swept contact uses the exact
# first-contact tie and a separated path uses only its exact closest pair.
CONTACT_NEIGHBORHOOD_MM = 0.5
# mm. Two elements at the same closest swept approach are the same contact face.
MISS_TIE_MM = 1e-6

# mm. A separated path closer than the mesher's documented boundary bound is
# re-measured on the canonical drawing geometry, because the FE boundary may
# differ from the source curve by up to that amount.
NEAR_CONTACT_REFERENCE_MM = 0.02


def reference_surfaces(project, component=None):
    """Canonical source boundary and rigid profiles in the assembled pose.

    The FE mesh is the solver's geometry; this is the drawing's geometry. It is
    used only to re-measure a near miss whose clearance is inside the mesh error
    budget, and to resolve a side the FE closest pair cannot. Shared material
    interfaces are excluded exactly like the FE exterior surface.
    """
    from packages.engineering.geometry import sample_edges

    samples = sample_edges(project)
    faces_at_edge = defaultdict(list)
    for face in project.material_regions:
        for loop in face.loops:
            for token in loop:
                faces_at_edge[token.lstrip("-")].append(face.id)
    seal = []
    for face in project.material_regions:
        for loop in face.loops:
            for token in loop:
                edge_id = token.lstrip("-")
                if len(faces_at_edge[edge_id]) > 1:
                    continue  # bonded material interface, not an exterior surface
                curve = samples[edge_id]
                if token.startswith("-"):
                    curve = curve[::-1]
                for first, second in zip(curve, curve[1:]):
                    seal.append((first[0], first[1], second[0], second[1]))
    roles = {component.id: component.role for component in project.components}
    profiles = {"door": [], "body": []}
    for edge in project.edges:
        if component is not None and edge.component != component:
            continue
        role = roles.get(edge.component)
        if role not in ("moving_panel", "vehicle_body"):
            continue
        offset = project.motion.offset if role == "moving_panel" else project.motion.body.offset
        curve = samples[edge.id]
        for first, second in zip(curve, curve[1:]):
            profiles["door" if role == "moving_panel" else "body"].append(
                (first[0], first[1] + offset, second[0], second[1] + offset)
            )
    return {"seal": seal, **profiles}


def reference_near_contact(reference, role, delta):
    """Closest approach of the canonical profile over the full prescribed motion."""
    if not reference or not reference.get("seal") or not reference.get(role):
        return None
    material = material_domain(reference["seal"])
    sweep = swept_clearance(reference[role], material, delta)
    return {
        "minimum_clearance_mm": sweep["minimum_mm"],
        "final_clearance_mm": sweep["final_mm"],
        "witness_mm": sweep["witness_mm"],
        "on_profile_mm": sweep.get("on_profile_mm"),
        "basis": "source_geometry",
        "uncertainty_mm": NEAR_CONTACT_REFERENCE_MM,
    }


def _reference_miss_direction(ordered, nodes, rows, reference, offset, delta):
    """Signed chain side from the canonical source nearest pair, or ``None``."""
    if not reference or not reference.get("seal") or not reference.get("profile"):
        return None
    material = material_domain(reference["seal"])
    closest = None
    for segment in reference["profile"]:
        gap = _swept_element_gap(segment, reference["seal"], delta, material)
        if closest is None or gap["distance"] < closest["distance"]:
            closest = gap
    if closest is None or closest["direction"] is None:
        return None
    direction = closest["direction"]
    total = 0.0
    for element in ordered:
        normal = surface_normal(nodes, element)
        total += normal[0] * direction[0] + normal[1] * direction[1]
    if abs(total) <= 1e-9:
        return None
    return total


def _first_contact(rows, tie_only=False):
    """Rows that define the contact side: exact first contact, or closest miss.

    A swept contact selects the exact earliest tie. For a separated path
    (``tie_only``) only the elements at the exact minimum swept distance are
    contact evidence: a nearby curved return is not a candidate side. The 0.5 mm
    neighborhood is retained only for a static fallback.
    """
    if not rows:
        return []
    fractions = [row["contact_fraction"] for row in rows if row.get("contact_fraction") is not None]
    if fractions:
        earliest = min(fractions)
        band = [
            row
            for row in rows
            if row.get("contact_fraction") is not None
            and row["contact_fraction"] <= earliest + CONTACT_TIE_FRACTION
        ]
        if band:
            return band
    metric = "sweep_distance" if any("sweep_distance" in row for row in rows) else "distance"
    closest = min(row[metric] for row in rows)
    if tie_only:
        return [row for row in rows if row[metric] <= closest + MISS_TIE_MM]
    limit = closest + max(CONTACT_NEIGHBORHOOD_MM, closest * 0.02)
    return [row for row in rows if row[metric] <= limit + CLEARANCE_TOLERANCE]


def _ambiguous_error(target, role, label, **extra):
    witness = (extra.get("witness_mm") or [None, None])
    details = {
        "label": label,
        "fraction": target.get("fraction") if target else None,
        "elements": target.get("element_ids") if target else [],
        "attempts": [
            {
                "element": element_id,
                "fraction": info["fraction"],
                "direction": info["direction"],
            }
            for element_id, info in (target or {}).get("element_approaches", {}).items()
            if info.get("target")
        ],
        "witness_x_mm": witness[0] if isinstance(witness, (list, tuple)) else None,
        "witness_y_mm": witness[1] if isinstance(witness, (list, tuple)) else None,
    }
    for key, value in extra.items():
        if key != "witness_mm" and value is not None:
            details[key] = value
    return PreparationError(
        "panel.contact_side_ambiguous",
        f"The {label} profile's seal-facing side could not be determined "
        "consistently. Review the drawing or its placement.",
        stage="components",
        role=role,
        **details,
    )


def orient_toward(
    ordered,
    nodes,
    direction,
    seal=None,
    role=None,
    label="moving panel",
    offset=0.0,
    delta=None,
    reference=None,
):
    """Order R2D2 connectivity so the measured contact side faces the seal.

    With ``seal`` and a prescribed sweep the decision is made at each element's
    exact first contact on the *assembled* profile: the hit seal segment, its
    witness and the approaching side just before touch decide the orientation.
    A path that stops short has no contact: its side comes from the single
    closest pair on the whole moving element over the prescribed translation.
    The persisted offset and motion vector are therefore part of the decision.
    ``reference`` carries the canonical source geometry for a near miss that is
    within the mesh error budget; it is only used when the FE closest pair cannot
    resolve a side. A static call keeps the historical nearest-point projection;
    without any seal the historical global projection is kept.
    """
    if seal is None:
        if direction is None:
            raise PreparationError(
                "panel.contact_side_ambiguous",
                f"The {label} profile touches or crosses the nearest seal surface, so its "
                "contact side cannot be measured.",
                stage="components",
                role=role,
                label=label,
            )
        total = 0.0
        for element in ordered:
            normal = surface_normal(nodes, element)
            total += normal[0] * direction[0] + normal[1] * direction[1]
        return _reverse_chain(ordered) if total < 0 else ordered

    swept = delta is not None and hypot(float(delta[0]), float(delta[1])) > CLEARANCE_TOLERANCE
    material = material_domain(seal)
    if swept:
        target = _element_contact_target(nodes, ordered, seal, offset, delta, material)
        contact = target["kind"] in ("contact", "touching")
        if contact and (target["ambiguous"] or target["direction"] is None):
            raise _ambiguous_error(target, role, label)
        rows = _contact_alignment(ordered, nodes, seal, offset, delta, target=target)
        rows = _first_contact(rows, tie_only=not contact)
        if not rows:
            raise _ambiguous_error(target, role, label)
        score = sum(row["dot"] for row in rows)
        if not contact and abs(score) <= 1e-9:
            # The closest pair is edge-on to the profile: it cannot choose a
            # chain side. The canonical source geometry is a tighter reference
            # inside the mesh error budget; the assembled nearest-point vector is
            # the historical tie-breaker for a profile that stays beside the seal.
            resolved = _reference_miss_direction(
                ordered, nodes, rows, reference, offset, delta
            )
            if resolved is None and direction is not None:
                resolved = sum(
                    surface_normal(nodes, row["element"])[0] * direction[0]
                    + surface_normal(nodes, row["element"])[1] * direction[1]
                    for row in rows
                )
            if resolved is None or abs(resolved) <= 1e-9:
                raise _ambiguous_error(
                    target,
                    role,
                    label,
                    gap_mm=min(row["sweep_distance"] for row in rows),
                    elements=[row["element"]["id"] for row in rows],
                    witness_mm=rows[0].get("witness"),
                )
            score = resolved
        oriented = _reverse_chain(ordered) if score < 0 else ordered
        # The reversal flips every normal together, so the measured pair keeps
        # its side; every tied element must face the seal after the decision.
        sign = -1.0 if score < 0 else 1.0
        for row in rows:
            if row.get("ambiguous"):
                raise _ambiguous_error(
                    target,
                    role,
                    label,
                    gap_mm=None if contact else row["sweep_distance"],
                    elements=[item["element"]["id"] for item in rows],
                    witness_mm=row.get("witness"),
                )
            if row["direction"] is not None and sign * row["dot"] < -1e-9:
                if contact:
                    raise PreparationError(
                        "panel.contact_side_ambiguous",
                        f"The {label} profile element {row['element']['id']} faces away from "
                        "the seal in the predicted first-contact neighborhood.",
                        stage="components",
                        role=role,
                        label=label,
                        element=row["element"]["id"],
                        fraction=row.get("contact_fraction"),
                        direction=row["direction"],
                    )
                raise _ambiguous_error(
                    target,
                    role,
                    label,
                    gap_mm=row["sweep_distance"],
                    elements=[item["element"]["id"] for item in rows],
                    witness_mm=row.get("witness"),
                )
        return oriented

    # Static/zero-stroke orientation. The nearest-point vector has zero length at
    # exact contact, so the local material-facing boundary normal supplies the
    # side; a genuinely ambiguous zero-clearance side still blocks.
    rows = _first_contact(_contact_alignment(ordered, nodes, seal, offset, delta))
    if not rows or all(row["direction"] is None for row in rows):
        raise PreparationError(
            "panel.contact_side_ambiguous",
            f"The {label} profile's seal-facing side could not be determined "
            "consistently. Review the drawing or its placement.",
            stage="components",
            role=role,
            label=label,
            initial_clearance_mm=(min(row["distance"] for row in rows) if rows else None),
        )
    score = sum(row["dot"] for row in rows)
    oriented = _reverse_chain(ordered) if score < 0 else ordered
    check = _first_contact(_contact_alignment(oriented, nodes, seal, offset, delta))
    if not check or sum(row["dot"] for row in check) <= 1e-9:
        raise PreparationError(
            "panel.contact_side_ambiguous",
            f"The {label} profile's nearest seal-facing side does not have one "
            "consistent orientation. Review the drawing or its placement.",
            stage="components",
            role=role,
            label=label,
        )
    for row in check:
        if row.get("ambiguous"):
            raise PreparationError(
                "panel.contact_side_ambiguous",
                f"The {label} profile touches the seal on opposing sides, so one "
                "seal-facing side cannot be assigned.",
                stage="components",
                role=role,
                label=label,
                element=row["element"]["id"],
            )
        if row["direction"] is not None and row["dot"] < -1e-6:
            raise PreparationError(
                "panel.contact_side_ambiguous",
                f"The {label} profile element {row['element']['id']} faces away from "
                "the seal in the nearest-contact neighborhood.",
                stage="components",
                role=role,
                label=label,
                element=row["element"]["id"],
            )
    return oriented


def _contact_properties(project, has_body, surfaces=None):
    """Contact interactions and surface assignments for the selected basis.

    Legacy revisions keep the exact single ``SEAL_CONTACT`` property and
    ``all exterior`` domain they were solved with. New setups declare the three
    independent interfaces explicitly: door panel to seal, body panel to seal
    when the body participates, and seal self-contact. The interior bonded
    partition seam is not part of ``SEAL_EXTERIOR``, and no rigid-to-rigid
    pairing is included.
    """
    contact = project.contact
    legacy = project.schema_version < 4 or contact.friction is not None
    if legacy:
        mu = contact.friction if contact.friction is not None else 0.3
        return [
            "*Surface Interaction, name=SEAL_CONTACT",
            scalar(project.analysis.thickness),
            "*Surface Behavior, pressure-overclosure=HARD",
            "*Friction, slip tolerance=0.005",
            scalar(mu),
            "*Contact",
            "*Contact Inclusions, all exterior",
            "*Contact Property Assignment",
            ", , SEAL_CONTACT",
        ]
    # Abaqus creates assembly-level surfaces named <assembly>_<instance>_<name>;
    # general contact data must reference those, not the part-level source names.
    seal = "ASSEMBLY_WS-1_SEAL_EXTERIOR"
    door = "ASSEMBLY_PANEL-1_PANEL_FACE"
    body = "ASSEMBLY_BODY-1_BODY_FACE"
    pairs = []
    lines = []
    for name, mu in (
        ("DOOR_SEAL", contact.door_seal),
        *((("BODY_SEAL", contact.body_seal),) if has_body else ()),
        ("SEAL_SELF", contact.seal_self),
    ):
        lines += [
            f"*Surface Interaction, name={name}",
            scalar(project.analysis.thickness),
            "*Surface Behavior, pressure-overclosure=HARD",
            "*Friction, slip tolerance=0.005",
            scalar(mu),
        ]
        pairs.append((name, mu))
    lines.append("*Contact")
    lines.append("*Contact Inclusions")
    if surfaces is not None:
        pairs = []
        for i, seal in enumerate(surfaces["seal"]):
            pairs.extend((seal, rigid, "DOOR_SEAL") for rigid in surfaces["door"])
            pairs.extend((seal, rigid, "BODY_SEAL") for rigid in surfaces["body"])
            pairs.extend((seal, other, "SEAL_SELF") for other in surfaces["seal"][i:])
        lines.extend(f"{a}, {b}" for a, b, _ in pairs)
        lines.append("*Contact Property Assignment")
        lines.extend(f"{a}, {b if a != b else ''}, {prop}" for a, b, prop in pairs)
        return lines
    lines.append(f"{seal}, {door}")
    if has_body:
        lines.append(f"{seal}, {body}")
    lines.append(f"{seal}, {seal}")
    lines.append("*Contact Property Assignment")
    lines.append(f"{seal}, {door}, DOOR_SEAL")
    if has_body:
        lines.append(f"{seal}, {body}, BODY_SEAL")
    lines.append(f"{seal}, , SEAL_SELF")
    return lines


def _motion_boundary_lines(resolved, reference):
    """Prescribed U1/U2 targets; both components are always written for v4."""
    dx, dy = resolved["delta"]
    return [f"{reference}, 1, 1, {scalar(dx)}", f"{reference}, 2, 2, {scalar(dy)}"]


def _motion_boundary_legacy(travel, reference):
    return [f"{reference}, 2, 2, {scalar(travel)}"]


def solid_sections(project, nodes, ws, seal_nodes):
    lines = []
    lines += [f"{n}, {scalar(nodes[n][0])}, {scalar(nodes[n][1])}" for n in seal_nodes]
    by_face = defaultdict(list)
    for kind in ("CPS3", "CPS4", "CPS4R"):
        elements = [e for e in ws if e["type"] == kind]
        if elements:
            lines.append(f"*Element, type={kind}")
            for e in elements:
                lines.append(", ".join(map(str, [e["id"], *e["nodes"]])))
                by_face[e["entity"]].append(e["id"])
    mat_names = {m.id: f"MAT_{i + 1}" for i, m in enumerate(project.materials)}
    for i, face in enumerate(project.faces, 1):
        if face.id not in by_face:
            continue
        if face.material not in mat_names:
            raise ValueError("Assign a material to every meshed seal region.")
        name = f"REGION_{i}"
        lines += set_lines(f"*Elset, elset={name}", by_face[face.id])
        lines += [
            f"*Solid Section, elset={name}, material={mat_names[face.material]}",
            f"{scalar(project.analysis.thickness)},",
        ]
    return lines, by_face, mat_names


def write_inp(project, mesh, fixture=None):
    if project.is_holding:
        from .holding import write_inp as write_holding
        return write_holding(project, mesh, fixture)
    if project.is_otr:
        from .otr import write_inp as write_otr
        return write_otr(project, mesh, fixture)
    if project.is_welt:
        from .welt import write_inp as write_welt
        return write_welt(project, mesh, fixture)
    if mesh.get("component_instances"):
        from .multiple import write_assembly
        return write_assembly(project, mesh, fixture)
    if project.analysis.mode == "body_then_door":
        return write_two_step_inp(project, mesh, fixture)
    nodes, ws, panel = mesh_parts(project, mesh)
    boundary = exterior(ws)
    source = reference_surfaces(project) if project.schema_version >= 4 else None
    door = motion_assessment(
        nodes,
        boundary,
        panel,
        project.motion,
        role="door",
        instance="PANEL-1",
        label="door",
        schema_version=project.schema_version,
        reference=source,
    )
    clearance = door["clearance_mm"]
    resolved = motion_policy.resolve(project.motion, project.schema_version)
    # SPOS must face the seal; a door mounted above it keeps the legacy order and
    # an oblique/curved setup follows the locally measured direction to the
    # nearest surface, verified at the predicted first-contact neighborhood.
    if project.schema_version >= 4:
        panel = orient_toward(
            panel,
            nodes,
            door["direction_to_seal"],
            seal=_boundary_segments(nodes, boundary),
            role="door",
            label="door",
            offset=project.motion.offset,
            delta=door["delta_mm"],
            reference=(
                {"seal": source["seal"], "profile": source["door"]}
                if source and source.get("door")
                else None
            ),
        )
    else:
        panel = orient_for_contact(panel, door["side"])
    seal_nodes = sorted({n for e in ws for n in e["nodes"]})
    panel_nodes = sorted({n for e in panel for n in e["nodes"]})
    seal_node_set = set(seal_nodes)
    fixed = set(fixed_nodes(project, mesh, fixture))
    if not fixed <= seal_node_set:
        raise ValueError("A fixed node is missing from the seal mesh. Review the fixture.")
    source = "reviewed mesh nodes" if fixture is not None else "legacy mounting edges"

    lines = [
        "*Heading",
        "Abaqus QOL 2D plane stress / implicit dynamic closing",
        "** Units: N, mm, s, tonne. Panel RF2 is total reaction for the specified thickness.",
        f"** Initial nearest clearance on the assembled mesh: {scalar(clearance)} mm"
        f" ({side_phrase(door.get('initial_side') or door['side'])}).",
        (
            f"** First contact at {scalar(door['first_contact_fraction'])} of travel "
            f"({scalar(door['contact_target']['travel_mm'])} mm) on seal segment "
            f"[{', '.join(scalar(value) for value in door['contact_target']['seal_segments'][0])}] mm; "
            f"approach [{', '.join(scalar(value) for value in door['contact_target']['approach'])}]."
            if door.get("contact_target")
            else "** No first contact on the prescribed path."
        ),
        f"** Door travel direction: [{', '.join(scalar(v) for v in door['direction'])}]; "
        f"contact side: {side_phrase(door.get('contact_side') or 'not reached')}.",
        f"** Prescribed motion: {scalar(resolved['stroke'])} mm at "
        f"{scalar(resolved['angle'])} deg; delta "
        f"[{', '.join(scalar(v) for v in resolved['delta'])}] mm from initial placement.",
        f"** Fixed weatherstrip nodes: {len(fixed)} from {source}.",
        "*Part, name=WS",
        "*Node",
    ]
    solid_lines, by_face, mat_names = solid_sections(project, nodes, ws, seal_nodes)
    lines += solid_lines
    edge_sets = defaultdict(list)
    component_role = {c.id: c.role for c in project.components}
    for i, edge in enumerate(project.edges, 1):
        if edge.id in mesh["edge_nodes"]:
            edge_sets[component_role[edge.component]].extend(
                set_lines(f"*Nset, nset=EDGE_{i}", mesh["edge_nodes"][edge.id])
            )
    lines += edge_sets["seal"]
    lines += ["*Surface, type=ELEMENT, name=SEAL_EXTERIOR"]
    lines += [f"{eid}, S{side}" for eid, side in boundary.values()]
    lines += ["*End Part", "*Part, name=PANEL", "*Node"]
    lines += [f"{n}, {scalar(nodes[n][0])}, {scalar(nodes[n][1])}" for n in panel_nodes]
    rp = max(panel_nodes) + 1
    midpoint = [sum(nodes[n][axis] for n in panel_nodes) / len(panel_nodes) for axis in (0, 1)]
    lines += [
        f"{rp}, {scalar(midpoint[0])}, {scalar(midpoint[1])}",
        "*Element, type=R2D2, elset=PROFILE",
    ]
    lines += [", ".join(map(str, [e["id"], *e["nodes"]])) for e in panel]
    lines += edge_sets["moving_panel"]
    lines += [
        "*Surface, type=ELEMENT, name=PANEL_FACE",
        "PROFILE, SPOS",
        "*End Part",
        "*Assembly, name=ASSEMBLY",
        "*Instance, name=WS-1, part=WS",
        "*End Instance",
        "*Instance, name=PANEL-1, part=PANEL",
        f"0., {scalar(project.motion.offset)}, 0.",
        "*End Instance",
        "*Nset, nset=PANEL_RP, instance=PANEL-1",
        str(rp),
    ]
    if getattr(project.analysis, "door_pressure", False):
        lines += set_lines(
            "*Nset, nset=DOOR_PROFILE_NODES, instance=PANEL-1", door_profile_labels(panel)
        )
    lines += set_lines("*Nset, nset=WSFIX, instance=WS-1", fixed)
    lines += ["*Rigid Body, ref node=PANEL_RP, elset=PANEL-1.PROFILE", "*End Assembly"]
    assigned = {face.material for face in project.faces if face.id in by_face}
    for material in project.materials:
        if material.id in assigned:
            lines += material_cards(material, mat_names[material.id])
    lines += _contact_properties(project, has_body=False)
    lines += [
        "*Boundary",
        "WSFIX, ENCASTRE",
        "PANEL_RP, 1, 2",
        "PANEL_RP, 6, 6",
        "*Step, name=Closing, nlgeom=YES, amplitude=RAMP, inc=100000, unsymm=YES",
        "*Dynamic",
        f"{scalar(min(0.0001, project.motion.duration / 100))}, {scalar(project.motion.duration)}, 1e-13",
        "*Boundary",
    ]
    if project.schema_version >= 4:
        lines += _motion_boundary_lines(resolved, "PANEL_RP")
    else:
        lines += _motion_boundary_legacy(project.motion.travel, "PANEL_RP")
    lines += output_cards(project)
    return "\n".join(lines + ["*End Step", ""])


def write_two_step_inp(project, mesh, fixture=None):
    """Body seating followed by door closing in one analysis.

    Step 1 moves the body reference point and holds the door; step 2 holds the
    body at its attained position and moves the door. A zero body or door travel
    is a valid hold, written as an explicit zero displacement, never an epsilon.
    Boundary conditions are propagated by Abaqus, so the seal deformation and
    contact state from step 1 are the starting state of step 2. No second
    analysis or ``op=NEW`` reset is used.
    """
    nodes, ws, panel, body = _mesh_parts(project, mesh)
    boundary = exterior(ws)
    source = reference_surfaces(project) if project.schema_version >= 4 else None
    door = motion_assessment(
        nodes,
        boundary,
        panel,
        project.motion,
        role="door",
        instance="PANEL-1",
        label="door",
        schema_version=project.schema_version,
        reference=source,
    )
    seated = motion_assessment(
        nodes,
        boundary,
        body,
        project.motion.body,
        role="body",
        instance="BODY-1",
        label="body",
        schema_version=project.schema_version,
        reference=source,
    )
    door_motion = motion_policy.resolve(project.motion, project.schema_version)
    body_motion = motion_policy.resolve(project.motion.body, project.schema_version, body=True)
    # Each rigid part is oriented independently: the door above the seal keeps
    # the legacy right-to-left order, the body below it is turned around so its
    # SPOS side faces up toward the seal. Curved returns are decided and checked
    # at the predicted first-contact neighborhood; a separated path uses its
    # exact closest pair over the full stroke.
    if project.schema_version >= 4:
        seal_segments = _boundary_segments(nodes, boundary)
        panel = orient_toward(
            panel,
            nodes,
            door["direction_to_seal"],
            seal=seal_segments,
            role="door",
            label="door",
            offset=project.motion.offset,
            delta=door["delta_mm"],
            reference=(
                {"seal": source["seal"], "profile": source["door"]}
                if source and source.get("door")
                else None
            ),
        )
        body = orient_toward(
            body,
            nodes,
            seated["direction_to_seal"],
            seal=seal_segments,
            role="body",
            label="body",
            offset=project.motion.body.offset,
            delta=seated["delta_mm"],
            reference=(
                {"seal": source["seal"], "profile": source["body"]}
                if source and source.get("body")
                else None
            ),
        )
    else:
        panel = orient_for_contact(panel, door["side"])
        body = orient_for_contact(body, seated["side"])
    seal_nodes = sorted({n for e in ws for n in e["nodes"]})
    panel_nodes = sorted({n for e in panel for n in e["nodes"]})
    body_nodes = sorted({n for e in body for n in e["nodes"]})
    seal_node_set = set(seal_nodes)
    fixed = set(fixed_nodes(project, mesh, fixture))
    if not fixed <= seal_node_set:
        raise ValueError("A fixed node is missing from the seal mesh. Review the fixture.")
    source = "reviewed mesh nodes" if fixture is not None else "legacy mounting edges"

    component_role = {c.id: c.role for c in project.components}
    edge_sets = defaultdict(list)
    for i, edge in enumerate(project.edges, 1):
        if edge.id in mesh["edge_nodes"]:
            edge_sets[component_role[edge.component]].extend(
                set_lines(f"*Nset, nset=EDGE_{i}", mesh["edge_nodes"][edge.id])
            )

    lines = [
        "*Heading",
        "Abaqus QOL 2D plane stress / implicit dynamic body seating then door closing",
        "** Units: N, mm, s, tonne. RF2 is total reaction for the specified thickness.",
        f"** Initial door clearance on the assembled mesh: {scalar(door['clearance_mm'])} mm; "
        f"door is {side_phrase(door['side'])}.",
        f"** Initial body clearance on the assembled mesh: {scalar(seated['clearance_mm'])} mm; "
        f"body is {side_phrase(seated['side'])}.",
        f"** Step 1 body motion: {scalar(body_motion['stroke'])} mm at "
        f"{scalar(body_motion['angle'])} deg over {scalar(project.motion.body.duration)} s; "
        f"delta [{', '.join(scalar(v) for v in body_motion['delta'])}] mm. Door held.",
        f"** Step 2 door motion: {scalar(door_motion['stroke'])} mm at "
        f"{scalar(door_motion['angle'])} deg over {scalar(project.motion.duration)} s; "
        f"delta [{', '.join(scalar(v) for v in door_motion['delta'])}] mm. Body held at its seated position.",
        f"** Fixed weatherstrip nodes: {len(fixed)} from {source}.",
        "*Part, name=WS",
        "*Node",
    ]
    solid_lines, by_face, mat_names = solid_sections(project, nodes, ws, seal_nodes)
    lines += solid_lines
    lines += edge_sets["seal"]
    lines += ["*Surface, type=ELEMENT, name=SEAL_EXTERIOR"]
    lines += [f"{eid}, S{side}" for eid, side in boundary.values()]

    def rigid_part(part, elements, element_nodes, surface, extra_sets, side):
        lines_local = ["*End Part", f"*Part, name={part}", "*Node"]
        lines_local += [
            f"{n}, {scalar(nodes[n][0])}, {scalar(nodes[n][1])}" for n in element_nodes
        ]
        reference = max(element_nodes) + 1
        midpoint = [
            sum(nodes[n][axis] for n in element_nodes) / len(element_nodes) for axis in (0, 1)
        ]
        lines_local += [
            f"{reference}, {scalar(midpoint[0])}, {scalar(midpoint[1])}",
            "*Element, type=R2D2, elset=PROFILE",
        ]
        lines_local += [
            ", ".join(map(str, [e["id"], *e["nodes"]])) for e in elements
        ]
        lines_local += extra_sets
        lines_local += [
            # Connectivity was ordered above so SPOS faces the seal; the test
            # suite recomputes each normal from this connectivity.
            f"** {part} is {side_phrase(side)}; SPOS faces the seal.",
            f"*Surface, type=ELEMENT, name={surface}",
            "PROFILE, SPOS",
        ]
        return lines_local, reference

    panel_part, panel_rp = rigid_part(
        "PANEL", panel, panel_nodes, "PANEL_FACE", edge_sets["moving_panel"], door["side"]
    )
    lines += panel_part
    body_part, body_rp = rigid_part(
        "BODY", body, body_nodes, "BODY_FACE", edge_sets["vehicle_body"], seated["side"]
    )
    lines += body_part
    lines += [
        "*End Part",
        "*Assembly, name=ASSEMBLY",
        "*Instance, name=WS-1, part=WS",
        "*End Instance",
        "*Instance, name=PANEL-1, part=PANEL",
        f"0., {scalar(project.motion.offset)}, 0.",
        "*End Instance",
        "*Instance, name=BODY-1, part=BODY",
        f"0., {scalar(project.motion.body.offset)}, 0.",
        "*End Instance",
        "*Nset, nset=PANEL_RP, instance=PANEL-1",
        str(panel_rp),
        "*Nset, nset=BODY_RP, instance=BODY-1",
        str(body_rp),
    ]
    if getattr(project.analysis, "door_pressure", False):
        lines += set_lines(
            "*Nset, nset=DOOR_PROFILE_NODES, instance=PANEL-1", door_profile_labels(panel)
        )
    lines += set_lines("*Nset, nset=WSFIX, instance=WS-1", fixed)
    lines += [
        "*Rigid Body, ref node=PANEL_RP, elset=PANEL-1.PROFILE",
        "*Rigid Body, ref node=BODY_RP, elset=BODY-1.PROFILE",
        "*End Assembly",
    ]
    assigned = {face.material for face in project.faces if face.id in by_face}
    for material in project.materials:
        if material.id in assigned:
            lines += material_cards(material, mat_names[material.id])
    lines += _contact_properties(project, has_body=True)
    lines += [
        "*Boundary",
        "WSFIX, ENCASTRE",
        "PANEL_RP, 1, 2",
        "PANEL_RP, 6, 6",
        "BODY_RP, 1, 2",
        "BODY_RP, 6, 6",
        "*Step, name=Body seating, nlgeom=YES, amplitude=RAMP, inc=100000, unsymm=YES",
        "*Dynamic",
        f"{scalar(min(0.0001, project.motion.body.duration / 100))}, "
        f"{scalar(project.motion.body.duration)}, 1e-13",
        "*Boundary",
    ]
    if project.schema_version >= 4:
        lines += _motion_boundary_lines(body_motion, "BODY_RP")
        lines += _motion_boundary_lines(
            {"delta": [0.0, 0.0]}, "PANEL_RP"
        )
    else:
        lines += [
            f"BODY_RP, 2, 2, {scalar(project.motion.body.travel)}",
            "PANEL_RP, 2, 2, 0.",
        ]
    lines += output_cards(
        project,
        duration=project.motion.body.duration,
        references=("BODY_RP", "PANEL_RP"),
    )
    lines += [
        "*End Step",
        "*Step, name=Closing, nlgeom=YES, amplitude=RAMP, inc=100000, unsymm=YES",
        "*Dynamic",
        f"{scalar(min(0.0001, project.motion.duration / 100))}, "
        f"{scalar(project.motion.duration)}, 1e-13",
        "*Boundary",
    ]
    if project.schema_version >= 4:
        # Hold the body at the position reached in step 1 in both components;
        # the door ramps closed along its prescribed direction.
        lines += _motion_boundary_lines(body_motion, "BODY_RP")
        lines += _motion_boundary_lines(door_motion, "PANEL_RP")
    else:
        # Hold the body at the position reached in step 1; the door ramps closed.
        lines += [
            f"BODY_RP, 2, 2, {scalar(project.motion.body.travel)}",
            f"PANEL_RP, 2, 2, {scalar(project.motion.travel)}",
        ]
    lines += output_cards(
        project,
        duration=project.motion.duration,
        references=("BODY_RP", "PANEL_RP"),
    )
    return "\n".join(lines + ["*End Step", ""])


def door_profile_labels(panel):
    """Every geometric door-profile node once. The rigid RP is not an element node."""
    return sorted({node for element in panel for node in element["nodes"]})


def output_cards(project, duration=None, references=("PANEL_RP",), pressure_set="DOOR_PROFILE_NODES"):
    """Field/history output for one step.

    Door-panel contact pressure is requested once per step. When global
    ``CSTRESS`` is selected the door NSET asks only for ``CFORCE`` so the same
    pressure identity is never requested twice; otherwise the door NSET asks for
    ``CFORCE, CSTRESS`` together. That is the pattern whose duplicate and
    single-request behaviour was measured in the licensed pilots.
    """
    duration = project.motion.duration if duration is None else duration
    interval = scalar(min(0.02, duration / 20))
    outputs = set(project.analysis.outputs)
    door = bool(getattr(project.analysis, "door_pressure", False))
    lines = [f"*Output, field, time interval={interval}"] if outputs or door else []
    node_outputs = set(outputs.intersection({"U", "RF"}))
    if door:
        # The deformed arrow anchor needs door U even if the wider U field is off.
        node_outputs.add("U")
    if node_outputs:
        lines += ["*Node Output", ", ".join(sorted(node_outputs))]
    element_outputs = sorted(outputs.intersection({"S", "LE"}))
    if element_outputs:
        lines += ["*Element Output", ", ".join(element_outputs)]
    if door:
        if "CSTRESS" in outputs:
            lines += ["*Contact Output", "CSTRESS"]
            lines += [f"*Contact Output, nset={pressure_set}", "CFORCE"]
        else:
            lines += [f"*Contact Output, nset={pressure_set}", "CFORCE, CSTRESS"]
    elif "CSTRESS" in outputs:
        lines += ["*Contact Output", "CSTRESS"]
    lines.append(f"*Output, history, time interval={interval}")
    for reference in references:
        lines += [
            f"*Node Output, nset={reference}",
            # Signed global components are retained; the chart projects them onto
            # the configured motion direction without altering this raw history.
            "U1, U2, RF1, RF2",
        ]
    return lines
