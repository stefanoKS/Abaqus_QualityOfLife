"""Shared assembly geometry: rubber material domain, placement and swept clearance.

The Abaqus deck is generated from the *FE mesh*, so the mesh boundary is the
authoritative rubber material geometry. This module turns the exterior element
sides into a real two-dimensional material region (outer boundary plus cavities,
multiple bonded regions included) and answers three separate engineering
questions with it:

* where is the assembled rigid profile relative to the rubber (Stage B);
* what is the exact minimum separation along a prescribed translation (Stage C);
* which side of a rigid element faces the rubber (Stage D support).

Nothing here is solver evidence. A geometric contact prediction is not an Abaqus
contact pressure and never replaces the sequential solve.

Numerical tolerance policy (all lengths in model millimetres, N-mm-s-tonne)
---------------------------------------------------------------------------
``COINCIDENCE_TOLERANCE_MM``
    Floating-point/CAD/FE coincidence. Two coordinates closer than this are the
    same point. It is the historical clearance tolerance used by the deck
    writer, so legacy and modern assessments agree.
``CONTACT_UNCERTAINTY_MM``
    Classification uncertainty band. A separation in
    ``(COINCIDENCE_TOLERANCE_MM, CONTACT_UNCERTAINTY_MM]`` is reported as
    *uncertain* rather than silently separated or penetrating. It is 100x the
    coincidence tolerance and still far below a thin automotive rubber lip.
``MESH_BOUNDARY_TOLERANCE_MM``
    The mesher's documented analytic-boundary bound (``mesh.BOUNDARY_TOLERANCE``).
    It is reported as approximation information and never used to hide a
    measured penetration: the classification itself runs on the FE geometry the
    solver reads.

These are absolute model tolerances. They do not scale with global coordinates,
so translating a model by a common vector cannot change a classification.
"""

from __future__ import annotations

import math
from collections import defaultdict
from functools import lru_cache

from shapely.geometry import LineString, MultiLineString, Point, Polygon
from shapely.ops import nearest_points, polygonize, unary_union

COINCIDENCE_TOLERANCE_MM = 1e-7
CONTACT_UNCERTAINTY_MM = 1e-5
MESH_BOUNDARY_TOLERANCE_MM = 0.02

# A material probe must stay inside the local feature it is testing. This is the
# smallest step used when the local feature is tiny, and the fraction of the
# feature length used otherwise. A step is never proportional to the global
# model size, so a translated or rotated model probes identically.
PROBE_MIN_STEP_MM = 1e-7
PROBE_MAX_STEP_MM = 1e-3
PROBE_FRACTION = 1e-4


class MaterialDomain:
    """Rubber material region derived from the exterior FE boundary.

    ``domain`` is the filled material (holes are cavities). ``envelope`` fills
    the cavities so a profile inside a cavity can be distinguished from one
    outside the seal. ``boundary`` is the same exterior linework used for
    contact and distance work; the deck's ``SEAL_EXTERIOR`` surface is built from
    exactly these segments.
    """

    __slots__ = ("segments", "domain", "envelope", "boundary", "rings")

    def __init__(self, segments, domain, envelope, rings):
        self.segments = list(segments)
        self.domain = domain
        self.envelope = envelope
        self.boundary = MultiLineString(
            [[(s[0], s[1]), (s[2], s[3])] for s in self.segments]
        )
        self.rings = rings

    @property
    def area(self) -> float:
        return float(self.domain.area)


def _segment_pairs(segments):
    """Coordinate endpoint adjacency for the exterior boundary linework."""
    adjacency = defaultdict(list)
    for index, (x0, y0, x1, y1) in enumerate(segments):
        a, b = (float(x0), float(y0)), (float(x1), float(y1))
        adjacency[a].append((b, index))
        adjacency[b].append((a, index))
    return adjacency


def _walk_rings(segments):
    """Closed boundary loops, or ``None`` when the linework is not a clean 2-manifold."""
    adjacency = _segment_pairs(segments)
    if not adjacency or any(len(edges) != 2 for edges in adjacency.values()):
        return None
    rings = []
    used = set()
    for start in adjacency:
        for first, edge in adjacency[start]:
            if edge in used:
                continue
            used.add(edge)
            ring = [start, first]
            current = first
            while current != start:
                options = [
                    (neighbor, index)
                    for neighbor, index in adjacency[current]
                    if index not in used
                ]
                if not options:
                    return None
                # A clean loop has exactly one unused continuation.
                neighbor, index = options[0]
                used.add(index)
                current = neighbor
                if current != start:
                    ring.append(current)
            if len(ring) >= 3:
                rings.append(ring)
    if used != set(range(len(segments))):
        return None
    return rings


