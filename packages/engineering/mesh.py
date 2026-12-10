"""Conforming first-order planar mesh using a shared OCC wire model.

Dense runs of short straight CAD chords are meshed through a *temporary*
simplified boundary (see :mod:`packages.engineering.simplify`). The canonical
model, its edge identities and every selection keep their original CAD
entities; only the OCC wire the mesher builds uses a span for an eligible run.
Each span maps back to its ordered source edges and projection intervals, so the
boundary node ownership of a fixture or a fidelity measurement is never invented.
"""

from collections import Counter, defaultdict
import math
from threading import Lock

import gmsh

from .roles import multi_instances
from . import fidelity
from . import simplify
from .geometry import face_polygon, sample_edges
from .spline import occ_descriptor, tessellate

_GMSH = Lock()  # Gmsh holds a process-global kernel and options.

BOUNDARY_TOLERANCE = 0.02  # mm, FE boundary versus the analytic drawing curve
SIMPLIFY_TOLERANCE = simplify.TOLERANCE_MM  # mm, mesh-only span deviation budget
SIMPLIFY_GUARD = BOUNDARY_TOLERANCE  # mm, near-opposing-wall protection
CURVATURE_ELEMENTS = 24  # elements per full turn of curvature, first attempt
RESAMPLE_BUDGET = 0.8 * BOUNDARY_TOLERANCE  # leave room for the independent FE contour check
MAX_RECOVERY_ATTEMPTS = 6
MAX_LOCAL_REFINEMENTS = 3


class InvalidElementShape(ValueError):
    code = "mesh.invalid_element_shape"


class MeshStrategyError(ValueError):
    """A validated mesh could not be produced within the bounded strategy."""

    code = "mesh.recovery_exhausted"

    def __init__(self, message, attempts, code=None):
        detail = "; ".join(
            f"#{item['attempt']} {item['outcome']}"
            + (f" alg={item['algorithm']}" if item.get("algorithm") else "")
            + (f" curv={item['curvature_elements']}" if item.get("curvature_elements") else "")
            + f" size={item['size_mm']:g} mm recombine={item['recombine']}"
            + (f" {item['worst']:.5f} mm" if item.get("worst") is not None else "")
            + (f" edge={item['edge']}" if item.get("edge") else "")
            + (f" counts={item['counts']}" if item.get("counts") else "")
            + (f" {item.get('message', '')}" if item.get("message") else "")
            for item in attempts
        )
        super().__init__(message + (" Attempts: " + detail if detail else ""))
        self.attempts = list(attempts)
        if code:
            self.code = code


