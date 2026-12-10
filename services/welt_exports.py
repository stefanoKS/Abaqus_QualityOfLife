"""Millimetre CAD exports of swept weatherstrip geometry."""
import io
import json
import re
from collections import defaultdict
import math
import struct

import ezdxf
from ezdxf.math import BoundingBox
from shapely import affinity, union_all
from shapely.geometry import LineString, Polygon
from shapely.ops import polygonize

# Outward windings in Abaqus' local connectivity order.
BRICK = ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))
WEDGE = ((2, 1, 0), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5))
FACES = {"C3D8": BRICK, "C3D8RH": BRICK, "C3D6H": WEDGE}


def legacy_peak_measurements(directory, index):
    """Read one retained frame at a time without altering its published evidence."""
    from integrations.abaqus.extract_odb import section_y_extrema

    solid = next((inst for inst in index["instances"] if inst["name"] == "WS-1"), None)
    if not solid or not solid["nodes"]:
        raise ValueError("The Welt result has no reference section nodes.")
    coords = {label: xyz for label, *xyz in solid["nodes"]}
    layers = defaultdict(list)
    for label, (_, _, z) in coords.items():
        layers[-z].append(label)
    # Original swept layers are XY planes at Z = -station. The ODB can store
    # those coordinates in single precision while the station table uses doubles.
    sections = sorted(layers.items())
    measurements = index["welt"]["measurements"]
    if len(measurements) != len(index["frames"]):
        raise ValueError("Welt station measurements do not match the saved frames.")
    derived = []
    for entry, frame in zip(measurements, index["frames"]):
        if not re.fullmatch(r"frame-[0-9]+[.]json", frame["file"]):
            raise ValueError("Invalid Welt frame filename.")
        with (directory / frame["file"]).open(encoding="utf-8") as stream:
            shifts = {n: u for n, *u in json.load(stream).get("displacements", {}).get("WS-1", [])}
        rows = entry["rows"]
        if len(sections) != len(rows):
            raise ValueError("Welt station measurements do not match the original sections.")
        measured = []
        for row, (station, labels) in zip(rows, sections):
            if not math.isclose(row[0], station, rel_tol=1e-6, abs_tol=1e-8):
                raise ValueError("Welt station position does not match the original XY section.")
            _, peak = section_y_extrema(labels, coords, shifts)
            measured.append([*row[:9], peak])
        derived.append({"time": entry["time"], "rows": measured})
    return {"reference_peak_y": max(xyz[1] for xyz in coords.values()), "measurements": derived}


def _triangles(face):
    if len(face) == 3:
        yield face
        return
    a, b, c, d = face
    # Both cells sharing a warped quad must cut it on the same diagonal.
    if min(face) in (a, c):
        yield a, b, c
        yield a, c, d
    else:
        yield b, c, d
        yield b, d, a


def _cells(elements):
    for element in elements:
        conn = element["connectivity"]
        corners = FACES.get(element["type"])
        if not corners or len(conn) != (6 if corners == WEDGE else 8) or len(set(conn)) != len(conn):
            raise ValueError("Unexpected solid connectivity in the weatherstrip mesh.")
        yield conn, corners


def _geometry(index, frame, mirror, formulation="welt"):
    if not index.get(formulation) or index.get("mode") != "ABAQUS":
        raise ValueError(f"A measured 3D {formulation.upper()} result is required.")
    if mirror and index.get("sets", {}).get("xy_symmetry") != "XY_SYMM":
        raise ValueError("Mirroring requires a run solved with XY-face symmetry.")
    solid = next((s for s in index["instances"] if s["name"] == "WS-1"), None)
    if not solid or not solid["elements"]:
        raise ValueError("The weatherstrip result contains no solid elements.")
    shifts = {n: u for n, *u in frame.get("displacements", {}).get("WS-1", [])}
    coords, seam = {}, set()
    for n, *xyz in solid["nodes"]:
        u = shifts.get(n)
        if len(xyz) != 3 or u is None or len(u) != 3:
            raise ValueError(f"Measured 3D displacement is missing at WS-1 node {n}.")
        point = tuple(a + b for a, b in zip(xyz, u))
        if not all(math.isfinite(v) for v in point):
            raise ValueError(f"Invalid deformed coordinate at WS-1 node {n}.")
        if mirror and xyz[2] == 0:
            if abs(point[2]) > 1e-7:
                raise ValueError("The measured symmetry face is outside the XY plane.")
            seam.add(n)
            point = (point[0], point[1], 0.0)
        coords[n] = point
    if mirror and not seam:
        raise ValueError("The result has no XY symmetry face.")
    return solid["elements"], coords, seam


def _surface_faces(elements):
    skin = {}
    for conn, faces in _cells(elements):
        for corners in faces:
            face = tuple(conn[k] for k in corners)
            key = tuple(sorted(face))
            if key in skin:
                del skin[key]
            else:
                skin[key] = face
    return skin.values()


