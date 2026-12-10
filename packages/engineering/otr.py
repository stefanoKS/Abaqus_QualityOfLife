"""OTR installation of a rolled XY section on a finite YZ arc and tangent."""

import math
from collections import Counter, defaultdict

from shapely import affinity
from shapely.geometry import MultiPoint
from shapely.ops import unary_union

from . import welt


def review_retraces(inventory):
    """Discard dangling LINE subsets that merely retrace a longer incident line."""
    lines = [e for e in inventory["entities"] if e["type"] == "LINE"]
    incident = defaultdict(list)
    for line in lines:
        for end in ("start", "end"):
            incident[(line.get("layer"), tuple(round(v, 7) for v in line[end]))].append(
                line
            )
    endpoints = Counter()
    for e in inventory["entities"]:
        pts = [
            e[key] for key in ("start", "end") if isinstance(e.get(key), (list, tuple))
        ]
        if e["type"] == "LWPOLYLINE":
            pts.extend(
                (v["x"], v["y"], e.get("elevation", 0)) for v in e.get("vertices", [])
            )
        endpoints.update((e.get("layer"), tuple(round(v, 7) for v in pt)) for pt in pts)
    remove = set()
    for line in lines:
        for common, other in (("start", "end"), ("end", "start")):
            a, b = line[common], line[other]
            if endpoints[(line.get("layer"), tuple(round(v, 7) for v in b))] != 1:
                continue
            peers = incident[(line.get("layer"), tuple(round(v, 7) for v in a))]
            for peer in peers:
                if peer is line:
                    continue
                far = max((peer["start"], peer["end"]), key=lambda p: math.dist(p, a))
                length, short = math.dist(a, far), math.dist(a, b)
                if short + 1e-7 >= length:
                    continue
                projected = [x + (y - x) * short / length for x, y in zip(a, far)]
                if math.dist(projected, b) <= 1e-7:
                    remove.add(line["handle"])
    return {
        **inventory,
        "entities": [e for e in inventory["entities"] if e["handle"] not in remove],
    }, sorted(remove)


def panel_stations(spec):
    panel = spec.otr
    if abs(panel.wall_offset) > panel.floor_width:
        raise ValueError(
            "The wall toe must lie within the specified floor width of the datum."
        )
    return welt.stations(spec.model_copy(update={"length": panel.guide_length}))


def stations(spec):
    guide = panel_stations(spec)
    end = spec.length
    points = [s for s in guide if s < end - 1e-9]
    if guide[-1] < end - 1e-9:
        spacing = spec.axial_size or end / spec.subdivisions
        count = math.ceil((end - guide[-1]) / spacing)
        if count > 80000:
            raise ValueError("The requested overhang exceeds the mesh budget.")
        points.extend(
            guide[-1] + (end - guide[-1]) * i / count for i in range(1, count)
        )
    return [*points, end]


def bond_edges(project, required=True):
    use = Counter(
        e.lstrip("-")
        for f in project.material_regions
        for loop in f.loops
        for e in loop
    )
    exterior = {
        e.lstrip("-")
        for f in project.material_regions
        for e in f.loops[0]
        if use[e.lstrip("-")] == 1
    }
    xy = {v.id: v.xyz for v in project.vertices}
    candidates = [e for e in project.edges if e.id in exterior and e.kind == "line"]
    chosen = set(project.extrusion.otr.bond_edges)
    if chosen:
        if chosen.issubset(e.id for e in candidates):
            return chosen
    else:
        lands = []
        for e in candidates:
            a, b = xy[e.start], xy[e.end]
            if abs(a[1] - b[1]) < 1e-7 and min(a[0], b[0]) <= 0 <= max(a[0], b[0]):
                lands.append((abs(a[1]), e.id))
        if lands:
            return {min(lands)[1]}
    if required:
        raise ValueError(
            "Select a straight exterior CAD edge for the bonded footprint."
        )
    return set()