def generate_mesh(project):
    from . import welt
    if project.is_followability:
        if len(project.components) != 1 or project.components[0].role != "seal":
            raise ValueError("Welt followability requires one connected weatherstrip section.")
        if project.is_otr:
            from . import otr
            otr.stations(project.extrusion)
            otr.bond_edges(project)
        else:
            welt.stations(project.extrusion)
            welt.base_edges(project)
    elif project.dimension != "2D" or project.formulation != "plane_stress":
        raise ValueError(
            "3D extrusion supports inspection only. Return to the 2D section to mesh and solve."
        )
    if project.is_holding:
        from .holding import validate_setup
        validate_setup(project)
    roles = {c.id: c.role for c in project.components}
    if not project.material_regions or any(
        roles[f.component] != "seal" or not f.material for f in project.material_regions
    ):
        raise ValueError(
            "Assign the seal role and a material to every section region before meshing."
        )
    if any(c.role not in ("seal", "moving_panel", "vehicle_body") for c in project.components):
        raise ValueError(
            "Assign every component a seal, door panel or body panel role. "
            "Assign a supported component role."
        )
    panels = [c for c in project.components if c.role == "moving_panel"]
    if not project.is_followability and (not panels or (project.schema_version < 4 and len(panels) != 1)):
        raise ValueError("Assign an open rigid profile to each participating door panel.")
    mode = project.analysis.mode
    body = [c.id for c in project.components if c.role == "vehicle_body"]
    if mode in ("body_then_door", "holding_force"):
        if not body or (project.schema_version < 4 and len(body) != 1):
            raise ValueError("Body seating requires a participating body panel profile.")
        if not any(edge.component in body for edge in project.edges):
            raise ValueError("The body panel needs an open rigid profile before meshing.")
        excluded = []
    else:
        excluded = [
            {
                "component": c.id,
                "name": c.name,
                "reason": "rigid body profile reviewed but not analysed in this revision",
            }
            for c in project.components
            if c.role == "vehicle_body"
        ]
    faces_at_edge = defaultdict(list)
    for face in project.material_regions:
        for loop in face.loops:
            for token in loop:
                faces_at_edge[token.lstrip("-")].append(face.id)
    if body and any(e.component in body and e.id in faces_at_edge for e in project.edges):
        raise ValueError(
            "A body profile cannot be part of a material region. Assign it to a separate component."
        )
    if any(len(ids) > 2 for ids in faces_at_edge.values()):
        raise ValueError("Non-manifold interface. At most two regions may use a section edge.")
    if any(e.id not in faces_at_edge for e in project.edges if roles[e.component] == "seal"):
        raise ValueError("Every seal edge must belong to a material region.")
    # Each physical seal has its own bonded network. Point contact does not bond regions together.
    adjacency = defaultdict(set)
    for uses in faces_at_edge.values():
        if len(uses) == 2:
            a, b = uses
            adjacency[a].add(b)
            adjacency[b].add(a)
    regions = defaultdict(set)
    for face in project.material_regions:
        regions[face.component].add(face.id)
    for component, region_ids in regions.items():
        pending, visited = [min(region_ids)], set()
        while pending:
            face_id = pending.pop()
            if face_id not in visited:
                visited.add(face_id)
                pending.extend((adjacency[face_id] & region_ids) - visited)
        if visited != region_ids:
            raise ValueError(f"Disconnected seal regions in {component}. Bonded material regions must share a complete CAD edge.")
    curves = sample_edges(project)
    polygons = [face_polygon(face, curves) for face in project.material_regions]
    smallest = min([project.mesh.size, *project.mesh.local.values()])
    perimeter = sum(sum(math.dist(a, b) for a, b in zip(pts, pts[1:])) for pts in curves.values())
    cost = sum(p.area for p in polygons) / smallest**2 + perimeter / smallest
    if cost > 80000:
        raise ValueError(
            "Requested mesh exceeds the pilot mesh budget. Increase the minimum element size."
        )
    with _GMSH:
        gmsh.initialize([], readConfigFiles=False, interruptible=False)
        try:
            gmsh.option.setNumber("General.Terminal", 0)
            gmsh.option.setNumber("General.NumThreads", 1)
            mesh = _build(project, faces_at_edge, excluded)
            if project.is_otr:
                return otr.extrude(project, mesh)
            if project.is_welt:
                return welt.extrude(project, mesh)
            instances = multi_instances(project)
            if instances:
                mesh["component_instances"] = instances
                mesh["edge_instances"] = {e.id: instances[e.component] for e in project.edges if e.component in instances}
            return mesh
        except ValueError:
            raise
        except Exception as exc:
            raise ValueError(f"Gmsh could not mesh this section: {exc}") from exc
        finally:
            gmsh.finalize()


def _loop_items(loop, plan):
    """Merge the loop's edge tokens into span/edge items in traversal order."""
    items = []
    for token in loop:
        edge_id = token.lstrip("-")
        span = plan.edge_span.get(edge_id)
        if span is not None:
            items.append(("span", span, False))
        else:
            items.append(("edge", edge_id, token.startswith("-")))
    if len(items) > 1:
        # Rotate so a span is not split across the array start.
        for index in range(len(items)):
            previous = items[index - 1]
            current = items[index]
            if not (
                previous[0] == "span"
                and current[0] == "span"
                and previous[1] == current[1]
            ):
                items = items[index:] + items[:index]
                break
    merged = []
    for item in items:
        if merged and item[0] == "span" and merged[-1][0] == "span" and item[1] == merged[-1][1]:
            continue
        merged.append(item)
    return merged


