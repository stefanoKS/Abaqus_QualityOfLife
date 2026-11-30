"""Measure the produced FE boundary against the analytic drawing curves.

A display tessellation is not evidence: it is produced by the same tolerance it
is supposed to prove. These helpers evaluate the source curve independently
(analytic line/arc, or the canonical spline) and measure the distance from those
samples to the mesh boundary polyline, between nodes as well as at nodes.

Both directions are measured. Arc and spline samples follow the canonical curve.
Reverse probes stay on the FE chain assigned to the corresponding CAD edge.

When the mesher used a simplified span, the projected interval on the span is the FE
boundary for each source edge, so no removed source vertex is claimed to own an FE node.
"""

import math

from shapely import distance, points
from shapely.geometry import LineString, Polygon

from .spline import curve as spline_curve

DEFAULT_SAMPLES = 400
REVERSE_SAMPLES = 7  # samples across each FE boundary segment


class InvalidMeshContour(ValueError):
    """A candidate FE contour crosses itself or pinches a material wall closed."""


def _lerp(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, 0.0)


def source_samples(project, edge, count=DEFAULT_SAMPLES):
    """Points on the exact curve of ``edge``; independent of the display sampling."""
    vertices = {vertex.id: vertex.xyz for vertex in project.vertices}
    a, b = vertices[edge.start], vertices[edge.end]
    if edge.kind == "line":
        # A straight chord is its own exact sample set: the farthest point of a
        # segment from a convex boundary is one of its endpoints.
        return [a, b]
    if edge.kind == "arc":
        centre = edge.center
        radius = math.dist(a, centre)
        start = math.atan2(a[1] - centre[1], a[0] - centre[0])
        return [
            (
                centre[0] + radius * math.cos(start + edge.sweep * index / (count - 1)),
                centre[1] + radius * math.sin(start + edge.sweep * index / (count - 1)),
                0.0,
            )
            for index in range(count)
        ]
    spline = spline_curve(edge.spline)
    return [
        tuple(spline.point(spline.max_t * index / (count - 1))) for index in range(count)
    ]


def _segment_distance(point, a, b):
    ax, ay = a[0], a[1]
    bx, by = b[0], b[1]
    dx, dy = bx - ax, by - ay
    length = dx * dx + dy * dy
    if length <= 1e-18:
        return math.dist(point[:2], (ax, ay))
    t = ((point[0] - ax) * dx + (point[1] - ay) * dy) / length
    t = min(1.0, max(0.0, t))
    return math.dist(point[:2], (ax + t * dx, ay + t * dy))


def polyline_deviation(samples, polyline):
    """Worst distance from ``samples`` to the polyline, measured between nodes."""
    points = [tuple(point) for point in polyline]
    if len(points) < 2:
        return math.inf
    worst = 0.0
    for point in samples:
        best = min(
            _segment_distance(point, points[i], points[i + 1]) for i in range(len(points) - 1)
        )
        worst = max(worst, best)
    return worst


def edge_polyline(mesh, edge_id, closed=False, *, coordinates=None):
    """Ordered boundary polyline of one edge, closed when the edge is a loop.

    A closed curve shares its start and end vertex, so the mesh stores the seam
    node once; the final segment that returns to it has to be restored before the
    boundary can be compared with the source curve.
    """
    if coordinates is None:
        coordinates = {node["id"]: node["xyz"] for node in mesh["nodes"]}
    labels = mesh["edge_nodes"].get(edge_id, [])
    points = [coordinates[label] for label in labels if label in coordinates]
    if closed and len(points) > 2:
        points.append(points[0])
    return points


def _span_lookup(mesh):
    spans = (mesh.get("meshing") or {}).get("spans") or []
    by_edge = {}
    for span in spans:
        for edge_id, t0, t1 in span["edges"]:
            by_edge[edge_id] = (span, t0, t1)
    return by_edge


def _reverse_deviation(source, fe_points):
    """Maximum sampled FE-to-CAD error on one ordered, owned edge."""
    line = LineString([p[:2] for p in source])
    # For a straight source segment distance is convex along any FE side.
    probes = [pt[:2] for pt in fe_points]
    if len(source) > 2:
        for a, b in zip(fe_points, fe_points[1:]):
            probes.extend(
                _lerp(a, b, i / (REVERSE_SAMPLES - 1))[:2] for i in range(1, REVERSE_SAMPLES - 1)
            )
    return float(distance(points(probes), line).max())


