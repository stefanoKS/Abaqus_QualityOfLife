"""Holding-force setup and editable rigid retaining walls."""
import math
from .model import Component, Edge, Project, Vertex

WALL_IDS = ("holding-wall-1", "holding-wall-2")


class HoldingSetupError(ValueError):
    def __init__(self, code, message, stage="components"):
        super().__init__(message)
        self.code, self.stage = code, stage


def wall_path_issues(project, curves=None):
    """Continuous rigid sweep, conditional when transverse motion is free."""
    from shapely.geometry import LineString, MultiPoint
    from .geometry import sample_edges
    from .motion import unit_vector
    curves = curves or sample_edges(project)
    roles = {c.id: c.role for c in project.components}
    walls = [LineString([p[:2] for p in curves[e.id]]) for e in project.edges
             if roles[e.component] == "vehicle_body"]
    panel = [e for e in project.edges if roles[e.component] == "moving_panel"]
    direction = unit_vector(project.motion.angle)
    limits = (min(0, project.motion.stroke - project.analysis.holding.withdrawal_stroke),
              project.motion.stroke)
    for edge in panel:
        points = curves[edge.id]
        for a, b in zip(points, points[1:]):
            sweep = MultiPoint([(p[0] + distance * direction[0], p[1] + distance * direction[1])
                                for p in (a, b) for distance in limits]).convex_hull
            if any(sweep.intersects(wall) for wall in walls):
                return [{"code": "holding.wall_path", "stage": "motion",
                         "severity": "blocker" if project.analysis.holding.transverse == "guided" else "warning"}]
    return []


def validate_setup(project):
    if not project.is_holding or project.dimension != "2D" or project.schema_version < 4:
        raise ValueError("Choose the 2D holding-force workflow.")
    roles = [c.role for c in project.components]
    if roles.count("seal") != 1 or roles.count("moving_panel") != 1 or roles.count("vehicle_body") != 2 or len(roles) != 4:
        raise ValueError("Holding force requires one weatherstrip, one moving panel and two retaining walls.")
    for c in project.components:
        if c.role == "vehicle_body":
            edges = [e for e in project.edges if e.component == c.id]
            if len(edges) != 1 or edges[0].kind != "line":
                raise ValueError("Each retaining wall must be one straight segment.")
    from shapely.geometry import LineString
    from .geometry import sample_edges, face_polygon
    curves = sample_edges(project)
    polygons = [face_polygon(face, curves).buffer(-1e-7) for face in project.material_regions]
    rigid = [e for e in project.edges if next(c.role for c in project.components if c.id == e.component) != "seal"]
    for edge in rigid:
        line = LineString([point[:2] for point in curves[edge.id]])
        if any(line.intersection(poly).length > 1e-7 for poly in polygons):
            raise ValueError("A rigid panel or wall initially penetrates the weatherstrip material.")
    walls = [LineString([p[:2] for p in curves[e.id]]) for e in rigid
             if next(c.role for c in project.components if c.id == e.component) == "vehicle_body"]
    panels = [LineString([p[:2] for p in curves[e.id]]) for e in rigid
              if next(c.role for c in project.components if c.id == e.component) == "moving_panel"]
    if any(w.length <= 1e-6 for w in walls) or walls[0].intersects(walls[1]) or any(
        w.intersects(p) for w in walls for p in panels
    ):
        raise HoldingSetupError("holding.wall_collision", "Retaining walls must be distinct, nonzero segments and must not intersect each other or the insertion panel.")
    if project.motion.stroke <= 0 or project.motion.offset != 0 or project.motion.body.offset != 0:
        raise ValueError("Use positive insertion travel and draw the panel and walls in their initial positions.")

    if any(issue["severity"] == "blocker" for issue in wall_path_issues(project, curves)):
        raise HoldingSetupError("holding.wall_path", "The guided insertion or withdrawal path touches or crosses a retaining wall. Move the wall or revise the intended stroke.", "motion")


def with_walls(project, strokes):
    if not project.is_holding or project.is_empty:
        raise ValueError("Import a holding-force drawing before adding walls.")
    if len(strokes) != 2:
        raise ValueError("Draw exactly two retaining walls.")
    data = project.model_dump(mode="json")
    old_edges = {e.id for e in project.edges if e.component in WALL_IDS}
    old_vertices = {v for e in project.edges if e.id in old_edges for v in (e.start, e.end)}
    if any(f.component in WALL_IDS for f in project.faces):
        raise ValueError("A retaining wall cannot contain material regions.")
    # Remove only the two dedicated wall components; source CAD and its IDs stay intact.
    data["components"] = [c for c in data["components"] if c["id"] not in WALL_IDS]
    data["edges"] = [e for e in data["edges"] if e["id"] not in old_edges]
    used_vertices = {v for e in data["edges"] for v in (e["start"], e["end"])}
    data["vertices"] = [v for v in data["vertices"] if v["id"] not in old_vertices or v["id"] in used_vertices]
    for selection in data["selections"]:
        selection["entities"] = [v for v in selection["entities"] if v not in old_edges | old_vertices]
    data["mesh"]["local"] = {k: v for k, v in data["mesh"]["local"].items() if k not in old_edges}
    from shapely.geometry import LineString
    walls = []
    for i, (a, b) in enumerate(strokes):
        if any(not math.isfinite(v) or abs(v) > 1e6 for p in (a, b) for v in p) or math.dist(a, b) <= 1e-6:
            raise ValueError("Wall endpoints must be finite and distinct.")
        walls.append(LineString([a, b]))
        owner = WALL_IDS[i]
        data["components"].append(Component(id=owner, name=f"Retaining wall {i + 1}", role="vehicle_body").model_dump())
        for suffix, point in (("a", a), ("b", b)):
            data["vertices"].append(Vertex(id=f"{owner}-{suffix}", xyz=[*point, 0]).model_dump())
        data["edges"].append(Edge(id=owner + "-edge", name=f"Retaining wall {i + 1}", component=owner,
                                   start=owner + "-a", end=owner + "-b", kind="line").model_dump())
    if walls[0].intersects(walls[1]):
        raise ValueError("The two retaining walls must not intersect.")
    candidate = Project.model_validate(data)
    # Wall penetration is a setup error, not something to repair in the solver.
    from .geometry import sample_edges, face_polygon
    curves = sample_edges(candidate)
    for face in candidate.material_regions:
        polygon = face_polygon(face, curves)
        if any(w.intersection(polygon.buffer(-1e-7)).length > 1e-7 for w in walls):
            raise ValueError("A retaining wall intersects the weatherstrip material.")
    panel_edges = [e for e in candidate.edges if next(c.role for c in candidate.components if c.id == e.component) == "moving_panel"]
    if any(w.intersects(LineString([p[:2] for p in curves[e.id]])) for w in walls for e in panel_edges):
        raise ValueError("A retaining wall intersects the moving panel.")
    return candidate
