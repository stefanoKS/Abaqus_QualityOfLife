"""Manufactured solids for the Welt geometry export, in global assembly mm."""
from collections import Counter
import io
import struct

import ezdxf
import numpy as np
import pytest
from shapely.geometry import Polygon

from services.welt_exports import export, otr_mesh_dxf, otr_result_dxf


def hollow_block(bottom=0):
    nodes, elements = {}, []
    for x in range(3):
        for z in range(-3, 0):
            if (x, z) == (1, -2):
                continue
            points = [(a, y, b) for b in [z, z+1]
                      for a, y in [(x,bottom), (x+1,bottom), (x+1,1), (x,1)]]
            conn = [nodes.setdefault(pt, len(nodes)+1) for pt in points]
            elements.append({"type": "C3D8RH", "connectivity": conn})
    instance = {"name": "WS-1", "nodes": [[n,*pt] for pt,n in nodes.items()], "elements": elements}
    index = {"mode": "ABAQUS", "welt": {"length": 3}, "instances": [instance], "sets": {"xy_symmetry":"XY_SYMM"}}
    # Shear in X gives a different outline at every Y; Z=0 stays on the XY plane.
    frame = {"displacements": {"WS-1": [[n, 0.25 + pt[1]/2, 0, 0] for pt,n in nodes.items()]}}
    return index, frame


def facets(raw):
    count, = struct.unpack_from("<I", raw, 80)
    assert len(raw) == 84 + count*50
    return np.array([record[:12] for record in struct.iter_unpack("<12fH",raw[84:])]).reshape(-1,4,3)


def test_otr_surface_and_section_drawings_use_only_the_seal_at_actual_scale():
    idx, frame = hollow_block()
    idx["otr"] = idx.pop("welt")
    inst = idx["instances"][0]
    idx["instances"].insert(0, {"name": "FLOOR-1", "nodes": [[1, 500, 500, 500]], "elements": []})
    mesh = {"otr": idx["otr"], "nodes": [{"id": n, "xyz": xyz} for n, *xyz in inst["nodes"]],
            "elements": [{"type": e["type"], "nodes": e["connectivity"]} for e in inst["elements"]]}
    expected = {tuple(xyz) for _, *xyz in inst["nodes"]}
    shifted = {(x + 0.25 + y/2, y, z) for x, y, z in expected}
    for raw, vertices in [(otr_mesh_dxf(mesh), expected), (otr_result_dxf(idx, frame, "surface.dxf"), shifted)]:
        doc = ezdxf.read(io.StringIO(raw.decode()))
        faces = list(doc.modelspace())
        # Eight bricks in a 3x3 ring have 32 exposed quads including the cavity.
        assert doc.units == ezdxf.units.MM and len(faces) == 64
        assert all(f.dxftype() == "3DFACE" and f.dxf.layer == "OTR_WS_SURFACE" for f in faces)
        assert {tuple(v) for f in faces for v in f.wcs_vertices()} == vertices
    doc = ezdxf.read(io.StringIO(otr_result_dxf(idx, frame, "section-xy.dxf").decode()))
    poly, = doc.modelspace()
    assert poly.closed and poly.dxf.layer == "OTR_XY"
    assert Polygon([(v.x, v.y) for v in poly.vertices_in_wcs()]).area == pytest.approx(3)
    frame["displacements"]["WS-1"].pop()
    with pytest.raises(ValueError, match="missing"):
        otr_result_dxf(idx, frame, "surface.dxf")


@pytest.mark.parametrize("mirror", [False, True])
def test_stl_is_watertight_and_has_the_oriented_material_volume(mirror):
    idx, frame = hollow_block()
    tris = facets(export(idx, frame, "solid.stl", mirror))
    normal, a, b, c = tris.transpose((1,0,2))
    assert np.all(np.sum(normal*np.cross(b-a,c-a),axis=1)>0)
    assert np.sum(a*np.cross(b,c))/6 == pytest.approx(16 if mirror else 8)
    edges=Counter(tuple(sorted((tuple(v),tuple(w)))) for face in tris[:,1:]
                  for v,w in zip(face, np.roll(face,-1,axis=0)))
    assert set(edges.values()) == {2}
    if mirror:
        assert not np.any(np.all(tris[:,1:,2]==0,axis=1))
    assert np.max(tris[:,1:,2]) == (3 if mirror else 0)