def _build(p, faces_at_edge, excluded=()):
    plan = simplify.plan(p, SIMPLIFY_TOLERANCE, SIMPLIFY_GUARD)
    gmsh.model.add("section")
    occ = gmsh.model.occ
    xyz = {v.id: v.xyz for v in p.vertices}
    samples = sample_edges(p)
    points = {}
    # Bounded local grading beside short retained chords on a simplified
    # boundary. Empty for an unsimplified model, so its historical mesh and
    # digest are untouched.
    point_sizes = simplify.grading_sizes(p, plan)

    def point(vertex_id):
        if vertex_id not in points:
            points[vertex_id] = occ.addPoint(
                *xyz[vertex_id], meshSize=point_sizes.get(vertex_id, p.mesh.size)
            )
        return points[vertex_id]

    curves = {}  # edge id -> OCC curve tags in start -> end order
    lengths = {}  # edge id -> per-tag lengths
    spans = {}  # span id -> OCC line tags
    for edge in p.edges:
        if edge.id in plan.edge_span:
            continue
        a, b = xyz[edge.start], xyz[edge.end]
        if edge.kind == "line":
            if p.is_welt and max(abs(a[1]), abs(b[1])) < 1e-7 and min(a[0], b[0]) < -1e-7 and max(a[0], b[0]) > 1e-7:
                guide = occ.addPoint(0., 0., 0., meshSize=p.mesh.size)
                tags = [occ.addLine(point(edge.start), guide), occ.addLine(guide, point(edge.end))]
                sizes = [math.hypot(*a[:2]), math.hypot(*b[:2])]
            else:
                tags = [occ.addLine(point(edge.start), point(edge.end))]
                sizes = [math.dist(a, b)]
        elif edge.kind == "arc":
            radius = math.dist(a, edge.center)
            angle = math.atan2(a[1] - edge.center[1], a[0] - edge.center[0]) + edge.sweep / 2
            mid = occ.addPoint(
                edge.center[0] + radius * math.cos(angle),
                edge.center[1] + radius * math.sin(angle),
                0,
            )
            tags = [occ.addCircleArc(point(edge.start), mid, point(edge.end), center=False)]
            sizes = [radius * edge.sweep]
        elif occ_descriptor(edge.spline):
            spec = occ_descriptor(edge.spline)
            # The end control points must be the shared CAD vertices, otherwise
            # OCC silently stitches the wire with duplicate points and the
            # surface no longer shares nodes with the boundary curve.
            poles = [point(edge.start)]
            poles.extend(occ.addPoint(*pt) for pt in spec["poles"][1:-1])
            poles.append(point(edge.end))
            tags = [
                occ.addBSpline(
                    poles,
                    degree=spec["degree"],
                    weights=spec["weights"],
                    knots=spec["knots"],
                    multiplicities=spec["multiplicities"],
                )
            ]
            sizes = [sum(math.dist(u, v) for u, v in zip(samples[edge.id], samples[edge.id][1:]))]
        else:
            # Approximation keeps the analytic spline canonical and the chord
            # within its declared deviation; the tag chain is meshed as one edge.
            if p.mesh.resample:
                samples[edge.id] = tessellate(edge.spline, min(edge.spline.tolerance, RESAMPLE_BUDGET))
            tags = [point(edge.start)]
            for sample in samples[edge.id][1:-1]:
                tags.append(occ.addPoint(*sample, meshSize=p.mesh.size))
            tags.append(point(edge.end))
            tags = [occ.addLine(u, v) for u, v in zip(tags, tags[1:])]
            sizes = [math.dist(u, v) for u, v in zip(samples[edge.id], samples[edge.id][1:])]
        curves[edge.id] = tags
        lengths[edge.id] = sizes
    for span in plan.spans:
        spans[span.id] = [
            occ.addLine(point(span.a_id), point(span.b_id))
        ]
    surfaces = {}
    for face in p.material_regions:
        loops = []
        for loop in face.loops:
            tags = []
            for kind, key, reverse in _loop_items(loop, plan):
                chain = spans[key] if kind == "span" else curves[key]
                tags.extend([-tag for tag in reversed(chain)] if reverse else chain)
            loops.append(occ.addCurveLoop(tags))
        surfaces[face.id] = occ.addPlaneSurface(loops)
    occ.synchronize()
    gmsh.option.setNumber("Mesh.MeshSizeMax", p.mesh.size)
    # The floor must not clamp curvature refinement, or a tight boundary radius
    # plateaus above the boundary tolerance.
    gmsh.option.setNumber("Mesh.MeshSizeMin", min([p.mesh.size, *p.mesh.local.values()]) / 100)
    resampled_segments = {}
    if p.mesh.resample:
        # A small boundary segment must terminate locally in the triangulation.
        # Interpolating its size across the face creates a dense patch at every
        # longitudinal station of a sweep.
        gmsh.option.setNumber("Mesh.MeshSizeExtendFromBoundary", 0)
    for edge in p.edges:
        resample_curve = p.mesh.resample and edge.kind != "line"
        if not resample_curve and edge.id not in p.mesh.local:
            continue
        target = min(p.mesh.size, p.mesh.local.get(edge.id, p.mesh.size))
        for tag, length in zip(curves[edge.id], lengths[edge.id]):
            segments = max(1, math.ceil(length / target))
            if resample_curve and edge.kind == "arc":
                radius = math.dist(xyz[edge.start], edge.center)
                # Angular spacing for the allowed sagitta of a circular chord.
                half_chord_ratio = math.sqrt(min(1.0, RESAMPLE_BUDGET / (2 * radius)))
                angle = min(math.pi / 2, 4 * math.asin(half_chord_ratio))
                segments = max(segments, math.ceil(edge.sweep / angle))
            gmsh.model.mesh.setTransfiniteCurve(tag, segments + 1)
            if resample_curve:
                resampled_segments[tag] = segments
    # A simplified boundary carries long spans beside short retained chords, so
    # the triangulation matters. The setting is a simplify policy input (it is
    # part of the mesh digest), and the alternative is benchmarked on the edited
    # fixture; unsimplified models keep the historical settings byte-for-byte.
    initial_algorithm = simplify.GMSH_ALGORITHM if plan.spans else 6
    gmsh.option.setNumber(
        "Mesh.RecombinationAlgorithm",
        simplify.GMSH_RECOMBINATION if plan.spans else 1,
    )
    for face in p.material_regions:
        surface = surfaces[face.id]
        if p.mesh.recombine:
            gmsh.model.mesh.setRecombine(2, surface)
        if gmsh.model.getNormal(surface, [0, 0])[2] < 0:
            gmsh.model.mesh.setReverse(2, surface)

    def produce():
        node_ids, coords, _ = gmsh.model.mesh.getNodes()
        coords = {int(n): [float(x) for x in pt] for n, pt in zip(node_ids, coords.reshape(-1, 3))}
        elements, face_elements, edge_nodes = [], {}, {}
        face_nodes = defaultdict(set)
        for face in p.material_regions:
            face_elements[face.id] = []
            # Reduced integration belongs to the element formulation: a polymer
            # weatherstrip quad is CPS4R, a deformable metal quad is CPS4.
            material = next((m for m in p.materials if m.id == face.material), None)
            quad = "CPS4" if material is not None and material.family == "metal" else "CPS4R"
            types, groups, connectivities = gmsh.model.mesh.getElements(2, surfaces[face.id])
            for kind, ids, connectivity in zip(types, groups, connectivities):
                if kind not in (2, 3):
                    raise ValueError(f"Unsupported Gmsh surface element type {kind}.")
                width, label = (3, "CPS3") if kind == 2 else (4, quad)
                for element_id, row in zip(ids, connectivity.reshape(-1, width)):
                    conn = [int(n) for n in row]
                    _check_element(int(element_id), conn, coords)
                    elements.append(
                        dict(
                            id=int(element_id),
                            type=label,
                            nodes=conn,
                            entity=face.id,
                            component=face.component,
                        )
                    )
                    face_nodes[face.id].update(conn)
                    face_elements[face.id].append(int(element_id))
            if not face_elements[face.id]:
                raise ValueError(f"No mesh generated for {face.name}.")
        roles = {c.id: c.role for c in p.components}
        mode = p.analysis.mode
        for span in plan.spans:
            collected = set()
            for tag in spans[span.id]:
                node_ids, _, _ = gmsh.model.mesh.getNodes(1, tag, includeBoundary=True)
                collected.update(int(n) for n in node_ids)
            ordered = _along(sorted(collected), coords, [span.a, span.b])
            if len(ordered) < 2:
                raise ValueError(f"No boundary discretization for the span over {span.edges[0][0]}.")
            _assign_span_nodes(p, span, ordered, coords, edge_nodes)
            owners = {
                owner
                for edge_id, _t0, _t1 in span.edges
                for owner in faces_at_edge.get(edge_id, ())
            }
            for owner in owners:
                missing = set(ordered) - face_nodes[owner]
                if missing:
                    raise ValueError(
                        f"Disconnected mesh interface on span {span.id}: "
                        f"{len(missing)} of {len(ordered)} boundary nodes are absent "
                        f"from {owner}."
                    )
        for edge in p.edges:
            if edge.id in plan.edge_span:
                continue
            if roles[edge.component] == "vehicle_body" and mode not in ("body_then_door", "holding_force"):
                continue  # reviewed but not part of the analysed door-only model
            tags = curves[edge.id]
            collected = set()
            for tag in tags:
                node_ids, _, _ = gmsh.model.mesh.getNodes(1, tag, includeBoundary=True)
                collected.update(int(n) for n in node_ids)
            # Order against the stored analytic definition, independent of OCC wire orientation.
            ordered = _along(sorted(collected), coords, samples[edge.id])
            if len(ordered) < 2:
                raise ValueError(f"No boundary discretization for {edge.name}.")
            edge_nodes[edge.id] = ordered
            for face_id in faces_at_edge[edge.id]:
                missing = set(ordered) - face_nodes[face_id]
                if missing:
                    raise ValueError(
                        f"Disconnected mesh interface at {edge.name}: {len(missing)} of "
                        f"{len(ordered)} boundary nodes are absent from {face_id}."
                    )
            if roles[edge.component] in ("moving_panel", "vehicle_body"):
                line_ids, conns = [], []
                for tag in tags:
                    types, groups, connectivity = gmsh.model.mesh.getElements(1, tag)
                    if list(types) != [1]:
                        raise ValueError(f"Expected linear rigid segments on {edge.name}.")
                    line_ids.extend(int(eid) for eid in groups[0])
                    conns.extend(connectivity[0].reshape(-1, 2))
                for eid, row in zip(line_ids, conns):
                    pair = _along(sorted(map(int, row)), coords, samples[edge.id])
                    elements.append(
                        dict(
                            id=eid,
                            type="R2D2",
                            nodes=pair,
                            entity=edge.id,
                            component=edge.component,
                        )
                    )
        used = {n for elem in elements for n in elem["nodes"]}
        meshing = simplify.as_dict(plan)
        if p.mesh.resample:
            meshing["resample"] = True
        if plan.spans:
            # Recorded only for a simplified boundary so an unsimplified model's
            # historical mesh.json digest is unchanged.
            band_top, band_size, band_median = simplify.fixture_band(p)
            meshing["grading"] = {
                "short_mm": simplify.GRADE_SHORT_MM,
                "growth": simplify.GRADE_GROWTH,
                "min_mm": simplify.GRADE_MIN_MM,
                "extent_mm": simplify.GRADE_EXTENT_MM,
                "graded_vertices": len(point_sizes),
                "fixture_band_mm": simplify.FIXTURE_BAND_MM,
                "fixture_dense_mm": simplify.FIXTURE_DENSE_MM,
                "fixture_size_mm": simplify.FIXTURE_SIZE_MM,
                "fixture_growth": simplify.FIXTURE_GROWTH,
                "fixture_band_top_y": band_top,
                "fixture_band_size_mm": band_size,
                "fixture_band_median_chord_mm": band_median,
            }
        return dict(
            nodes=[dict(id=n, xyz=coords[n]) for n in sorted(used)],
            elements=elements,
            edge_nodes=edge_nodes,
            face_elements=face_elements,
            excluded=excluded,
            counts=dict(Counter(e["type"] for e in elements)),
            meshing=meshing,
        )

    # Bounded recovery. The first attempt is unchanged. A measured boundary
    # excess refines the offending CAD edge locally (shared OCC curves keep
    # interfaces conforming and a stricter user size is never coarsened). A
    # genuine shape failure with algorithm 6 gets one algorithm-5 retry at the
    # same size/curvature/recombination. A quad-preferred job is never switched
    # to all triangles silently: that candidate is offered only for review.
    edge_by_id = {edge.id: edge for edge in p.edges}

    def refine_curve(edge_id, value, produced):
        edge = edge_by_id[edge_id]
        native_spline = p.mesh.resample and edge.kind == "spline" and len(curves[edge_id]) == 1
        if edge.kind != "arc" and not native_spline:
            return None
        # setTransfiniteCurve takes a node count, including both endpoints.
        # Keep both user limits and refine relative to the actual previous mesh.
        length = sum(lengths[edge_id])
        budget = 0.8 * BOUNDARY_TOLERANCE
        target = min(p.mesh.size, p.mesh.local.get(edge_id, p.mesh.size))
        if edge.kind == "arc":
            radius = math.dist(xyz[edge.start], edge.center)
            if budget < radius:
                target = min(target, 2 * math.sqrt(budget * (2 * radius - budget)))
        previous = len(produced["edge_nodes"][edge_id]) - 1
        segments = max(math.ceil(length / target), math.ceil(previous * math.sqrt(value / budget)))
        count = segments + 1
        if count > 4000:
            return None
        gmsh.model.mesh.setTransfiniteCurve(curves[edge_id][0], count)
        if p.mesh.resample:
            resampled_segments[curves[edge_id][0]] = segments
        return {"edge": edge_id, "count": count, "target_mm": length / segments}

    attempts = []
    algorithm = initial_algorithm
    per_turn = CURVATURE_ELEMENTS
    local_refinements = 0
    while len(attempts) < MAX_RECOVERY_ATTEMPTS:
        attempt_number = len(attempts) + 1
        gmsh.option.setNumber("Mesh.Algorithm", algorithm)
        gmsh.option.setNumber("Mesh.MeshSizeFromCurvature", per_turn)
        if attempt_number > 1:
            gmsh.model.mesh.clear()
        record = {
            "attempt": attempt_number,
            "algorithm": algorithm,
            "curvature_elements": per_turn,
            "size_mm": p.mesh.size,
            "recombine": p.mesh.recombine,
            "local_refinements": local_refinements,
        }
        try:
            gmsh.model.mesh.generate(2)
            produced = produce()
            measured = fidelity.measure(p, produced)
        except fidelity.InvalidMeshContour as exc:
            record.update(outcome="invalid_contour", message=str(exc), counts=produced["counts"])
            attempts.append(record)
            if local_refinements >= MAX_LOCAL_REFINEMENTS or attempt_number == MAX_RECOVERY_ATTEMPTS:
                raise MeshStrategyError("Could not preserve the material contours.", attempts) from exc
            per_turn *= 2
            # A transfinite curve ignores Gmsh's automatic curvature refinement.
            # Retry a pinched contour with finer explicit boundary chords too.
            for tag in resampled_segments:
                resampled_segments[tag] *= 2
                gmsh.model.mesh.setTransfiniteCurve(tag, resampled_segments[tag] + 1)
            local_refinements += 1
            continue
        except InvalidElementShape as exc:
            types, element_ids, _ = gmsh.model.mesh.getElements(2)
            record.update(
                outcome="shape_failure", message=str(exc),
                counts={
                    gmsh.model.mesh.getElementProperties(kind)[0]: len(ids)
                    for kind, ids in zip(types, element_ids)
                },
            )
            attempts.append(record)
            if algorithm == 6:
                algorithm = 5
                continue
            if p.mesh.recombine:
                raise MeshStrategyError(
                    "The quad-preferred mesh still has an inverted element after the "
                    "algorithm-6 and algorithm-5 attempts. Review a triangle-only candidate "
                    "before switching this job to all triangles.",
                    attempts,
                    code="mesh.triangle_review_required",
                ) from exc
            raise MeshStrategyError(
                "The triangle mesh still has an inverted element after the bounded attempts.",
                attempts,
            ) from exc

        record.update(worst=measured["worst"], counts=produced["counts"])
        if measured["worst"] <= BOUNDARY_TOLERANCE:
            record["outcome"] = "accepted"
            produced["boundary"] = measured
            from .mesh_quality import audit
            produced["meshing"]["quality"] = audit(produced)
            if attempt_number > 1:
                attempts.append(record)
                produced["meshing"]["attempts"] = attempts
                produced["meshing"]["accepted_attempt"] = attempt_number
            return produced

        # Locate every measured edge above tolerance and refine only those
        # curves. Shared OCC curves keep both owning surfaces conforming, and a
        # stricter user size is never coarsened. If no curve can be refined,
        # fall back to a bounded global curvature refinement.
        offenders = {}
        for direction in ("edges", "reverse_edges"):
            for values in measured.get(direction, {}).values():
                for edge_id, value in values.items():
                    if value > BOUNDARY_TOLERANCE:
                        offenders[edge_id] = max(value, offenders.get(edge_id, 0.0))
        ranked_edges = sorted(offenders, key=lambda edge_id: (-offenders[edge_id], edge_id))
        record.update(
            outcome="boundary_tolerance",
            edge=ranked_edges[0] if ranked_edges else None,
            groups=measured.get("groups"),
            reverse=measured.get("reverse"),
        )
        attempts.append(record)
        if local_refinements >= MAX_LOCAL_REFINEMENTS:
            break
        refined = []
        for edge_id in ranked_edges:
            result = refine_curve(edge_id, offenders[edge_id], produced)
            if result:
                refined.append(result)
        if refined:
            record["refined"] = refined
            local_refinements += 1
            continue
        per_turn = per_turn * 2
        local_refinements += 1

    worst = attempts[-1].get("worst") if attempts else None
    raise MeshStrategyError(
        "The mesh could not satisfy the "
        + str(BOUNDARY_TOLERANCE)
        + " mm boundary tolerance within "
        + str(len(attempts))
        + " attempts"
        + (" (last measured " + format(worst, ".5f") + " mm)." if worst is not None else "."),
        attempts,
    )


