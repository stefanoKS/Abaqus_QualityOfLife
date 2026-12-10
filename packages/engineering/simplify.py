"""Mesh-only simplification of dense straight CAD runs into meshing spans.

The canonical model keeps every CAD edge, its identity, its arclength and its
selection ownership. What the mesher needs is only a *temporary* boundary
representation: a run of short, nearly collinear straight chords can be meshed as
one span between two retained vertices without changing the geometry the
engineer assigned.

Eligibility is deliberately narrow. A run is simplified only when every chord in
it is:

* a straight analytic line (arcs and native splines keep their exact OCC curve);
* not shared by two material regions (a bonded partition seam is never moved);
* not named by a local mesh-size control or any CAD selection;
* not adjacent to protected geometry.

Every candidate span is checked against the whole source section before it is
accepted: ordered source intervals, monotonic projection, a near-opposing-wall
guard, ring validity, per-region area and both directions of the source/FE
deviation. A rejected run keeps its original chords, so the effective policy is
reported per loop instead of silently coarsening a feature.

The near-wall guard knows which material ring every segment belongs to, so a
connected, smoothly continuing local arc of the *same* ring (including a
sub-tolerance 1 um spike) is not mistaken for an opposing wall, while a fold-back
lip, another ring or an open rigid profile always is. Corners are retained by the
deviation budget rather than by a fixed angle: a corner whose shortcut would move
the boundary by more than the budget is kept, and a sub-tolerance dogleg is
absorbed and recorded in the plan artifact as a mesh-only approximation.
:func:`grading_sizes` bounds the size transition beside a short retained chord and
re-meshes the reviewed mounting band at its support resolution so the physical
fixture keeps its nodes.

``spans`` maps mesh geometry back to ordered source CAD edges and projection
intervals, so an FE node is never attributed to a removed source vertex.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
import json
import math
from hashlib import sha256

from shapely.geometry import LineString, Point, Polygon
from shapely.strtree import STRtree

ALGORITHM = "boundary-spans-v1"
TOLERANCE_MM = 0.005  # deviation budget for one simplified span (mm)
CORNER_DEGREES = 15.0  # reported as a corner; retained only when it matters
CONTINUATION_GUARD_FACTOR = 2.0  # along-ring reach of one span endpoint (x guard)
CONTINUATION_TURN_DEGREES = 90.0  # a fold-back/lip turns further than this
GMSH_ALGORITHM = 6  # frontier-Delaunay for simplified boundaries
GMSH_RECOMBINATION = 1  # blossom recombination, same family as the legacy mesh
# Bounded size grading beside a short retained boundary chord. The target size
# at distance d from the chord is ``local + GROWTH * d`` capped at the nominal
# size and at ``EXTENT`` distance, so adjacent elements differ by about
# ``1 + GROWTH`` instead of one tiny cell bordering a nominal one. The extent
# keeps the ramp local: a wider ramp refines more cells than it needs to.
GRADE_SHORT_MM = 0.30  # retained chord shorter than this gets a bounded local size
GRADE_GROWTH = 0.50  # size increment per mm of distance to the short chord
GRADE_MIN_MM = 0.30  # floor for the local size at a short chord (nominal is 0.5)
GRADE_EXTENT_MM = 0.10  # the ramp only acts this close to the short chord
# The reviewed mounting fixture is a band of the filled seal boundary above its
# lowest point (the same rule the fixture selection uses). A band that the source
# chorded densely is the physical support set, so a simplified boundary keeps its
# resolution there: the band is meshed at ``FIXTURE_SIZE_MM`` and graded into the
# nominal size above it. A coarse band (median chord >= ``FIXTURE_DENSE_MM``)
# already carries its support set and is not re-densified.
FIXTURE_BAND_MM = 0.5  # mounting band above the lowest filled-boundary point
FIXTURE_DENSE_MM = 0.10  # only a band chorded denser than this is re-meshed
FIXTURE_SIZE_MM = 0.064  # reviewed mounting-band element size (restores 41 nodes)
FIXTURE_GROWTH = 0.50  # size increment per mm above the band
MIN_SPAN_EDGES = 2  # a span only exists when it covers at least two chords
AREA_RELATIVE_TOLERANCE = 2e-3  # per simplified ring
RETRY_DIVISOR = 2  # tighten locally when a run fails its own check
MAX_RETRIES = 2
REVERSE_SAMPLES = 9  # samples across one FE span for the FE -> source direction


@dataclass(frozen=True)
class Span:
    """One straight mesh-only span covering an ordered run of source edges.

    ``edges`` keeps ``(edge_id, t0, t1)`` where ``t`` is the normalised
    projection of the source edge's endpoints on the span chord from ``a`` to
    ``b``. ``a_id``/``b_id`` are the exact source vertices the OCC line uses.
    """

    id: str
    a: tuple[float, float]
    b: tuple[float, float]
    a_id: str
    b_id: str
    edges: tuple[tuple[str, float, float], ...]

    @property
    def length(self):
        return math.dist(self.a, self.b)


@dataclass(frozen=True)
class Plan:
    tolerance: float
    spans: tuple[Span, ...]
    edge_span: dict[str, str]
    max_deviation: float
    source_edges: int
    line_edges: int
    protected_edges: tuple[str, ...]
    fallback_loops: tuple[str, ...]
    # Evidence for the plan artifact: how the near-opposing-wall guard classified
    # its hits, and which sub-tolerance doglegs the deviation budget absorbed.
    guard: dict = field(default_factory=dict)
    absorbed_doglegs: tuple[dict, ...] = ()

    def signature(self):
        payload = {
            "algorithm": ALGORITHM,
            "tolerance": self.tolerance,
            "spans": [
                {
                    "id": span.id,
                    "a": list(span.a),
                    "b": list(span.b),
                    "edges": [list(item) for item in span.edges],
                }
                for span in self.spans
            ],
            "protected": list(self.protected_edges),
        }
        return sha256(
            json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest()


_CACHE: dict[tuple, Plan] = {}
_CACHE_LIMIT = 8


def _faces_at_edge(project):
    result = {}
    for face in project.material_regions:
        for loop in face.loops:
            for token in loop:
                result.setdefault(token.lstrip("-"), []).append(face.id)
    return result


def _protected_edges(project, faces_at_edge):
    """Edges whose identity or local geometry must survive meshing unchanged."""
    protected = set()
    for edge_id, uses in faces_at_edge.items():
        if len(uses) > 1:
            protected.add(edge_id)
    protected.update(project.mesh.local)
    if project.is_otr:
        from .otr import bond_edges
        protected.update(bond_edges(project, required=False))
    if project.is_welt:
        xy = {v.id: v.xyz for v in project.vertices}
        protected.update(e.id for e in project.edges if e.kind == 'line' and
                         max(abs(xy[e.start][1]), abs(xy[e.end][1])) < 1e-7)
    selected = {entity for selection in project.selections for entity in selection.entities}
    for edge in project.edges:
        if edge.id in selected or edge.start in selected or edge.end in selected:
            protected.add(edge.id)
        if edge.kind != "line":
            protected.add(edge.id)
    return protected


def _loop_vertices(project, loop):
    """Ordered start vertex per loop item plus the items themselves."""
    edges = {edge.id: edge for edge in project.edges}
    vertices = {vertex.id: vertex.xyz for vertex in project.vertices}
    points = []
    items = []
    for token in loop:
        edge = edges[token.lstrip("-")]
        reverse = token.startswith("-")
        start = edge.end if reverse else edge.start
        items.append((edge, reverse))
        if not points:
            points.append(vertices[start])
        points.append(vertices[edge.start if reverse else edge.end])
    if len(points) > 1 and points[0] == points[-1]:
        points.pop()
    if len(points) != len(items):
        return None, None
    return points, items


def _turn_degrees(previous, current, following):
    ax, ay = current[0] - previous[0], current[1] - previous[1]
    bx, by = following[0] - current[0], following[1] - current[1]
    la, lb = math.hypot(ax, ay), math.hypot(bx, by)
    if la <= 1e-12 or lb <= 1e-12:
        return 180.0
    cosine = max(-1.0, min(1.0, (ax * bx + ay * by) / (la * lb)))
    return math.degrees(math.acos(cosine))


def _path_deviation(points):
    """Worst distance of an interior vertex of ``points`` to its end chord."""
    if len(points) <= 2:
        return 0.0
    a, b = points[0], points[-1]
    return max(_point_segment_distance(point, a, b) for point in points[1:-1])


def _douglas_peucker(points, tolerance, forced):
    """Retain endpoints and every vertex whose deviation exceeds ``tolerance``.

    ``forced`` vertices (real corners) are always retained. The bound applies to
    every skipped source vertex; since each source chord is straight, it also
    bounds the whole source chain's distance to the retained chord.
    """
    keep = {0, len(points) - 1} | set(forced)
    stack = [(0, len(points) - 1)]
    while stack:
        first, last = stack.pop()
        if last <= first + 1:
            continue
        ax, ay = points[first][0], points[first][1]
        bx, by = points[last][0], points[last][1]
        dx, dy = bx - ax, by - ay
        length = math.hypot(dx, dy)
        worst = -1.0
        index = None
        for probe in range(first + 1, last):
            px, py = points[probe][0], points[probe][1]
            if length <= 1e-18:
                distance = math.hypot(px - ax, py - ay)
            else:
                t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (length * length)))
                distance = math.hypot(px - (ax + t * dx), py - (ay + t * dy))
            if distance > worst:
                worst = distance
                index = probe
        if worst > tolerance and index is not None:
            keep.add(index)
            stack.append((first, index))
            stack.append((index, last))
    return sorted(keep)


def _projections(points, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    length2 = dx * dx + dy * dy
    if length2 <= 1e-18:
        return None
    values = [
        max(0.0, min(1.0, ((x - a[0]) * dx + (y - a[1]) * dy) / length2))
        for x, y, *_ in points
    ]
    if any(second < first - 1e-9 for first, second in zip(values, values[1:])):
        return None
    return values


class Guard:
    """Near-opposing-wall and source-segment lookup for candidate spans.

    A candidate is rejected when geometry unrelated to the run comes within
    ``guard_mm`` of its chord or of a source vertex it would remove. "Unrelated"
    is the important word: a dense ring is meshed by cutting *along* one
    continuous, smooth arc, so the immediate continuation of that same arc at
    either end of the span is part of the run being approximated, not an
    opposing wall. Checking only Euclidean distance cannot tell the two apart --
    a 1 um chord two steps along the same ring is always closer than the guard --
    so every hit on the same material ring is classified explicitly:

    * **same-ring continuation** -- connected along-ring arc distance to the run
      within ``CONTINUATION_GUARD_FACTOR * guard``, accumulated turn through the
      connecting vertices within ``CONTINUATION_TURN_DEGREES``, a chord
      direction consistent with the span's travel direction, and a connecting
      path that itself lies inside the simplification deviation budget. This is
      the local arc the span is allowed to approximate.
    * **real wall** -- another ring (or an open rigid profile, or a protected
      seam) close by; a fold-back/lip on the *same* ring (the connected arc turns
      further than the limit, so the two sides face each other); a corner that
      reverses the travel direction; or same-ring geometry so far along the ring
      that it is an opposing surface rather than the local continuation.

    Connected arc distance is what distinguishes a lip that folds back on itself
    (small Euclidean gap, long connected arc) from a smooth continuation (small
    Euclidean gap, small connected arc); the deviation budget is what
    distinguishes a sub-tolerance 1 um spike, which the span may absorb, from a
    fold whose connected arc bulges beyond what the span is allowed to change.
    """

    def __init__(self, project, protected, guard_mm, tolerance=TOLERANCE_MM):
        from .geometry import sample_edges

        self.guard = guard_mm
        self.tolerance = tolerance
        self.continuation = max(guard_mm * CONTINUATION_GUARD_FACTOR, guard_mm + 1e-6)
        self.protected = set(protected)
        self.segments = []
        self.owner = []
        self.vertices = []
        samples = sample_edges(project)
        for edge in project.edges:
            points = samples[edge.id]
            for first, second in zip(points, points[1:]):
                self.segments.append((first[0], first[1], second[0], second[1]))
                self.owner.append(edge.id)
                self.vertices.append(
                    ((round(first[0], 9), round(first[1], 9)),
                     (round(second[0], 9), round(second[1], 9)))
                )
        self.lines = [
            LineString([(x0, y0), (x1, y1)]) for x0, y0, x1, y1 in self.segments
        ]
        self.tree = STRtree(self.lines)
        self.stats = Counter(
            {
                "candidates": 0,
                "same_ring_only": 0,
                "same_ring_hits": 0,
                "real_wall": 0,
                "shared_vertex_segments": 0,
            }
        )
        self._build_rings(project)

    def _build_rings(self, project):
        """Connected along-ring arc context for every material loop."""
        vertices = {vertex.id: vertex.xyz for vertex in project.vertices}
        edges = {edge.id: edge for edge in project.edges}
        self.ring_of = {}
        self.rings = {}
        for face in project.material_regions:
            for loop_index, loop in enumerate(face.loops):
                ids, points = [], []
                for token in loop:
                    edge = edges[token.lstrip("-")]
                    ids.append(edge.id)
                    points.append(vertices[edge.end if token.startswith("-") else edge.start])
                count = len(ids)
                if count < 3:
                    continue
                lengths = [
                    math.dist(points[index], points[(index + 1) % count])
                    for index in range(count)
                ]
                starts, running = [], 0.0
                for length in lengths:
                    starts.append(running)
                    running += length
                turns = [
                    _turn_degrees(
                        points[index - 1], points[index], points[(index + 1) % count]
                    )
                    for index in range(count)
                ]
                key = (face.id, loop_index)
                index_of = {}
                for position, edge_id in enumerate(ids):
                    index_of.setdefault(edge_id, position)
                self.rings[key] = {
                    "ids": ids,
                    "points": points,
                    "lengths": lengths,
                    "turns": turns,
                    "starts": starts,
                    "total": running,
                    "count": count,
                    "index": index_of,
                }
                for edge_id in ids:
                    self.ring_of.setdefault(edge_id, key)

    def _same_ring_continuation(self, chain, owner, points):
        """True when ``owner`` is the smooth local continuation of ``chain``."""
        key = self.ring_of.get(chain[0])
        if key is None or self.ring_of.get(owner) != key:
            return False
        ring = self.rings.get(key)
        if ring is None:
            return False
        first = ring["index"].get(chain[0])
        last = ring["index"].get(chain[-1])
        position = ring["index"].get(owner)
        if first is None or last is None or position is None:
            return False
        count = ring["count"]
        covered = (last - first) % count + 1
        if len(chain) != covered:
            return False  # not one contiguous run in this ring
        if (position - first) % count < covered:
            return False  # the owner is inside the run being replaced
        span_dx = points[-1][0] - points[0][0]
        span_dy = points[-1][1] - points[0][1]
        owner_dx = ring["points"][(position + 1) % count][0] - ring["points"][position][0]
        owner_dy = ring["points"][(position + 1) % count][1] - ring["points"][position][1]
        if span_dx * owner_dx + span_dy * owner_dy <= 0.0:
            return False  # the continuation travels back against the span
        forward = (position - last - 1) % count
        backward = (first - position - 1) % count
        for steps, reverse in ((forward, False), (backward, True)):
            arc, turn = 0.0, 0.0
            if not reverse:
                for step in range(steps):
                    arc += ring["lengths"][(last + 1 + step) % count]
                # Vertices strictly after the run endpoint; the corner at the
                # span endpoint itself is preserved and must not count.
                for vertex in range(last + 2, last + 2 + steps):
                    turn += ring["turns"][vertex % count]
                walk = [
                    ring["points"][vertex % count]
                    for vertex in range(last + 1, position + 1)
                ]
            else:
                for step in range(steps):
                    arc += ring["lengths"][(position + 1 + step) % count]
                for vertex in range(position, position + steps):
                    turn += ring["turns"][vertex % count]
                walk = [
                    ring["points"][vertex % count]
                    for vertex in range(first, position, -1)
                ]
            if arc > self.continuation or turn > CONTINUATION_TURN_DEGREES:
                continue
            # The connected arc must itself fit inside the simplification budget:
            # a 1 um spike or sub-tolerance jog is part of the run the span may
            # approximate, while a lip that folds back far enough to be a real
            # material feature bulges beyond the budget and stays a wall.
            if _path_deviation(walk) <= self.tolerance + 1e-9:
                return True
        return False

    def near_wall(self, points, chain):
        """True when unrelated geometry lies inside the near-contact guard.

        Both the span chord and every source vertex it would replace are checked.
        A chord can clear an opposing wall while the vertex it removes was the
        actual near-contact point, so checking only the chord would silently
        change a thin-gap or lip measurement.
        """
        chain = list(chain)
        owned = set(chain)
        chain_vertices = set()
        for index, edge_id in enumerate(self.owner):
            if edge_id in owned:
                chain_vertices.update(self.vertices[index])
        a, b = points[0], points[-1]
        probes = [LineString([(a[0], a[1]), (b[0], b[1])])]
        probes.extend(Point(point[0], point[1]) for point in points[1:-1])
        continuation = 0
        wall = 0
        for probe in probes:
            for index in self.tree.query(probe, predicate="dwithin", distance=self.guard):
                index = int(index)
                if self.owner[index] in owned:
                    continue
                if set(self.vertices[index]) & chain_vertices:
                    self.stats["shared_vertex_segments"] += 1
                    continue
                if self.lines[index].distance(probe) >= self.guard:
                    continue
                if self._same_ring_continuation(chain, self.owner[index], points):
                    continuation += 1
                    continue
                wall += 1
        self.stats["candidates"] += 1
        self.stats["same_ring_hits"] += continuation
        if wall:
            self.stats["real_wall"] += 1
            return True
        if continuation:
            self.stats["same_ring_only"] += 1
        return False


def _accepted(points, edge_ids, tolerance, guard):
    """Accepted spans for one polyline, tightening locally where a check fails.

    ``points`` is the source polyline (a run, or a closed ring with its first
    point repeated) and ``edge_ids[k]`` is the source edge of the chord
    ``points[k] -> points[k+1]``. A span that fails the near-wall guard or the
    monotonic projection is split at its midpoint and re-checked, so only the
    rejected locality keeps its original chords.

    Corners are detected by their *effect*, not by a fixed angle: a real corner
    is one whose shortcut would move the boundary by more than the
    simplification budget, and the Douglas-Peucker distance criterion below
    always retains it. A corner small enough to fit inside the budget is a
    sub-tolerance dogleg (a digitising jog or a 1 um fold) and is absorbed as a
    mesh-only approximation, recorded by :func:`_absorbed_doglegs`.
    """
    keep = _douglas_peucker(points, tolerance, ())
    spans = []
    stack = list(zip(keep, keep[1:]))
    while stack:
        first, last = stack.pop()
        if last - first < MIN_SPAN_EDGES:
            continue
        a, b = points[first], points[last]
        chain = edge_ids[first:last]
        if guard.near_wall(points[first:last + 1], chain):
            middle = (first + last) // 2
            stack.append((first, middle))
            stack.append((middle, last))
            continue
        values = _projections(points[first:last + 1], a, b)
        if values is None:
            middle = (first + last) // 2
            stack.append((first, middle))
            stack.append((middle, last))
            continue
        spans.append(
            {
                "a": a,
                "b": b,
                "edges": [
                    (edge_ids[first + offset], values[offset], values[offset + 1])
                    for offset in range(last - first)
                ],
            }
        )
    spans.sort(key=lambda item: (item["a"][0], item["a"][1], item["b"][0]))
    return spans


def _candidate_spans(points, items, tolerance, guard):
    """Spans for one ordered run (both endpoints fixed)."""
    edge_ids = [items[index][0].id for index in range(len(items))]
    return _accepted(points, edge_ids, tolerance, guard)


def _cyclic_candidates(points, items, tolerance, guard):
    """Spans for a loop whose every edge is eligible (closed-loop seam included)."""
    ring = list(points) + [points[0]]
    edge_ids = [items[index % len(items)][0].id for index in range(len(ring) - 1)]
    return _accepted(ring, edge_ids, tolerance, guard)


def _run_candidates(project, loop, tolerance, guard):
    """Candidate spans for one loop at one tolerance, in loop traversal order."""
    points, items = _loop_vertices(project, loop)
    if points is None:
        return None
    count = len(items)
    eligible = [
        index
        for index, (edge, _reverse) in enumerate(items)
        if edge.kind == "line" and edge.id not in guard.protected
    ]
    if len(eligible) < MIN_SPAN_EDGES:
        return []
    protected_index = [
        index
        for index, (edge, _reverse) in enumerate(items)
        if edge.kind != "line" or edge.id in guard.protected
    ]
    if not protected_index:
        return _cyclic_candidates(points, items, tolerance, guard)
    start = protected_index[0]
    order = list(range(start + 1, count)) + list(range(0, start + 1))
    rotated_points = [points[index] for index in order]
    rotated_items = [items[index] for index in order]
    spans = []
    run = []
    for index, (edge, _reverse) in enumerate(rotated_items):
        if edge.kind == "line" and edge.id not in guard.protected:
            run.append(index)
        else:
            if run:
                spans.extend(
                    _candidate_spans(
                        rotated_points[run[0]:run[-1] + 2],
                        rotated_items[run[0]:run[-1] + 1],
                        tolerance,
                        guard,
                    )
                )
            run = []
    if run:
        spans.extend(
            _candidate_spans(
                rotated_points[run[0]:run[-1] + 2],
                rotated_items[run[0]:run[-1] + 1],
                tolerance,
                guard,
            )
        )
    return spans


def _simplified_ring(project, loop, spans):
    """The loop as the mesh will traverse it: spans plus original edge curves."""
    from .geometry import sample_edges

    samples = sample_edges(project)
    edges = {edge.id: edge for edge in project.edges}
    span_at = {edge_id: span for span in spans for edge_id, _t0, _t1 in span["edges"]}
    points = []
    for token in loop:
        edge_id = token.lstrip("-")
        span = span_at.get(edge_id)
        if span is not None:
            if not points or points[-1] != span["a"]:
                points.append(span["a"])
            continue
        curve = samples[edge_id]
        if token.startswith("-"):
            curve = curve[::-1]
        for point in curve:
            if not points or points[-1] != point:
                points.append(point)
    if len(points) > 1 and points[0] == points[-1]:
        points.pop()
    return points


def _source_ring(project, loop):
    from .geometry import sample_edges

    samples = sample_edges(project)
    points = []
    for token in loop:
        curve = samples[token.lstrip("-")]
        if token.startswith("-"):
            curve = curve[::-1]
        for point in curve:
            if not points or points[-1] != point:
                points.append(point)
    if len(points) > 1 and points[0] == points[-1]:
        points.pop()
    return points


def _deviation(source, simplified):
    """Symmetric worst deviation at source/FE boundary samples, in millimetres."""
    from shapely.geometry import Point

    if len(source) < 2 or len(simplified) < 2:
        return math.inf
    source_lines = [
        LineString([(a[0], a[1]), (b[0], b[1])])
        for a, b in zip(source, source[1:] + source[:1])
    ]
    simplified_lines = [
        LineString([(a[0], a[1]), (b[0], b[1])])
        for a, b in zip(simplified, simplified[1:] + simplified[:1])
    ]
    source_tree = STRtree(source_lines)
    simplified_tree = STRtree(simplified_lines)

    def nearest_distance(probe, tree, lines):
        # The tree's nearest lookup is exact; a bbox query can return a distant
        # segment whose axis-aligned box happens to contain the probe.
        return probe.distance(lines[int(tree.nearest(probe))])

    forward = 0.0
    for point in source:
        probe = Point(point[0], point[1])
        forward = max(forward, nearest_distance(probe, simplified_tree, simplified_lines))
    backward = 0.0
    for a, b in zip(simplified, simplified[1:] + simplified[:1]):
        for step in range(REVERSE_SAMPLES):
            t = step / (REVERSE_SAMPLES - 1)
            probe = Point(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
            backward = max(backward, nearest_distance(probe, source_tree, source_lines))
    return max(forward, backward)


def _validate(project, loop, spans, tolerance):
    """Ring checks: topology, area and both-direction deviation."""
    if not spans:
        return None
    source = _source_ring(project, loop)
    simplified = _simplified_ring(project, loop, spans)
    if len(simplified) < 3:
        return None
    ring = Polygon([(point[0], point[1]) for point in simplified])
    original = Polygon([(point[0], point[1]) for point in source])
    if not ring.is_valid or ring.area <= 0 or not original.is_valid:
        return None
    if abs(ring.area - original.area) > max(AREA_RELATIVE_TOLERANCE * original.area, 1e-6):
        return None
    deviation = _deviation(source, simplified)
    if not math.isfinite(deviation) or deviation > tolerance + 1e-9:
        return None
    return deviation


def _point_segment_distance(point, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    length = dx * dx + dy * dy
    if length <= 1e-18:
        return math.hypot(point[0] - a[0], point[1] - a[1])
    t = max(0.0, min(1.0, ((point[0] - a[0]) * dx + (point[1] - a[1]) * dy) / length))
    return math.hypot(point[0] - (a[0] + t * dx), point[1] - (a[1] + t * dy))


def _absorbed_doglegs(project, loop, spans, edge_span):
    """Sharp source vertices removed by the deviation budget, with their error.

    These are the explicitly recorded mesh-only sub-tolerance doglegs: a
    digitising jog or a 1 um fold whose whole influence fits inside
    :data:`TOLERANCE_MM`. A corner that matters is never removed because the
    Douglas-Peucker distance criterion keeps it.
    """
    if not spans:
        return []
    points, items = _loop_vertices(project, loop)
    if points is None:
        return []
    simplified = _simplified_ring(project, loop, spans)
    kept = {(round(point[0], 9), round(point[1], 9)) for point in simplified}
    covering = {}
    for span in spans:
        for edge_id, _t0, _t1 in span["edges"]:
            covering[edge_id] = span
    count = len(points)
    result = []
    for index in range(count):
        turn = _turn_degrees(points[index - 1], points[index], points[(index + 1) % count])
        if turn < CORNER_DEGREES:
            continue
        key = (round(points[index][0], 9), round(points[index][1], 9))
        if key in kept:
            continue
        span = covering.get(items[index][0].id) or covering.get(items[index - 1][0].id)
        if span is None:
            continue
        deviation = _point_segment_distance(points[index], span["a"], span["b"])
        if deviation > TOLERANCE_MM + 1e-9:
            continue
        result.append(
            {
                "vertex": _vertex_id(project, points[index]),
                "xy": [points[index][0], points[index][1]],
                "turn_deg": turn,
                "prev_edge": items[index - 1][0].id,
                "next_edge": items[index][0].id,
                "deviation_mm": deviation,
                "span": edge_span.get(items[index][0].id)
                or edge_span.get(items[index - 1][0].id),
            }
        )
    return result


def _plan(project, tolerance, guard_mm):
    faces_at_edge = _faces_at_edge(project)
    protected = _protected_edges(project, faces_at_edge)
    guard = Guard(project, protected, max(guard_mm, tolerance * 2.0), tolerance)
    spans = []
    edge_span = {}
    fallback = []
    accepted_loops = []
    max_deviation = 0.0
    for face in sorted(project.material_regions, key=lambda item: item.id):
        for loop_index, loop in enumerate(face.loops):
            accepted = None
            deviation = 0.0
            local = tolerance
            for _attempt in range(MAX_RETRIES + 1):
                candidate = _run_candidates(project, loop, local, guard)
                if candidate:
                    measured = _validate(project, loop, candidate, local)
                    if measured is not None:
                        accepted = candidate
                        deviation = measured
                        break
                local /= RETRY_DIVISOR
            if accepted is None:
                by_id = {edge.id: edge for edge in project.edges}
                line_edges = [
                    token.lstrip("-")
                    for token in loop
                    if by_id[token.lstrip("-")].kind == "line"
                ]
                if len(line_edges) >= MIN_SPAN_EDGES:
                    fallback.append(f"{face.id}:{loop_index}")
                continue
            max_deviation = max(max_deviation, deviation)
            accepted_loops.append((loop, accepted))
            for item in accepted:
                a_id = _vertex_id(project, item["a"])
                b_id = _vertex_id(project, item["b"])
                if a_id is None or b_id is None:
                    continue
                identifier = f"s{len(spans) + 1}"
                span = Span(
                    id=identifier,
                    a=(item["a"][0], item["a"][1]),
                    b=(item["b"][0], item["b"][1]),
                    a_id=a_id,
                    b_id=b_id,
                    edges=tuple(item["edges"]),
                )
                spans.append(span)
                for edge_id, _t0, _t1 in span.edges:
                    edge_span[edge_id] = identifier
    absorbed = []
    for loop, accepted in accepted_loops:
        absorbed.extend(_absorbed_doglegs(project, loop, accepted, edge_span))
    guard_stats = dict(guard.stats)
    guard_stats.update(
        {
            "guard_mm": guard.guard,
            "continuation_mm": guard.continuation,
            "continuation_turn_deg": CONTINUATION_TURN_DEGREES,
            "material_rings": len(guard.rings),
        }
    )
    return Plan(
        tolerance=tolerance,
        spans=tuple(spans),
        edge_span=edge_span,
        max_deviation=max_deviation,
        source_edges=len(project.edges),
        line_edges=sum(1 for edge in project.edges if edge.kind == "line"),
        protected_edges=tuple(sorted(protected)),
        fallback_loops=tuple(fallback),
        guard=guard_stats,
        absorbed_doglegs=tuple(absorbed),
    )


def _vertex_id(project, point):
    for vertex in project.vertices:
        if math.dist(vertex.xyz[:2], point[:2]) <= 1e-9:
            return vertex.id
    return None


def _key(project):
    return (
        project.formulation,
        tuple(sorted(project.extrusion.otr.bond_edges)) if project.is_otr else (),
        tuple(
            (edge.id, edge.start, edge.end, edge.kind, edge.center, edge.sweep)
            for edge in project.edges
        ),
        tuple(
            (face.id, tuple(tuple(loop) for loop in face.loops), face.material is not None)
            for face in project.faces
        ),
        tuple(sorted(project.mesh.local.items())),
        tuple((selection.id, tuple(selection.entities)) for selection in project.selections),
        tuple((component.id, component.role) for component in project.components),
        tuple((vertex.id, vertex.xyz) for vertex in project.vertices),
    )


def plan(project, tolerance=TOLERANCE_MM, guard_mm=0.02):
    """Return the cached mesh-only span plan for ``project``."""
    key = (_key(project), float(tolerance), float(guard_mm))
    cached = _CACHE.get(key)
    if cached is not None:
        return cached
    result = _plan(project, tolerance, guard_mm)
    if len(_CACHE) >= _CACHE_LIMIT:
        _CACHE.pop(next(iter(_CACHE)))
    _CACHE[key] = result
    return result


def policy(project, tolerance=TOLERANCE_MM, guard_mm=0.02):
    """Effective meshing policy for mesh compatibility, or ``None`` when unchanged.

    ``None`` keeps every historical digest byte-identical for a model that is
    not simplified at all. When a span exists the policy is part of the digest,
    so a changed tolerance or protected selection can never silently reuse a
    mesh whose boundary was built under the previous policy.
    """
    result = plan(project, tolerance, guard_mm)
    if not result.spans:
        return None
    return {
        "algorithm": ALGORITHM,
        "tolerance_mm": result.tolerance,
        # The mesh-only boundary uses these Gmsh settings; a policy change must
        # never reuse a mesh built with the old ones.
        "gmsh": {"algorithm": GMSH_ALGORITHM, "recombination": GMSH_RECOMBINATION},
        "grading": {
            "short_mm": GRADE_SHORT_MM,
            "growth": GRADE_GROWTH,
            "min_mm": GRADE_MIN_MM,
            "extent_mm": GRADE_EXTENT_MM,
            "fixture_band_mm": FIXTURE_BAND_MM,
            "fixture_dense_mm": FIXTURE_DENSE_MM,
            "fixture_size_mm": FIXTURE_SIZE_MM,
            "fixture_growth": FIXTURE_GROWTH,
        },
        "signature": result.signature(),
    }


def fixture_band(project):
    """Mounting band above the lowest filled-boundary point, and its mesh size.

    The reviewed fixture is the band of filled-seal boundary within
    :data:`FIXTURE_BAND_MM` of its lowest point (the rule the fixture selection
    uses). A band that the source chorded densely is the physical support set, so
    a simplified boundary re-meshes it at :data:`FIXTURE_SIZE_MM` instead of
    losing the nodes the reviewed deck fixes. A band whose median source chord is
    already at or above :data:`FIXTURE_DENSE_MM` carries its own support set and
    is left alone. Returns ``(band_top_y, size_or_None, median_chord_or_None)``.
    """
    edges = {edge.id: edge for edge in project.edges}
    vertices = {vertex.id: vertex.xyz for vertex in project.vertices}
    outer = [
        edges[token.lstrip("-")]
        for face in project.material_regions
        for token in face.loops[0]
    ]
    if not outer:
        return None, None, None
    lowest = min(vertices[vid][1] for edge in outer for vid in (edge.start, edge.end))
    band_top = lowest + FIXTURE_BAND_MM
    chords = sorted(
        math.dist(vertices[edge.start], vertices[edge.end])
        for edge in outer
        if vertices[edge.start][1] <= band_top and vertices[edge.end][1] <= band_top
    )
    if not chords:
        return band_top, None, None
    median = chords[len(chords) // 2]
    return band_top, (FIXTURE_SIZE_MM if median < FIXTURE_DENSE_MM else None), median


def grading_sizes(project, result):
    """Target size per OCC point: short retained chords and the mounting band.

    Only a simplified boundary is graded: an unsimplified model keeps the
    historical mesh byte-for-byte, so nothing here may change it. For a span
    boundary the FE has long spans beside short retained chords, and a nominal
    cell next to a 50 um chord is the outlier this ramp removes. The size grows
    linearly with distance at :data:`GRADE_GROWTH`, which bounds the adjacent
    element ratio at about ``1 + GRADE_GROWTH``. The mounting band is meshed at
    its reviewed resolution and grows into the nominal size above the band.
    """
    if not result.spans:
        return {}
    vertices = {vertex.id: vertex.xyz for vertex in project.vertices}
    edges_by_id = {edge.id: edge for edge in project.edges}
    outer_vertices = set()
    material = set()
    for face in project.material_regions:
        for loop in face.loops:
            for token in loop:
                material.add(token.lstrip("-"))
        for token in face.loops[0]:
            edge = edges_by_id[token.lstrip("-")]
            outer_vertices.update((edge.start, edge.end))
    features = []
    for edge in project.edges:
        if edge.kind != "line" or edge.id in result.edge_span or edge.id not in material:
            continue
        a, b = vertices[edge.start], vertices[edge.end]
        length = math.dist(a, b)
        if length < GRADE_SHORT_MM:
            features.append(
                ((0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])), max(length, GRADE_MIN_MM))
            )
    band_top, band_size, _median = fixture_band(project)
    sizes = {}
    for vertex in project.vertices:
        x, y = vertex.xyz[0], vertex.xyz[1]
        size = project.mesh.size
        for (fx, fy), local in features:
            distance = math.hypot(x - fx, y - fy)
            if distance > GRADE_EXTENT_MM:
                continue
            size = min(size, local + GRADE_GROWTH * distance)
        if band_size is not None and vertex.id in outer_vertices:
            size = min(
                size, band_size + FIXTURE_GROWTH * max(0.0, y - band_top)
            )
        if size < project.mesh.size:
            sizes[vertex.id] = size
    return sizes


def as_dict(result):
    """Serialise a plan into the mesh artifact's ``meshing`` block.

    The guard and dogleg evidence keys are only written when the plan actually
    spans something. An unsimplified model therefore serialises exactly the keys
    it always had, so its historical ``mesh.json`` digest stays byte-identical.
    """
    payload = {
        "algorithm": ALGORITHM,
        "tolerance_mm": result.tolerance,
        "source_edges": result.source_edges,
        "line_edges": result.line_edges,
        "protected_edges": list(result.protected_edges),
        "fallback_loops": list(result.fallback_loops),
        "max_deviation_mm": result.max_deviation,
        "span_count": len(result.spans),
        "simplified_edges": len(result.edge_span),
        "retained_vertices": len(
            {span.a_id for span in result.spans} | {span.b_id for span in result.spans}
        ),
        "spans": [
            {
                "id": span.id,
                "a": list(span.a),
                "b": list(span.b),
                "a_id": span.a_id,
                "b_id": span.b_id,
                "edges": [list(item) for item in span.edges],
            }
            for span in result.spans
        ],
    }
    if result.spans:
        payload["guard"] = dict(result.guard)
        payload["absorbed_doglegs"] = [dict(item) for item in result.absorbed_doglegs]
    return payload