def _polygonized_rings(segments):
    """Fallback ring recovery for a noded but not degree-two boundary graph."""
    lines = [[(s[0], s[1]), (s[2], s[3])] for s in segments]
    polygons = list(polygonize(MultiLineString(lines))) if lines else []
    return [list(poly.exterior.coords)[:-1] for poly in polygons if poly.area > 0]


def _domain_from_rings(rings):
    """Filled material regions from nested boundary rings (even/odd depth)."""
    polygons = [Polygon(ring).buffer(0) for ring in rings]
    polygons = [poly for poly in polygons if poly.area > 0]
    polygons.sort(key=lambda item: item.area, reverse=True)
    parent = []
    depth = []
    for index, polygon in enumerate(polygons):
        probe = polygon.representative_point()
        containers = [
            earlier for earlier in range(index) if polygons[earlier].contains(probe)
        ]
        parent.append(max(containers) if containers else None)
        depth.append(len(containers))
    parts = []
    envelopes = []
    for index, polygon in enumerate(polygons):
        if depth[index] % 2:
            continue
        envelopes.append(polygon)
        holes = [
            polygons[child].exterior
            for child in range(len(polygons))
            if parent[child] == index
        ]
        candidate = Polygon(polygon.exterior, holes)
        if not candidate.is_valid:
            candidate = candidate.buffer(0)
        if candidate.is_valid and candidate.area > 0:
            parts.append(candidate)
    domain = unary_union(parts) if parts else Polygon()
    envelope = unary_union(envelopes) if envelopes else Polygon()
    return domain, envelope


@lru_cache(maxsize=8)
def _material_domain_cached(segments):
    rings = _walk_rings(segments)
    if not rings:
        rings = _polygonized_rings(segments)
    # A ring's orientation is not part of the material classification: nesting
    # parity decides outer boundaries and cavities, so a reversed CAD traversal
    # cannot flip the material side.
    domain, envelope = _domain_from_rings(rings)
    return domain, envelope, rings


def material_domain(seal_segments):
    """Build (and cache by exact geometry) the rubber material region.

    The cache key is the complete exterior segment list, so two projects or
    revisions can never share a domain built from different geometry.
    """
    key = tuple(
        (float(s[0]), float(s[1]), float(s[2]), float(s[3])) for s in seal_segments
    )
    domain, envelope, rings = _material_domain_cached(key)
    return MaterialDomain(key, domain, envelope, rings)


def _linear_parts(geometry):
    """LineString pieces of an intersection result, multiplicity flattened."""
    if geometry.is_empty:
        return []
    if geometry.geom_type == "LineString":
        return [geometry]
    if hasattr(geometry, "geoms"):
        parts = []
        for item in geometry.geoms:
            parts.extend(_linear_parts(item))
        return parts
    return []


def _interior_parts(profile, domain):
    """Line pieces of ``profile`` that lie in the material interior.

    ``intersects`` alone cannot distinguish touching from penetration: a
    coincident segment intersects the polygon but lies on its boundary.
    ``crosses`` misses a profile fully contained in the material. Each linear
    intersection piece is therefore probed strictly inside the polygon away from
    its endpoints, which detects a full crossing whose original endpoints are
    outside, a line ending inside, a fully contained line and a thin-wall
    crossing between sampled points.
    """
    inside = []
    for piece in _linear_parts(profile.intersection(domain)):
        if piece.length <= COINCIDENCE_TOLERANCE_MM:
            continue
        probes = [
            piece.interpolate(fraction, normalized=True)
            for fraction in (0.5, 0.25, 0.75)
        ]
        if any(domain.contains(probe) for probe in probes):
            inside.append(piece)
    return inside