def _assign_span_nodes(project, span, ordered, coords, edge_nodes):
    """Distribute span nodes to their ordered source edges without inventing nodes.

    ``edge_nodes`` keeps the FE nodes whose projection falls inside each source
    edge's interval. A source edge shorter than the local mesh receives the
    nearest real span node, because the span is the FE representation of that
    part of the curve; no node is claimed at the removed source vertex itself.
    """
    dx = span.b[0] - span.a[0]
    dy = span.b[1] - span.a[1]
    length2 = dx * dx + dy * dy
    positions = {}
    for node in ordered:
        x, y = coords[node][0], coords[node][1]
        value = 0.0 if length2 <= 1e-18 else ((x - span.a[0]) * dx + (y - span.a[1]) * dy) / length2
        positions[node] = max(0.0, min(1.0, value))
    edges = {edge.id: edge for edge in project.edges}
    vertices = {vertex.id: vertex.xyz for vertex in project.vertices}
    for edge_id, t0, t1 in span.edges:
        inside = [node for node in ordered if t0 - 1e-9 <= positions[node] <= t1 + 1e-9]
        if not inside:
            middle = (t0 + t1) / 2.0
            inside = [min(ordered, key=lambda node: abs(positions[node] - middle))]
        edge = edges[edge_id]
        direction = [
            vertices[edge.end][0] - vertices[edge.start][0],
            vertices[edge.end][1] - vertices[edge.start][1],
        ]
        if direction[0] * dx + direction[1] * dy < 0:
            inside = list(reversed(inside))
        edge_nodes[edge_id] = inside


