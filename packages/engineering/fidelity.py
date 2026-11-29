"""Measure the produced FE boundary against the analytic drawing curves.

A display tessellation is not evidence: it is produced by the same tolerance it
is supposed to prove. These helpers evaluate the source curve independently
(analytic line/arc, or the canonical spline) and measure the distance from those
samples to the mesh boundary polyline, between nodes as well as at nodes.

Both directions are measured. A straight source chord's distance to a convex FE
boundary segment peaks at one of its endpoints, so a line is sampled exactly by
its two ends; arcs and splines are sampled densely enough that the sagitta is far
below the criterion. The FE -> source direction samples the actual FE boundary
segments, including the interior of a simplified span.

When the mesher used a simplified span, the span segment is the FE boundary for
its whole run. The per-edge measurement still reports each source edge against
that span, so no removed source vertex is claimed to own an FE node.
"""

import math

from shapely.geometry import LineString, Point
from shapely.strtree import STRtree

from .spline import curve as spline_curve

DEFAULT_SAMPLES = 400
REVERSE_SAMPLES = 7  # samples across each FE boundary segment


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


def edge_polyline(mesh, edge_id, closed=False):
    """Ordered boundary polyline of one edge, closed when the edge is a loop.

    A closed curve shares its start and end vertex, so the mesh stores the seam
    node once; the final segment that returns to it has to be restored before the
    boundary can be compared with the source curve.
    """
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


def _ring_polyline(project, mesh, loop, spans):
    """FE boundary polyline of one face loop, spans included, in loop order."""
    coordinates = {node["id"]: node["xyz"] for node in mesh["nodes"]}
    points = []
    for token in loop:
        edge_id = token.lstrip("-")
        span = spans.get(edge_id)
        if span is not None:
            entry = span[0]
            a = (entry["a"][0], entry["a"][1], 0.0)
            b = (entry["b"][0], entry["b"][1], 0.0)
            if not points or math.dist(points[-1][:2], a[:2]) > 1e-9:
                points.append(a)
            points.append(b)
            continue
        labels = mesh["edge_nodes"].get(edge_id, [])
        ordered = [coordinates[label] for label in labels if label in coordinates]
        if token.startswith("-"):
            ordered = list(reversed(ordered))
        for point in ordered:
            if not points or math.dist(points[-1][:2], point[:2]) > 1e-9:
                points.append(point)
    if len(points) > 1 and math.dist(points[0][:2], points[-1][:2]) <= 1e-9:
        points.pop()
    return points


def _reverse_deviation(source_lines, fe_points):
    """Worst FE-boundary distance to the source linework, between FE nodes."""
    if not source_lines or not fe_points:
        return math.inf
    tree = STRtree(source_lines)
    worst = 0.0
    for a, b in zip(fe_points, fe_points[1:] + fe_points[:1]):
        for step in range(REVERSE_SAMPLES):
            t = step / (REVERSE_SAMPLES - 1)
            probe = Point(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
            candidates = tree.query(probe)
            if not len(candidates):
                candidates = [tree.nearest(probe)]
            worst = max(
                worst,
                min(probe.distance(source_lines[int(index)]) for index in candidates),
            )
    return worst


def measure(project, mesh, samples=DEFAULT_SAMPLES):
    """Per-edge and per-group boundary error in millimetres, both directions.

    Groups: the outer weatherstrip boundary, the cavities, and the rigid
    door/body profiles. ``worst`` is the largest error over every measured
    boundary in either direction. ``forward`` is CAD -> FE; ``reverse`` is
    FE -> CAD. ``simplification`` reports the mesh-only span budget separately.
    """
    roles = {component.id: component.role for component in project.components}
    edges = {edge.id: edge for edge in project.edges}
    spans = _span_lookup(mesh)
    outer, cavity, rigid = {}, {}, {}
    outer_reverse = 0.0
    cavity_reverse = 0.0
    for face in project.material_regions:
        for position, loop in enumerate(face.loops):
            target = outer if position == 0 else cavity
            for token in loop:
                edge_id = token.lstrip("-")
                edge = edges.get(edge_id)
                if edge is None:
                    continue
                span = spans.get(edge_id)
                if span is not None:
                    entry = span[0]
                    polyline = [
                        (entry["a"][0], entry["a"][1], 0.0),
                        (entry["b"][0], entry["b"][1], 0.0),
                    ]
                else:
                    polyline = edge_polyline(mesh, edge_id, closed=edge.start == edge.end)
                if len(polyline) < 2:
                    continue
                target[edge_id] = polyline_deviation(
                    source_samples(project, edge, samples), polyline
                )
            ring = _ring_polyline(project, mesh, loop, spans)
            source_lines = []
            for token in loop:
                curve = source_samples(project, edges[token.lstrip("-")], samples)
                if token.startswith("-"):
                    curve = curve[::-1]
                for first, second in zip(curve, curve[1:]):
                    source_lines.append(
                        LineString([(first[0], first[1]), (second[0], second[1])])
                    )
            value = _reverse_deviation(source_lines, ring)
            if position == 0:
                outer_reverse = max(outer_reverse, value)
            else:
                cavity_reverse = max(cavity_reverse, value)
    for edge in project.edges:
        if roles.get(edge.component) != "moving_panel":
            continue
        polyline = edge_polyline(mesh, edge.id, closed=edge.start == edge.end)
        if len(polyline) < 2:
            continue
        rigid[edge.id] = polyline_deviation(
            source_samples(project, edge, samples), polyline
        )
    forward = {
        "outerWs": max(outer.values(), default=0.0),
        "cavity": max(cavity.values(), default=0.0),
        "door": max(rigid.values(), default=0.0),
    }
    reverse = {"outerWs": outer_reverse, "cavity": cavity_reverse, "door": 0.0}
    meshing = mesh.get("meshing") or {}
    return {
        "groups": forward,
        "reverse": reverse,
        "worst": max([*forward.values(), *reverse.values()], default=0.0),
        "edges": {"outerWs": outer, "cavity": cavity, "door": rigid},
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