def rotation(project, edges):
    xy = {v.id: v.xyz for v in project.vertices}
    chosen = [e for e in project.edges if e.id in edges]
    dx, dy, _ = (b - a for a, b in zip(xy[chosen[0].start], xy[chosen[0].end]))
    angle = (math.atan2(dy, dx) + math.pi / 2) % math.pi - math.pi / 2
    return math.radians(project.extrusion.otr.base_tilt) - angle


def rotate(x, y, angle):
    return x * math.cos(angle) - y * math.sin(angle), x * math.sin(
        angle
    ) + y * math.cos(angle)


def frame(spec, s, front):
    turn = math.radians(90 - spec.tangent_angle)
    arc = abs(turn) * spec.radius
    bend = min(s, front, arc)
    sign = 1 if turn >= 0 else -1
    theta = sign * bend / spec.radius
    tail = s - bend
    y = -sign * 2 * spec.radius * math.sin(theta / 2) ** 2 - tail * math.sin(theta)
    z = spec.radius * math.sin(abs(theta)) + tail * math.cos(theta)
    return y, z, theta


def position(spec, s, x=0.0, y=0.0, front=math.inf):
    cy, cz, theta = frame(spec, s, front)
    return [x, cy + y * math.cos(theta), cz + y * math.sin(theta)]


def panel_section(panel):
    side = 1 if panel.wall_offset >= 0 else -1
    beta = math.radians(panel.wall_angle)
    toe = panel.wall_offset
    points = [
        (toe - side * panel.floor_width, 0.0),
        (toe, 0.0),
        (
            toe - side * panel.wall_height * math.cos(beta),
            panel.wall_height * math.sin(beta),
        ),
    ]
    return [rotate(x, y, math.radians(panel.base_tilt)) for x, y in points]


def panel_mesh(spec):
    levels = panel_stations(spec)
    corners = panel_section(spec.otr)
    points = [position(spec, s, x, y) for s in levels for x, y in corners]
    faces = []
    for i in range(len(levels) - 1):
        for j in (0, 1):
            k = 3 * i + j
            face = [k, k + 3, k + 4, k + 1]
            faces.append(face if spec.otr.wall_offset >= 0 else face[::-1])
    return points, faces


def wall_translation(panel, distance):
    theta = math.radians(panel.wall_start_angle)
    return [distance * math.sin(theta), -distance * math.cos(theta)]


def panel_surface(points, faces, offset=(0.0, 0.0)):
    """Independently number one rigid surface, including its own copy of the toe."""
    labels = sorted({node for face in faces for node in face})
    indices = {node: i for i, node in enumerate(labels)}
    dx, dy = offset
    coords = [(points[n][0] + dx, points[n][1] + dy, points[n][2]) for n in labels]
    return coords, [[indices[n] for n in face] for face in faces]


def seating_offset(project, angle, points, faces):
    """Find or check the offset of the wall with the floor fixed in its final pose."""
    from .geometry import face_polygon, sample_edges

    samples = sample_edges(project)
    material = unary_union([face_polygon(f, samples) for f in project.material_regions])
    # The confirmed drawing's rounded foot crosses its datum by 0.000033 mm.
    material = affinity.rotate(material, angle, origin=(0, 0), use_radians=True).buffer(
        -0.0001
    )
    if material.is_empty:
        raise ValueError("The seal is too thin for the OTR placement tolerance.")
    spec = project.extrusion
    wall_facets = []
    for index, face in enumerate(faces):
        vertices = [points[k] for k in face]
        for z, sign in [(0.0, 1), (spec.length, -1)]:
            clipped = []
            for a, b in zip(vertices, vertices[1:] + vertices[:1]):
                da, db = sign * (a[2] - z), sign * (b[2] - z)
                if da >= 0:
                    clipped.append(a)
                if da * db < 0:
                    clipped.append([x + (y - x) * da / (da - db) for x, y in zip(a, b)])
            vertices = clipped
        if vertices:
            polygon = MultiPoint([p[:2] for p in vertices]).convex_hull
            if index % 2:
                wall_facets.append(polygon)
            elif material.intersects(polygon):
                raise ValueError(
                    "The aligned seal penetrates the fixed floor. Check the mounting edge, base tilt and baseline."
                )
    wall = unary_union(wall_facets)
    distance = spec.otr.wall_start_distance
    if distance is not None:
        offset = wall_translation(spec.otr, distance)
        if material.intersects(affinity.translate(wall, *offset)):
            raise ValueError(
                "The specified wall starting position overlaps the seal. Change the starting angle or distance."
            )
        return offset
    if not material.intersects(wall):
        return [0.0, 0.0]
    distance = 0.05
    while distance <= 10000:
        offset = wall_translation(spec.otr, distance)
        if not material.intersects(affinity.translate(wall, *offset)):
            return offset
        distance *= 1.5
    raise ValueError(
        "No clear wall starting position was found along the specified angle."
    )