def _along(node_ids, coords, polyline):
    """Sort nodes by their arc-length position along the analytic curve.

    Distance from the start point is only monotonic for lines and arcs up to pi,
    so splines and re-entrant curves are ordered by projection on the samples.
    """
    steps = [0.0]
    for a, b in zip(polyline, polyline[1:]):
        steps.append(steps[-1] + math.dist(a, b))

    def position(node):
        px, py = coords[node][0], coords[node][1]
        best_distance, best_length = math.inf, 0.0
        for index, (a, b) in enumerate(zip(polyline, polyline[1:])):
            dx, dy = b[0] - a[0], b[1] - a[1]
            squared = dx * dx + dy * dy
            t = 0.0
            if squared > 1e-18:
                t = max(0.0, min(1.0, ((px - a[0]) * dx + (py - a[1]) * dy) / squared))
            distance = math.hypot(px - (a[0] + t * dx), py - (a[1] + t * dy))
            if distance < best_distance:
                best_distance = distance
                best_length = steps[index] + t * math.sqrt(squared)
        return best_length

    return sorted(node_ids, key=position)


def _check_element(eid, conn, coords):
    if len(set(conn)) != len(conn) or any(n not in coords for n in conn):
        raise ValueError(f"Invalid connectivity in element {eid}.")
    pts = [coords[n] for n in conn]
    for i, p in enumerate(pts):
        a, b = pts[(i + 1) % len(pts)], pts[i - 1]
        jac = (a[0] - p[0]) * (b[1] - p[1]) - (a[1] - p[1]) * (b[0] - p[0])
        if jac <= 1e-12:
            raise InvalidElementShape(
                f"Degenerate or inverted element {eid}. Adjust element size or repair the boundary."
            )