def classify_placement(profile_segments, material):
    """Stage B: physical relationship between the assembled profile and rubber.

    Returns a structured classification. Penetration is measured as intersecting
    *line length*, never as a vertical overclosure: a general panel direction has
    no single vertical penetration depth.
    """
    if not profile_segments:
        raise ValueError("The rigid profile has no measurable surface.")
    profile = _polyline(profile_segments)
    boundary = material.boundary
    interior = _interior_parts(profile, material.domain)
    if interior:
        affected = []
        pieces = []
        for index, segment in enumerate(profile_segments):
            line = LineString([(segment[0], segment[1]), (segment[2], segment[3])])
            if _interior_parts(line, material.domain):
                affected.append(index)
        deepest = None
        depth = 0.0
        for piece in interior:
            probe = piece.interpolate(0.5, normalized=True)
            distance = boundary.distance(probe)
            pieces.append(
                {
                    "length_mm": piece.length,
                    "witness_mm": [probe.x, probe.y],
                    "depth_mm": distance,
                }
            )
            if distance > depth:
                depth = distance
                deepest = [probe.x, probe.y]
        return {
            "kind": "penetrating",
            "clearance_mm": 0.0,
            "intersection_length_mm": sum(piece["length_mm"] for piece in pieces),
            "interior_depth_mm": depth,
            "witness_mm": deepest,
            "affected_segments": affected,
            "affected_elements": len(affected),
            "pieces": pieces,
            "tolerance_mm": COINCIDENCE_TOLERANCE_MM,
        }
    clearance = float(profile.distance(boundary))
    _on_profile, on_seal = nearest_points(profile, boundary)
    witness = [on_seal.x, on_seal.y]
    if clearance <= COINCIDENCE_TOLERANCE_MM:
        kind = "touching"
    elif clearance <= CONTACT_UNCERTAINTY_MM:
        kind = "uncertain"
    elif material.envelope.contains(profile):
        # Inside the outer silhouette but outside every material region: the
        # profile sits in a cavity. It does not intersect rubber material.
        kind = "cavity"
    else:
        kind = "separated"
    return {
        "kind": kind,
        "clearance_mm": clearance,
        "witness_mm": witness,
        "tolerance_mm": COINCIDENCE_TOLERANCE_MM,
        "uncertainty_mm": CONTACT_UNCERTAINTY_MM,
    }


def probe_step(feature_length):
    """Local material-probe distance, bounded and never proportional to the model."""
    length = abs(float(feature_length))
    return min(
        PROBE_MAX_STEP_MM,
        max(PROBE_MIN_STEP_MM, PROBE_FRACTION * max(length, 1.0)),
    )


def material_normal(segment, material):
    """Unit boundary normal pointing into the rubber material, or ``None``.

    The probe uses the local segment scale, so a thin lip is not jumped over and
    a probe near a corner stays inside the same feature.
    """
    x0, y0, x1, y1 = segment
    length = math.hypot(x1 - x0, y1 - y0)
    if length <= COINCIDENCE_TOLERANCE_MM:
        return None
    normal = (-(y1 - y0) / length, (x1 - x0) / length)
    middle = Point((x0 + x1) / 2.0, (y0 + y1) / 2.0)
    step = probe_step(length)
    plus = Point(middle.x + normal[0] * step, middle.y + normal[1] * step)
    minus = Point(middle.x - normal[0] * step, middle.y - normal[1] * step)
    inside_plus = material.domain.contains(plus)
    inside_minus = material.domain.contains(minus)
    if inside_plus and not inside_minus:
        return [normal[0], normal[1]]
    if inside_minus and not inside_plus:
        return [-normal[0], -normal[1]]
    return None


def combine_directions(directions):
    """One deterministic unit direction, or ``(None, True)`` when they oppose."""
    vectors = [direction for direction in directions if direction is not None]
    if not vectors:
        return None, True
    for index, first in enumerate(vectors):
        for second in vectors[index + 1 :]:
            if first[0] * second[0] + first[1] * second[1] < -1e-6:
                return None, True
    total = [sum(vector[0] for vector in vectors), sum(vector[1] for vector in vectors)]
    length = math.hypot(total[0], total[1])
    if length <= COINCIDENCE_TOLERANCE_MM:
        return None, True
    combined = [total[0] / length, total[1] / length]
    if any(
        first[0] * combined[0] + first[1] * combined[1] <= 1e-6 for first in vectors
    ):
        return None, True
    return combined, False


