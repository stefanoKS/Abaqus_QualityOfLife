"""Native DWG import: the drawing bytes go straight to the canonical model.

The decoding boundary is ``integrations/dwg`` (a small application-owned helper
linked to ACadSharp, MIT). This module only maps the decoded inventory onto the
same ``Builder``/``Project`` types the DXF reader uses, so both readers produce
one geometry model, one spline representation and one import report.
"""

from collections import Counter
from hashlib import sha256
import math
from pathlib import Path

from shapely.geometry import LineString, Point
from shapely.ops import polygonize, unary_union

from .dwg_repair import assemble_with_repairs
from .geometry import Builder, face_polygon, sample_edges
from .model import Source, SplineData
from .section import assemble, chains
from .section_plane import project_point
from . import units as units_policy

SUPPORTED = {"LINE", "LWPOLYLINE", "POLYLINE", "SPLINE", "ARC", "CIRCLE", "POINT", "INSERT"}
MAX_DRAWING = 8 * 1024 * 1024
ARC_SEGMENTS = 4  # 90-degree analytic arcs share endpoints unambiguously in OCC


def _drawing_units(source):
    """Interpret the DWG unit header under the shared project unit policy."""
    declared = source.get("insUnits")
    if declared is None and source.get("insUnitsName"):
        declared = source.get("insUnitsName")
    return units_policy.interpret(declared, "DWG")


def _arc_parts(center, radius, start, sweep):
    """Split an arc into analytic CCW sub-arcs of at most a quarter turn.

    ``sweep`` may be negative (clockwise traversal); the returned points are then
    reversed so every consecutive pair is a counter-clockwise arc, which is what
    the canonical edge definition stores.
    """
    count = max(1, math.ceil(abs(sweep) / (math.pi / 2)))
    step = abs(sweep) / count
    direction = 1.0 if sweep >= 0 else -1.0
    points = [
        (
            center[0] + radius * math.cos(start + direction * step * index),
            center[1] + radius * math.sin(start + direction * step * index),
            0.0,
        )
        for index in range(count + 1)
    ]
    if direction < 0:
        points.reverse()
    return points, step


def _bulge_arc(first, second, bulge):
    """Return ``(centre, radius, start_angle, sweep)`` for a bulged segment, else ``None``."""
    if abs(bulge) < 1e-12:
        return None
    chord = math.dist(first[:2], second[:2])
    if chord < 1e-9:
        return None
    sweep = 4.0 * math.atan(bulge)  # signed included angle, positive is CCW
    radius = (chord / 2) / math.sin(abs(sweep) / 2)
    midpoint = ((first[0] + second[0]) / 2, (first[1] + second[1]) / 2)
    apothem = radius * math.cos(abs(sweep) / 2)
    unit = ((second[0] - first[0]) / chord, (second[1] - first[1]) / chord)
    normal = (-unit[1], unit[0]) if bulge > 0 else (unit[1], -unit[0])
    center = (midpoint[0] + normal[0] * apothem, midpoint[1] + normal[1] * apothem)
    start = math.atan2(first[1] - center[1], first[0] - center[0])
    return center, radius, start, sweep


def _partition_guides(builder):
    """Recognize isolated LINE entities crossing a closed outline in section coordinates."""
    closed, open_groups = chains(builder.edges)
    by_id = {edge.id: edge for edge in builder.edges}
    candidates = [by_id[group[0]] for group in open_groups if len(group) == 1]
    candidates = [e for e in candidates if e.kind == "line" and e.name == f"Line {e.source_handle}"]
    if not closed or not candidates:
        return []
    curves = sample_edges(builder)
    lines = {key: LineString([p[:2] for p in points]) for key, points in curves.items()}
    outlines = unary_union(list(polygonize([lines[key] for key in sorted(closed)])))
    guides = []
    removed = set()
    for edge in candidates:
        line = lines[edge.id]
        start, end = list(line.coords)
        if (line.crosses(outlines) and outlines.distance(Point(start)) > 1e-6
                and outlines.distance(Point(end)) > 1e-6):
            guides.append({"handle": edge.source_handle, "layer": edge.layer, "stroke": [start, end]})
            removed.add(edge.id)
    if removed:
        builder.edges = [e for e in builder.edges if e.id not in removed]
        used = {v for e in builder.edges for v in (e.start, e.end)}
        builder.vertices = [v for v in builder.vertices if v.id in used]
    return guides