def _stl(elements, coords, seam):
    facets = bytearray()
    for face in _surface_faces(elements):
        if seam and seam.issuperset(face):
            continue  # Joining plane becomes internal to the mirrored solid.
        for labels in _triangles(face):
            a, b, c = (coords[n] for n in labels)
            ux, uy, uz = (b[i] - a[i] for i in range(3))
            vx, vy, vz = (c[i] - a[i] for i in range(3))
            normal = (uy*vz - uz*vy, uz*vx - ux*vz, ux*vy - uy*vx)
            norm = math.hypot(*normal)
            if not norm:
                raise ValueError("The selected frame contains a collapsed exterior facet.")
            nx, ny, nz = (v / norm for v in normal)
            facets.extend(struct.pack("<12fH", nx, ny, nz, *a, *b, *c, 0))
            if seam:
                facets.extend(struct.pack("<12fH", nx, ny, -nz, a[0], a[1], -a[2],
                                          c[0], c[1], -c[2], b[0], b[1], -b[2], 0))
    header = b"Welt deformed solid | assembly XYZ | mm | displacement scale 1"
    return header.ljust(80, b" ") + struct.pack("<I", len(facets) // 50) + facets


def _section_cell(conn, faces, coords, normal_axis, vertical_axis):
    # Both supported planes share global X as their first drawing coordinate.
    heights = {n: coords[n][normal_axis] for n in conn}
    heights = {n: h if abs(h) > 1e-10 else 0.0 for n, h in heights.items()}
    if min(heights.values()) > 0 or max(heights.values()) < 0:
        return []
    patches, edges = [], set()
    for corners in faces:
        for tri in _triangles(tuple(conn[k] for k in corners)):
            points = {(coords[n][0], coords[n][vertical_axis]) for n in tri if heights[n] == 0}
            if len(points) == 3:
                patches.append(Polygon([(coords[n][0], coords[n][vertical_axis]) for n in tri]))
                continue
            for a, b in zip(tri, (tri[1], tri[2], tri[0])):
                # Consistent interpolation even on shared element edges.
                a, b = sorted((a, b))
                if heights[a] * heights[b] < 0:
                    t = heights[a] / (heights[a] - heights[b])
                    points.add(tuple(coords[a][k] + t*(coords[b][k] - coords[a][k]) for k in (0, vertical_axis)))
            if len(points) == 2:
                edges.add(tuple(sorted(points)))
    # On a coplanar face include its area; on a crossing cell fill the cut loop.
    # Union across cells below removes mesh seams but preserves holes and islands.
    segments = [LineString(edge) for edge in edges]
    return [*patches, *polygonize(segments), *segments]


def _dxf(elements, coords, plane, mirror, prefix="WELT"):
    xy = plane == "XY"
    normal_axis, vertical_axis = (2, 1) if xy else (1, 2)
    normal = (0, 0, 1) if xy else (0, -1, 0)
    parts = []
    for conn, faces in _cells(elements):
        pieces = _section_cell(conn, faces, coords, normal_axis, vertical_axis)
        if pieces:
            parts.append(union_all(pieces))
    shape = union_all(parts)
    if shape.is_empty:
        axis = "Z" if xy else "Y"
        raise ValueError(f"The deformed solid has no section outline on global {axis} = 0.")
    if mirror and not xy:
        shape = shape.union(affinity.scale(shape, xfact=1, yfact=-1, origin=(0, 0)))
    doc = ezdxf.new("R2010", units=ezdxf.units.MM)
    layer = prefix + "_" + plane
    doc.layers.new(layer)
    space = doc.modelspace()
    attrs = {"layer": layer, "extrusion": normal}
    def emit(item):
        if item.geom_type == "Polygon":
            for ring in [item.exterior, *item.interiors]:
                space.add_lwpolyline(list(ring.coords)[:-1], close=True, dxfattribs=attrs)
        elif item.geom_type == "LineString":
            space.add_lwpolyline(item.coords, dxfattribs=attrs)
        elif hasattr(item, "geoms"):
            for child in item.geoms:
                emit(child)
    emit(shape)
    xmin, vmin, xmax, vmax = shape.bounds
    view = doc.set_modelspace_vport(max(vmax-vmin, xmax-xmin, 1)*1.15,
                                    center=((xmin+xmax)/2, (vmin+vmax)/2))
    view.dxf.direction = normal
    return _drawing_bytes(doc)


def _drawing_bytes(doc):
    output = io.StringIO()
    doc.write(output)
    return output.getvalue().encode(doc.output_encoding)


def _otr_surface_dxf(elements, coords):
    doc = ezdxf.new("R2010", units=ezdxf.units.MM)
    layer = "OTR_WS_SURFACE"
    doc.layers.new(layer)
    space = doc.modelspace()
    for face in _surface_faces(elements):
        # Preserve the same diagonal on warped quads as the solid exporter.
        for triangle in _triangles(face):
            space.add_3dface([coords[n] for n in triangle], dxfattribs={"layer": layer})
    bounds = BoundingBox(coords.values())
    view = doc.set_modelspace_vport(height=max(bounds.size.magnitude, 1.0) * 1.1)
    view.dxf.target = bounds.center
    view.dxf.direction = (1, 1, 1)
    return _drawing_bytes(doc)


def otr_mesh_dxf(mesh):
    if not mesh.get("otr") or not mesh.get("elements"):
        raise ValueError("A generated 3D OTR weatherstrip mesh is required.")
    coords = {n["id"]: n["xyz"] for n in mesh["nodes"]}
    elements = ({"type": e["type"], "connectivity": e["nodes"]} for e in mesh["elements"])
    return _otr_surface_dxf(elements, coords)


def otr_result_dxf(index, frame, kind):
    elements, coords, _ = _geometry(index, frame, False, "otr")
    if kind == "surface.dxf":
        return _otr_surface_dxf(elements, coords)
    if kind == "section-xy.dxf":
        return _dxf(elements, coords, "XY", False, "OTR")
    raise ValueError("Unknown OTR drawing format.")


def export(index, frame, kind, mirror=False):
    elements, coords, seam = _geometry(index, frame, mirror)
    if kind == "solid.stl":
        return _stl(elements, coords, seam)
    if kind == "section-xy.dxf":
        return _dxf(elements, coords, "XY", mirror)
    if kind == "base-xz.dxf":
        return _dxf(elements, coords, "XZ", mirror)
    raise ValueError("Unknown Welt export format.")