def swept_region(profile_segments, delta):
    """Exact region covered by a piecewise-linear profile under a linear sweep.

    Each segment sweeps a parallelogram; a segment parallel to the translation
    sweeps a zero-width line region. A degenerate segment sweeps its line.
    ``unary_union`` of these regions is exactly the set of poses between t=0 and
    t=1, so the distance from it to the material boundary is the exact minimum
    separation along the complete prescribed path.
    """
    dx, dy = float(delta[0]), float(delta[1])
    parts = []
    for x0, y0, x1, y1 in profile_segments:
        ax, ay, bx, by = float(x0), float(y0), float(x1), float(y1)
        if math.hypot(bx - ax, by - ay) <= COINCIDENCE_TOLERANCE_MM:
            parts.append(LineString([(ax, ay), (ax + dx, ay + dy)]))
            continue
        cross = (bx - ax) * dy - (by - ay) * dx
        scale = math.hypot(bx - ax, by - ay) * math.hypot(dx, dy)
        if abs(cross) <= 1e-12 * max(1.0, scale):
            # Parallel translation: the sweep is a line region through both ends.
            parts.append(
                LineString([(ax, ay), (bx, by), (bx + dx, by + dy), (ax + dx, ay + dy)])
            )
        else:
            parts.append(
                Polygon(
                    [(ax, ay), (bx, by), (bx + dx, by + dy), (ax + dx, ay + dy)]
                )
            )
    if not parts:
        return LineString()
    return unary_union(parts)


def _polyline(profile_segments, dx=0.0, dy=0.0):
    return MultiLineString(
        [
            [(s[0] + dx, s[1] + dy), (s[2] + dx, s[3] + dy)]
            for s in profile_segments
            if (s[0], s[1]) != (s[2], s[3])
        ]
    )


def _fraction_on_segment(point, segment, delta):
    """Prescribed fraction whose translated segment contains ``point``, or None."""
    ax, ay, bx, by = segment
    dx, dy = delta
    ex, ey = bx - ax, by - ay
    px, py = point.x - ax, point.y - ay
    det = ex * dy - ey * dx
    if abs(det) <= 1e-18 * max(1.0, math.hypot(ex, ey) * math.hypot(dx, dy)):
        return None
    s = (px * dy - py * dx) / det
    t = (ex * py - ey * px) / det
    if -1e-9 <= s <= 1.0 + 1e-9 and -1e-9 <= t <= 1.0 + 1e-9:
        return max(0.0, min(1.0, t))
    return None


def swept_clearance(profile_segments, material, delta):
    """Minimum separation over the complete prescribed path and its witness.

    The minimum is exact for the piecewise-linear FE surface: distance from the
    swept region to the material boundary. The fraction is recovered from the
    witness point and is only a diagnostic location, not the first-contact
    fraction (that stays the exact segment-sweep solve in ``deck``).
    """
    dx, dy = float(delta[0]), float(delta[1])
    profile = _polyline(profile_segments)
    initial = float(profile.distance(material.boundary))
    if math.hypot(dx, dy) <= COINCIDENCE_TOLERANCE_MM:
        _on_profile, on_seal = nearest_points(profile, material.boundary)
        return {
            "minimum_mm": initial,
            "initial_mm": initial,
            "final_mm": initial,
            "fraction": 0.0,
            "segment_index": None,
            "witness_mm": [on_seal.x, on_seal.y],
            "on_profile_mm": [_on_profile.x, _on_profile.y],
        }
    swept = swept_region(profile_segments, delta)
    minimum = float(swept.distance(material.boundary))
    on_swept, on_seal = nearest_points(swept, material.boundary)
    fraction = None
    segment_index = None
    for index, segment in enumerate(profile_segments):
        candidate = _fraction_on_segment(on_swept, segment, delta)
        if candidate is not None:
            fraction = candidate
            segment_index = index
            break
    final = float(_polyline(profile_segments, dx, dy).distance(material.boundary))
    return {
        "minimum_mm": minimum,
        "initial_mm": initial,
        "final_mm": final,
        "fraction": fraction,
        "segment_index": segment_index,
        "witness_mm": [on_seal.x, on_seal.y],
        "on_profile_mm": [on_swept.x, on_swept.y],
    }


