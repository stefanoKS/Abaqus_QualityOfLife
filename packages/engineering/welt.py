"""Arc-length parameterized Welt installation in the assembly XZ plane."""

import math
from collections import Counter, defaultdict


def stations(spec):
    turn = math.radians(90 - spec.tangent_angle)
    arc = spec.radius * abs(turn)
    length = spec.length
    if arc > length + 1e-9:
        raise ValueError(
            f"The bend requires {arc:.4f} mm of developed length; extrusion is {length:g} mm."
        )
    arc = min(arc, length)
    # Include the tangency station exactly. Keep arc chords within five degrees.
    angular_minimum = math.ceil(abs(turn) / math.radians(5))
    if spec.axial_size is None:
        divisions = max(angular_minimum, math.ceil(spec.subdivisions * arc / length))
        count = max(1, spec.subdivisions - divisions)
    else:
        # Bound both segments independently so a station lies at tangency and
        # neither the arc nor the straight tail exceeds the requested spacing.
        divisions = max(angular_minimum, math.ceil(arc / spec.axial_size))
        count = math.ceil((length - arc) / spec.axial_size)
        if 3 * (1 + divisions + count) > 250000:
            raise ValueError(
                "The requested lengthwise size exceeds the 250000-node mesh budget."
            )
    points = [0.0] + [arc * i / divisions for i in range(1, divisions + 1)]
    if length > arc + 1e-10:
        points.extend(arc + (length - arc) * i / count for i in range(1, count + 1))
    return points


def position(spec, s, fraction=1.0):
    """Material station s during progressive bending at constant developed length."""
    turn = math.radians(90 - spec.tangent_angle)
    if abs(turn * fraction) < 1e-12:
        return (0.0, 0.0, -s)
    arc = abs(turn) * spec.radius
    k = fraction * turn / arc
    phi = k * min(s, arc)
    tail = max(0.0, s - arc)
    return (
        2 * math.sin(phi / 2) ** 2 / k + tail * math.sin(phi),
        0.0,
        -math.sin(phi) / k - tail * math.cos(phi),
    )


def base_edges(project):
    """The contiguous straight Y=0 boundary containing the section origin."""
    xyz = {v.id: v.xyz for v in project.vertices}
    uses = Counter(
        t.lstrip("-")
        for f in project.material_regions
        for loop in f.loops
        for t in loop
    )
    edges = [
        e
        for e in project.edges
        if e.kind == "line"
        and uses[e.id] == 1
        and max(abs(xyz[e.start][1]), abs(xyz[e.end][1])) < 1e-7
    ]
    seeds = [
        e
        for e in edges
        if min(xyz[e.start][0], xyz[e.end][0]) <= 1e-8
        and max(xyz[e.start][0], xyz[e.end][0]) >= -1e-8
    ]
    if not seeds:
        raise ValueError(
            "Place drawing XY origin (0,0) on the straight, horizontal W/S base edge."
        )
    incident = defaultdict(list)
    for e in edges:
        incident[e.start].append(e)
        incident[e.end].append(e)
    todo = seeds[:]
    included = set()
    while todo:
        e = todo.pop()
        if e.id not in included:
            included.add(e.id)
            todo.extend(incident[e.start] + incident[e.end])
    return included


def extrude(project, section):
    levels = stations(project.extrusion)
    edges = base_edges(project)
    base = sorted({i for e in edges for i in section["edge_nodes"][e]})
    coords = {n["id"]: n["xyz"] for n in section["nodes"]}
    origin = [i for i in base if math.hypot(*coords[i][:2]) < 1e-7]
    if len(origin) != 1:
        raise ValueError(
            "The generated base mesh must contain one node at the drawing origin."
        )
    stride = max(coords)
    if len(levels) * len(coords) > 250000:
        raise ValueError(
            "The swept mesh exceeds 250000 nodes. Reduce longitudinal divisions or increase section mesh size."
        )
    nodes = [
        dict(id=i + layer * stride, xyz=[v[0], v[1], -s])
        for layer, s in enumerate(levels)
        for i, v in coords.items()
    ]
    elements, face_elements = sweep_elements(section, levels, stride, positive_z=False)
    guide = [origin[0] + i * stride for i in range(len(levels))]
    return {
        **section,
        "nodes": nodes,
        "elements": elements,
        "face_elements": face_elements,
        "counts": dict(Counter(e["type"] for e in elements)),
        "welt": {
            "stations": levels,
            "guide": guide,
            "stride": stride,
            "base": [n + layer * stride for layer in range(len(levels)) for n in base],
            "section_nodes": sorted(coords),
            "reference_height": max(v[1] for v in coords.values())
            - min(v[1] for v in coords.values()),
            "target": [position(project.extrusion, s) for s in levels],
        },
    }


def sweep_elements(section, levels, stride, *, positive_z):
    elements, face_elements = [], defaultdict(list)
    kind = {"CPS3": "C3D6H", "CPS4R": "C3D8RH", "CPS4": "C3D8"}
    for layer in range(len(levels) - 1):
        for e in section["elements"]:
            conn = [
                n + level * stride
                for level in ((layer, layer + 1) if positive_z else (layer + 1, layer))
                for n in e["nodes"]
            ]
            label = len(elements) + 1
            elements.append(
                dict(
                    id=label,
                    type=kind[e["type"]],
                    nodes=conn,
                    component=e["component"],
                    entity=e["entity"],
                )
            )
            face_elements[e["entity"]].append(label)
    return elements, dict(face_elements)