def extrude(project, section):
    spec = project.extrusion
    levels = stations(spec)
    edges = bond_edges(project)
    angle = rotation(project, edges)
    coords = {n["id"]: rotate(*n["xyz"][:2], angle) for n in section["nodes"]}
    base = sorted({i for e in edges for i in section["edge_nodes"][e]})
    if len(levels) * len(coords) > 250000:
        raise ValueError(
            "The swept mesh exceeds 250000 nodes. Increase the mesh spacing."
        )
    _floor, toe, wall = panel_section(spec.otr)
    side = 1 if spec.otr.wall_offset >= 0 else -1
    for n in base:
        x, y = coords[n]
        u, v = rotate(x, y, -math.radians(spec.otr.base_tilt))
        wall_gap = (
            side
            * ((wall[0] - toe[0]) * (y - toe[1]) - (wall[1] - toe[1]) * (x - toe[0]))
            / spec.otr.wall_height
        )
        if (
            v < -0.0001
            or not -1e-6
            <= side * (spec.otr.wall_offset - u)
            <= spec.otr.floor_width + 1e-6
            or wall_gap < -0.0001
        ):
            raise ValueError(
                "The bonded edge crosses the panel or lies outside its floor."
            )
    stride = max(coords)
    nodes = [
        {"id": i + layer * stride, "xyz": [x, y, s]}
        for layer, s in enumerate(levels)
        for i, (x, y) in coords.items()
    ]
    footprint_sides = defaultdict(list)
    land_sets = [set(section["edge_nodes"][e]) for e in edges]
    for j, end in enumerate(levels[1:]):
        if end > spec.otr.guide_length + 1e-8:
            break
        for k, e in enumerate(section["elements"]):
            conn = e["nodes"]
            for side_index, (a, b) in enumerate(zip(conn, conn[1:] + conn[:1]), 3):
                if any(a in land and b in land for land in land_sets):
                    footprint_sides[side_index].append(
                        j * len(section["elements"]) + k + 1
                    )
    elements, regions = welt.sweep_elements(section, levels, stride, positive_z=True)
    points, faces = panel_mesh(spec)
    return {
        **section,
        "nodes": nodes,
        "elements": elements,
        "face_elements": regions,
        "counts": dict(Counter(e["type"] for e in elements)),
        "otr": {
            "stations": levels,
            "stride": stride,
            "section_nodes": sorted(coords),
            "bond_nodes": base,
            "base": [
                i + j * stride
                for j, s in enumerate(levels)
                if s <= spec.otr.guide_length + 1e-8
                for i in base
            ],
            "target": [
                position(spec, s) for s in levels if s <= spec.otr.guide_length + 1e-8
            ],
            "footprint_sides": dict(footprint_sides),
            "panel_points": points,
            "panel_faces": faces,
            "roll": angle,
            "bond_edges": sorted(edges),
            "wall_start_offset": seating_offset(project, angle, points, faces),
        },
    }