def element_static_approach(segment, material):
    """Seal-facing direction for one rigid element at the assembled pose.

    A separated element uses the nearest-point vector. A touching element uses
    the side of its own line that contains rubber material, which is exactly the
    side SPOS can face: probing off the element normal is well defined at zero
    clearance, handles a corner/endpoint contact, and never invents a direction
    from an arbitrary draft motion angle.

    Returns ``(direction, ambiguous)``. ``ambiguous`` is true when material lies
    on opposing sides of the element (for example on a knife edge), which must
    stay a blocking condition.
    """
    x0, y0, x1, y1 = segment
    line = LineString([(x0, y0), (x1, y1)])
    middle = Point((x0 + x1) / 2.0, (y0 + y1) / 2.0)
    length = math.hypot(x1 - x0, y1 - y0)
    distance = float(line.distance(material.boundary))
    if distance > COINCIDENCE_TOLERANCE_MM:
        _on_element, on_seal = nearest_points(line, material.boundary)
        dx, dy = on_seal.x - middle.x, on_seal.y - middle.y
        span = math.hypot(dx, dy)
        if span <= COINCIDENCE_TOLERANCE_MM:
            return None, False
        return [dx / span, dy / span], False
    if length <= COINCIDENCE_TOLERANCE_MM:
        return None, True
    normal = (-(y1 - y0) / length, (x1 - x0) / length)
    step = probe_step(length)
    sides = []
    for parameter in (0.5, 0.25, 0.75, 0.05, 0.95):
        px = x0 + (x1 - x0) * parameter
        py = y0 + (y1 - y0) * parameter
        inside_plus = material.domain.contains(
            Point(px + normal[0] * step, py + normal[1] * step)
        )
        inside_minus = material.domain.contains(
            Point(px - normal[0] * step, py - normal[1] * step)
        )
        if inside_plus and not inside_minus:
            sides.append(1)
        elif inside_minus and not inside_plus:
            sides.append(-1)
    if 1 in sides and -1 in sides:
        return None, True
    if 1 in sides:
        return [normal[0], normal[1]], False
    if -1 in sides:
        return [-normal[0], -normal[1]], False
    # Endpoint-only contact (for example a panel end exactly on a seal corner):
    # no probe along this element's own interior reaches material. Use the
    # material-facing normals of nearby boundary segments that are actually
    # perpendicular to the panel; a boundary normal parallel to the panel cannot
    # be a surface normal and is never used to orient it.
    candidates = []
    for seal_segment in material.segments:
        seal_line = LineString(
            [(seal_segment[0], seal_segment[1]), (seal_segment[2], seal_segment[3])]
        )
        if line.distance(seal_line) > COINCIDENCE_TOLERANCE_MM * 10.0:
            continue
        candidate = material_normal(seal_segment, material)
        if candidate is None:
            continue
        if abs(candidate[0] * normal[0] + candidate[1] * normal[1]) <= 1e-6:
            continue
        if candidate not in candidates:
            candidates.append(candidate)
    if not candidates:
        return None, True
    direction, ambiguous = combine_directions(candidates)
    return direction, bool(ambiguous)


def initial_direction(profile_segments, material):
    """Seal-facing direction of the assembled profile, touching included.

    Returns ``(direction, ambiguous, witness)``. A separated profile uses the
    nearest surface; a touching profile uses the local material side of the
    contacted boundary.
    """
    profile = _polyline(profile_segments)
    distances = []
    for segment in profile_segments:
        line = LineString([(segment[0], segment[1]), (segment[2], segment[3])])
        distances.append(float(line.distance(material.boundary)))
    if distances and min(distances) <= COINCIDENCE_TOLERANCE_MM:
        candidates = []
        touching = [
            index
            for index, distance in enumerate(distances)
            if distance <= COINCIDENCE_TOLERANCE_MM
        ]
        for index in touching:
            direction, ambiguous = element_static_approach(profile_segments[index], material)
            if ambiguous:
                return None, True, None
            if direction is not None and direction not in candidates:
                candidates.append(direction)
        direction, ambiguous = combine_directions(candidates)
        if direction is not None:
            _on_profile, on_seal = nearest_points(profile, material.boundary)
            return direction, False, [on_seal.x, on_seal.y]
        return None, True, None
    _on_profile, on_seal = nearest_points(profile, material.boundary)
    dx, dy = on_seal.x - _on_profile.x, on_seal.y - _on_profile.y
    length = math.hypot(dx, dy)
    if length <= COINCIDENCE_TOLERANCE_MM:
        return None, True, [on_seal.x, on_seal.y]
    return [dx / length, dy / length], False, [on_seal.x, on_seal.y]