def import_inventory(inventory, name, units="N-mm-s-tonne", digest="", *, detect_guides=False):
    """Map a native DWG inventory to a validated project and import report."""
    unit = _drawing_units(inventory.get("source", {}))
    return assemble_with_repairs(
        inventory, unit.factor,
        lambda data: _import_inventory(data, name, units, digest, detect_guides=detect_guides),
    )


def _import_inventory(inventory, name, units, digest, *, detect_guides):
    if units != "N-mm-s-tonne":
        raise ValueError("This application uses N-mm-s-tonne project units.")
    source = inventory.get("source", {})
    unit = _drawing_units(source)
    builder = Builder(prefix=(digest or source.get("sha256") or "")[:10] + "_")
    counts = Counter()
    skipped = []
    warnings = list(inventory.get("warnings", []))
    spline_provenance = Counter()

    def point(value):
        return project_point(value, unit, kind, handle, layer)

    def length(value, label):
        return unit.apply(value, label)

    for entity in inventory.get("entities", []):
        kind = entity.get("type", "")
        handle = entity.get("handle", "")
        layer = entity.get("layer", "") or "0"
        if entity.get("transformError"):
            # The helper reports a typed reason when an entity cannot be placed
            # as planar WCS geometry (for example a tilted extrusion). Never
            # project or silently drop such a curve.
            skipped.append(
                {
                    "handle": handle,
                    "reason": entity["transformError"],
                    "detail": "the source extrusion is not parallel to the world Z axis",
                }
            )
            warnings.append(
                f"{kind} {handle}: {entity['transformError']}; the entity was not imported."
            )
            continue
        if kind == "LINE":
            start = point(entity["start"])
            end = point(entity["end"])
            builder.edge(
                start,
                end,
                "section",
                name=f"Line {handle}",
                handle=handle,
                layer=layer,
            )
        elif kind == "ARC":
            center = point(entity["center"])
            radius = length(entity["radius"], f"Arc {handle} radius")
            # The native helper emits the equivalent planar WCS arc: center and
            # both endpoints already transformed with the arbitrary-axis basis,
            # with a signed sweep that is negative when the extrusion reflects
            # the source plane. Legacy inventories without ``sweep`` keep the
            # OCS angle rule so saved/downloaded reports remain readable.
            sweep = entity.get("sweep")
            if sweep is None:
                sweep = (entity["endAngle"] - entity["startAngle"]) % math.tau
            sweep = float(sweep)
            if abs(sweep) <= 1e-9:
                skipped.append({"handle": handle, "reason": "zero-sweep arc"})
                continue
            if entity.get("start") and entity.get("center"):
                arc_start = point(entity["start"])
                start = math.atan2(
                    arc_start[1] - center[1], arc_start[0] - center[0]
                )
            else:
                start = entity["startAngle"]
            parts, step = _arc_parts(center, radius, start, sweep)
            for a, b in zip(parts, parts[1:]):
                builder.edge(
                    a,
                    b,
                    "section",
                    center=center,
                    sweep=step,
                    name=f"Arc {handle}",
                    handle=handle,
                    layer=layer,
                )
        elif kind == "CIRCLE":
            center = point(entity["center"])
            parts, step = _arc_parts(
                center, length(entity["radius"], f"Circle {handle} radius"), 0.0, math.tau
            )
            for a, b in zip(parts, parts[1:]):
                builder.edge(
                    a,
                    b,
                    "section",
                    center=center,
                    sweep=step,
                    name=f"Circle {handle}",
                    handle=handle,
                    layer=layer,
                )
        elif kind == "LWPOLYLINE":
            vertices = entity.get("vertices", [])
            if not entity.get("closed") and vertices:
                pass  # an open polyline is a legitimate rigid profile candidate
            # Older inventories have only the common object-space elevation.
            elevation = entity.get("elevation", 0.0) * entity.get("normal", [0, 0, 1])[2]
            ordered = [
                point((v["x"], v["y"], v.get("z", elevation)))
                for v in vertices
            ]
            pairs = list(zip(ordered, ordered[1:]))
            if entity.get("closed") and ordered:
                pairs.append((ordered[-1], ordered[0]))
            for index, (first, second) in enumerate(pairs):
                bulge = vertices[index].get("bulge", 0.0)
                arc = _bulge_arc(first, second, bulge)
                if arc is None:
                    builder.edge(
                        first,
                        second,
                        "section",
                        name=f"Polyline {handle} segment {index + 1}",
                        handle=handle,
                        layer=layer,
                    )
                    continue
                center, radius, start, sweep = arc
                parts, step = _arc_parts(center, radius, start, sweep)
                origin = (center[0], center[1], 0.0)
                for a, b in zip(parts, parts[1:]):
                    builder.edge(
                        a,
                        b,
                        "section",
                        center=origin,
                        sweep=step,
                        name=f"Polyline {handle} arc {index + 1}",
                        handle=handle,
                        layer=layer,
                    )
        elif kind == "SPLINE":
            control = [
                point(value)
                for value in entity.get("controlPoints", [])
            ]
            fits = [] if control else [
                point(value)
                for value in entity.get("fitPoints", [])
            ]
            degree = int(entity.get("degree") or 3)
            if control:
                provenance = "control_points"
            elif fits:
                provenance = "fit_points"
            else:
                skipped.append({"handle": handle, "reason": "spline has no points"})
                continue
            if len(set(tuple(round(value, 9) for value in point) for point in (control or fits))) < 2:
                skipped.append({"handle": handle, "reason": "degenerate spline"})
                continue
            closed = bool(entity.get("closed")) or (
                len(fits) > 2 and math.dist(fits[0], fits[-1]) <= 1e-6
            )
            knots = [float(value) for value in entity.get("knots", [])]
            poles = control or fits
            if not knots and provenance == "control_points":
                if len(poles) < degree + 1:
                    degree = max(1, len(poles) - 1)
                counts_needed = len(poles) + degree + 1
                inner = counts_needed - 2 * (degree + 1)
                if inner < 0:
                    skipped.append(
                        {"handle": handle, "reason": "too few control points for its degree"}
                    )
                    continue
                knots = [0.0] * (degree + 1) + [
                    (index + 1) / (inner + 1) for index in range(inner)
                ] + [1.0] * (degree + 1)
            data = SplineData(
                degree=degree,
                control_points=control,
                fit_points=fits,
                knots=knots if provenance == "control_points" else [],
                weights=[float(value) for value in entity.get("weights", [])],
                tangents=[
                    (*unit.point(entity[key], f"Spline {handle} tangent")[:2], 0.0)
                    for key in ("startTangent", "endTangent")
                    if entity.get(key)
                ],
                closed=closed,
                periodic=bool(entity.get("periodic")),
            )
            builder.spline(
                data,
                "section",
                name=f"Spline {handle}",
                handle=handle,
                layer=layer,
            )
            spline_provenance[provenance] += 1
        elif kind == "POINT":
            skipped.append({"handle": handle, "reason": "reference point, not section geometry"})
        elif kind == "INSERT":
            if any(
                other.get("instance", "").startswith(handle + "/")
                for other in inventory.get("entities", [])
            ):
                continue  # block geometry is already expanded by the reader
            skipped.append({"handle": handle, "reason": "block instance with no expanded geometry"})
        else:
            skipped.append({"handle": handle, "reason": f"unsupported entity {kind}"})
        counts[kind] += 1

    if not builder.edges:
        raise ValueError(
            "The drawing contains no supported planar curve. Entity counts: "
            + (", ".join(f"{key} {value}" for key, value in sorted(counts.items())) or "none")
        )
    source_model = units_policy.record(
        unit,
        Source(
            kind="dwg",
            filename=source.get("path") or Path(name).name,
            digest=digest or source.get("sha256", ""),
        ),
    )
    guides = _partition_guides(builder) if detect_guides else []
    project, report = assemble(builder, name, source_model, allow_open_profiles=True)
    if detect_guides:
        curves = sample_edges(project)
        regions = {f.id: face_polygon(f, curves) for f in project.faces if not f.cavity}
        for guide in guides:
            line = LineString(guide["stroke"])
            guide["faces"] = [key for key, poly in regions.items() if line.crosses(poly)]
            if not guide["faces"]:
                raise ValueError(f"Guide {guide['handle']} does not cross a material region.")
        report["partition_guides"] = guides
    report.update(
        {
            "reader": inventory.get("reader", {}),
            "sourceSha256": source.get("sha256", digest),
            "sourceVersion": source.get("version", ""),
            "units": unit.note,
            "unitBasis": unit.basis,
            "unitDeclaration": unit.declaration,
            "unitFactor": unit.factor,
            "unitProvenance": unit.provenance,
            "entityCounts": dict(sorted(counts.items())),
            "skipped": skipped,
            "unknownEntities": inventory.get("unknown", {}),
            "splineProvenance": dict(sorted(spline_provenance.items())),
            "warnings": warnings,
        }
    )
    return project, report