def measure(project, mesh, samples=DEFAULT_SAMPLES):
    """Measure each analysed FE boundary against its own CAD edge in both directions."""
    roles = {component.id: component.role for component in project.components}
    edges = {edge.id: edge for edge in project.edges}
    spans = _span_lookup(mesh)
    coordinates = {node["id"]: node["xyz"] for node in mesh["nodes"]}
    groups = ["outerWs", "cavity", "door"]
    if project.analysis.mode == "body_then_door":
        groups.append("body")
    forward = {group: {} for group in groups}
    reverse = {group: {} for group in groups}
    boundaries = {}

    def measure_edge(edge_id, group):
        if edge_id not in boundaries:
            edge = edges[edge_id]
            source = source_samples(project, edge, samples)
            if edge_id in spans:
                span, t0, t1 = spans[edge_id]
                # Each retained straight span represents several source edges.
                # Its projection interval is the FE geometry owned by this edge.
                chain = [_lerp(span["a"], span["b"], t) for t in (t0, t1)]
                if math.dist(chain[-1][:2], source[0][:2]) < math.dist(chain[0][:2], source[0][:2]):
                    chain.reverse()
            else:
                chain = edge_polyline(mesh, edge_id, edge.start == edge.end, coordinates=coordinates)
            if len(chain) < 2:
                raise ValueError(f"Missing FE boundary discretization for {edge_id}.")
            boundaries[edge_id] = (
                chain, polyline_deviation(source, chain), _reverse_deviation(source, chain)
            )
        chain, cad_error, fe_error = boundaries[edge_id]
        forward[group][edge_id] = cad_error
        reverse[group][edge_id] = fe_error
        return chain

    for face in project.material_regions:
        rings = []
        for position, loop in enumerate(face.loops):
            ring = []
            for token in loop:
                chain = measure_edge(token.lstrip("-"), "outerWs" if position == 0 else "cavity")
                oriented = chain[::-1] if token.startswith("-") else chain
                ring.extend(point[:2] for point in oriented[:-1])
            rings.append(ring)
        polygon = Polygon(rings[0], rings[1:])
        # A point contact between two different rings can be a valid GEOS
        # polygon but pinches the material thickness to zero.
        if polygon.is_empty or not polygon.is_valid or not polygon.boundary.is_simple:
            raise InvalidMeshContour(
                f"{face.name}: FE contours cross, collapse or close a wall or cavity."
            )

    for edge in project.edges:
        role = roles[edge.component]
        if role == "moving_panel":
            measure_edge(edge.id, "door")
        elif role == "vehicle_body" and "body" in forward:
            measure_edge(edge.id, "body")

    forward_max = {k: max(v.values(), default=0.0) for k, v in forward.items()}
    reverse_max = {k: max(v.values(), default=0.0) for k, v in reverse.items()}
    meshing = mesh.get("meshing") or {}
    return {
        "groups": forward_max,
        "reverse": reverse_max,
        "worst": max(*forward_max.values(), *reverse_max.values()),
        "edges": forward,
        "reverse_edges": reverse,
        "faces": len(project.faces),
        "simplification": {
            "algorithm": meshing.get("algorithm"),
            "tolerance_mm": meshing.get("tolerance_mm"),
            "measured_mm": meshing.get("max_deviation_mm"),
            "spans": meshing.get("span_count"),
            "source_edges": meshing.get("source_edges"),
            "simplified_edges": meshing.get("simplified_edges"),
        },
    }


def fit_point_errors(project, mesh, samples=DEFAULT_SAMPLES):
    """Distance from every stored fit point to the FE boundary of its own edge."""
    result = {}
    for edge in project.edges:
        if edge.kind != "spline" or not edge.spline.fit_points:
            continue
        polyline = edge_polyline(mesh, edge.id, closed=edge.start == edge.end)
        if len(polyline) < 2:
            continue
        result[edge.id] = [
            min(_segment_distance(point, polyline[i], polyline[i + 1]) for i in range(len(polyline) - 1))
            for point in edge.spline.fit_points
        ]
    return result