@pytest.mark.parametrize("bottom", [0, -1])
@pytest.mark.parametrize("mirror", [False, True])
def test_dxf_true_xz_section_with_a_hole_and_shared_faces(bottom, mirror):
    idx, frame = hollow_block(bottom)
    raw = export(idx, frame, "base-xz.dxf", mirror)
    doc = ezdxf.read(io.StringIO(raw.decode("cp1252")))
    assert doc.units == ezdxf.units.MM
    shapes = []
    for ring in doc.modelspace():
        assert ring.dxftype() == "LWPOLYLINE" and ring.closed
        pts = list(ring.vertices_in_wcs())
        assert all(pt.y == 0 for pt in pts)
        shapes.append(Polygon([(pt.x, pt.z) for pt in pts]))
    assert sorted(s.area for s in shapes) == ([1,1,18] if mirror else [1,9])
    outer = max(shapes, key=lambda s:s.area)
    assert outer.bounds == pytest.approx((0.25,-3,3.25,3 if mirror else 0))


def test_missing_displacement_and_unverified_symmetry_do_not_produce_geometry():
    idx, frame = hollow_block()
    del idx["sets"]["xy_symmetry"]
    assert export(idx, frame, "solid.stl")
    with pytest.raises(ValueError, match="symmetry"):
        export(idx, frame, "solid.stl", mirror=True)
    frame["displacements"]["WS-1"].pop()
    with pytest.raises(ValueError, match="missing"):
        export(idx, frame, "base-xz.dxf")


def test_xz_section_interpolates_a_wedge_crossing_the_plane():
    points = [(0,-1,-2),(2,-1,-2),(0,1,-2),(0,-1,0),(2,-1,0),(0,1,0)]
    idx = {"mode":"ABAQUS", "welt":{"length":2}, "instances":[{"name":"WS-1",
           "nodes":[[i,*pt] for i,pt in enumerate(points,1)],
           "elements":[{"type":"C3D6H","connectivity":list(range(1,7))}]}]}
    frame = {"displacements":{"WS-1":[[i,0,0,0] for i in range(1,7)]}}
    doc = ezdxf.read(io.StringIO(export(idx,frame,"base-xz.dxf").decode("cp1252")))
    ring, = doc.modelspace()
    assert ring.closed and Polygon([(v.x,v.z) for v in ring.vertices_in_wcs()]).area == pytest.approx(2)


@pytest.mark.parametrize(("bottom", "mirror"), [(0, False), (0, True), (-1, False)])
def test_deformed_xy_section_preserves_hole_and_is_identical_on_mirror_plane(bottom, mirror):
    idx, frame = hollow_block(bottom)
    solid = idx["instances"][0]
    # Rotate the hollow grid to the XY plane, then translate it in Y.
    solid["nodes"] = [[label, x, -z, y] for label, x, y, z in solid["nodes"]]
    frame["displacements"]["WS-1"] = [
        [label, ux, 1.5, 0] for label, ux, _, _ in frame["displacements"]["WS-1"]
    ]
    doc = ezdxf.read(io.StringIO(export(idx, frame, "section-xy.dxf", mirror).decode("cp1252")))
    assert doc.units == ezdxf.units.MM
    rings = []
    for poly in doc.modelspace():
        assert poly.closed and poly.dxf.layer == "WELT_XY"
        points = list(poly.vertices_in_wcs())
        assert all(p.z == 0 for p in points)
        rings.append(Polygon([(p.x, p.y) for p in points]))
    assert sorted(p.area for p in rings) == pytest.approx([1, 9])
    assert max(rings, key=lambda p: p.area).bounds == pytest.approx((0.25, 1.5, 3.25, 4.5))


def test_xy_section_cuts_displaced_wedge_in_global_coordinates():
    coords = [[0,0,-1], [2,0,-1], [0,1,-1], [0,0,1], [2,0,1], [0,1,1]]
    idx = {"mode": "ABAQUS", "welt": {"length": 2}, "instances": [{
        "name": "WS-1", "nodes": [[i, *pt] for i, pt in enumerate(coords, 1)],
        "elements": [{"type": "C3D6H", "connectivity": list(range(1, 7))}],
    }]}
    frame = {"displacements": {"WS-1": [[i, 2 if pt[2] == 1 else 0, 0, 0.5]
                                        for i, pt in enumerate(coords, 1)]}}
    doc = ezdxf.read(io.StringIO(export(idx, frame, "section-xy.dxf").decode("cp1252")))
    poly, = doc.modelspace()
    pts = list(poly.vertices_in_wcs())
    assert all(p.z == 0 for p in pts)
    shape = Polygon([(p.x, p.y) for p in pts])
    assert poly.closed and shape.area == pytest.approx(1)
    assert shape.bounds == pytest.approx((0.5, 0, 2.5, 1))
    for row in frame["displacements"]["WS-1"]:
        row[3] = 2
    with pytest.raises(ValueError, match="Z = 0"):
        export(idx, frame, "section-xy.dxf")
