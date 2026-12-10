"""Two-stage plane-stress insertion and retention test."""
from collections import defaultdict
from packages.engineering import motion
from packages.engineering.roles import component_instances
from . import deck
from .multiple import Part, mounted_nodes


def validate(project):
    from packages.engineering.holding import validate_setup
    validate_setup(project)


def parts_for(project, mesh):
    validate(project)
    owners = component_instances(project)
    if mesh.get("component_instances") != owners:
        raise ValueError("Regenerate the holding-force mesh.")
    nodes, solids, panels, walls = deck._validated_elements(project, mesh)
    grouped = defaultdict(list)
    for element in solids + panels + walls:
        grouped[element["component"]].append(element)
    parts = []
    for c in project.components:
        elements = grouped[c.id]
        if not elements:
            raise ValueError("No mesh elements for " + c.name)
        role = {"seal": "seal", "moving_panel": "door", "vehicle_body": "body"}[c.role]
        if role != "seal":
            elements = deck.panel_order(elements, nodes, role, c.name)
        parts.append(Part(c.id, c.alias or c.name, role, owners[c.id], elements,
                          deck.door_profile_labels(elements)))
    return nodes, parts


def assess(project, mesh):
    try:
        parts_for(project, mesh)
        return {"mode": "holding_force", "issues": [], "panels": [], "door": None, "body": None,
                "basis": "holding_force"}
    except ValueError as exc:
        return {"mode": "holding_force", "issues": [{"code": getattr(exc, "code", "holding.invalid"), "stage": getattr(exc, "stage", "components"),
                "message": str(exc), "details": {"detail": str(exc)}}], "panels": []}


def write_inp(project, mesh, fixture=None):
    nodes, parts = parts_for(project, mesh)
    fixed = mounted_nodes(project, mesh, fixture)
    lines = ["*Heading", "Abaqus QOL holding force: insertion then withdrawal"]
    surfaces = {"seal": [], "door": [], "body": []}
    for part in parts:
        lines += [f"*Part, name={part.name}", "*Node"]
        if part.role == "seal":
            if not fixed[part.instance]:
                raise ValueError("Select the insertion-only weatherstrip fixture.")
            sections, _, _ = deck.solid_sections(project, nodes, part.elements, part.labels)
            lines += sections
            rows = [f"{eid}, S{side}" for eid, side in deck.exterior(part.elements).values()]
        else:
            lines += [f"{n}, {deck.scalar(nodes[n][0])}, {deck.scalar(nodes[n][1])}" for n in part.labels]
            xy = [sum(nodes[n][axis] for n in part.labels) / len(part.labels) for axis in (0, 1)]
            lines += [f"{part.reference}, {deck.scalar(xy[0])}, {deck.scalar(xy[1])}",
                      "*Element, type=R2D2, elset=PROFILE"]
            lines += [", ".join(map(str, [e["id"], *e["nodes"]])) for e in part.elements]
            # Both faces are available: retaining walls and a channel panel can contact
            # either side during insertion/withdrawal; do not infer one compression normal.
            rows = ["PROFILE, SPOS", "PROFILE, SNEG"]
        for idx, edge in enumerate(project.edges, 1):
            if edge.component == part.component and edge.id in mesh["edge_nodes"]:
                lines += deck.set_lines(f"*Nset, nset=EDGE_{idx}", mesh["edge_nodes"][edge.id])
        lines += [f"*Surface, type=ELEMENT, name={part.surface}", *rows, "*End Part"]
        surfaces[part.role].append(f"ASSEMBLY_{part.instance}_{part.surface}")
    lines += ["*Assembly, name=ASSEMBLY"]
    for p in parts:
        lines += [f"*Instance, name={p.instance}, part={p.name}", "*End Instance"]
    rigid = [p for p in parts if p.role != "seal"]
    panel = next(p for p in rigid if p.role == "door")
    for p in parts:
        if p.role == "seal":
            lines += deck.set_lines(f"*Nset, nset=WSFIX, instance={p.instance}", fixed[p.instance])
        else:
            lines += [f"*Nset, nset={p.rp_set}, instance={p.instance}", str(p.reference),
                      f"*Rigid Body, ref node={p.rp_set}, elset={p.instance}.PROFILE"]
            if p.role == "door" and project.analysis.door_pressure:
                lines += deck.set_lines(f"*Nset, nset=DOOR_PROFILE_NODES, instance={p.instance}", p.labels)
    direction = motion.unit_vector(project.motion.angle)
    # Local 1 follows insertion. History output below explicitly requests global
    # components, which the extractor projects onto each step direction.
    x, y = direction
    lines += [f"*Transform, nset={panel.rp_set}, type=R",
              f"{deck.scalar(x)}, {deck.scalar(y)}, 0., {deck.scalar(-y)}, {deck.scalar(x)}, 0.",
              "*End Assembly"]
    used = {f.material for f in project.material_regions}
    for idx, material in enumerate(project.materials, 1):
        if material.id in used:
            lines += deck.material_cards(material, f"MAT_{idx}")
    lines += deck._contact_properties(project, True, surfaces)
    lines += ["*Boundary", "WSFIX, 1, 2"]
    for p in rigid:
        lines += [f"{p.rp_set}, 1, 2", f"{p.rp_set}, 6, 6"]
    # Resolve sharp-corner sliding with at least 1000 increments per step.
    # The former unbounded growth failed the measured holding case; keep
    # automatic cutbacks and the submitted physical durations unchanged.
    holding = project.analysis.holding
    for name, duration, target in (
        ("Insertion", project.motion.duration, project.motion.stroke),
        ("Withdrawal", holding.withdrawal_duration, project.motion.stroke - holding.withdrawal_stroke),
    ):
        lines += [f"*Step, name={name}, nlgeom=YES, amplitude=RAMP, inc=100000, unsymm=YES",
                  "*Dynamic", f"{deck.scalar(min(0.0001, duration / 1000))}, {deck.scalar(duration)}, 1e-13, {deck.scalar(duration / 1000)}",
                  "*Boundary, op=NEW"]
        if name == "Insertion":
            lines += ["WSFIX, 1, 2"]
        for p in rigid:
            if p.role == "body":
                lines += [f"{p.rp_set}, 1, 2", f"{p.rp_set}, 6, 6"]
        lines += [f"{panel.rp_set}, 1, 1, {deck.scalar(target)}", f"{panel.rp_set}, 6, 6"]
        if holding.transverse == "guided":
            lines += [f"{panel.rp_set}, 2, 2"]
        lines += deck.output_cards(project, duration, [panel.rp_set])
        # Request global history components explicitly for transformed reference nodes.
        lines = [line + ", global=YES" if line == f"*Node Output, nset={panel.rp_set}" else line for line in lines]
        lines += ["*Energy Output", "ALLIE, ALLKE, ALLAE, ALLVD, ALLFD, ETOTAL", "*End Step"]
    return "\n".join(lines + [""])


def metadata(project, mesh, fixture=None):
    from .results import _force_basis, _door_pressure_metadata
    _, parts = parts_for(project, mesh)
    panel = next(p for p in parts if p.role == "door")
    direction = motion.unit_vector(project.motion.angle)
    steps = []
    for name, sign, stroke, duration in (
        ("Insertion", 1, project.motion.stroke, project.motion.duration),
        ("Withdrawal", -1, project.analysis.holding.withdrawal_stroke, project.analysis.holding.withdrawal_duration),
    ):
        steps.append(dict(name=name, id=name.lower(), role="door", instance=panel.instance,
                          reference_label=panel.reference, direction=[sign * v for v in direction],
                          delta_mm=[sign * stroke * v for v in direction], distance_mm=stroke,
                          stroke_mm=stroke, duration_s=duration, measure_from_step_start=True,
                          angle_deg=project.motion.angle + (180 if sign < 0 else 0)))
    owners = component_instances(project)
    closing = dict(steps[-1], panel=panel.component, panel_name=panel.alias, steps=steps)
    return dict(version=1, schema_version=project.schema_version, analysis_mode="holding_force",
                units=project.units, dimension="2D", thickness=project.analysis.thickness,
                thickness_mm=project.analysis.thickness, reporting_width_mm=project.analysis.reporting_width,
                reporting_width_basis=project.analysis.reporting_width_basis, force_basis=_force_basis(project),
                force_normalization=project.analysis.force_normalization, requested=project.analysis.outputs,
                contact=project.contact.model_dump(), door_pressure=_door_pressure_metadata(project, panel.elements),
                placement={}, assembly={"basis": "holding_force"},
                fixture={"nodes": fixture, "count": len(fixture) if fixture is not None else None,
                         "source": "mesh-node-selection" if fixture is not None else "cad-edge-selection",
                         "active_steps": ["Insertion"]},
                closing=closing, steps=steps, panel_reference={"instance": panel.instance, "label": panel.reference},
                components=[dict(instance=p.instance, component=p.component, alias=p.alias, role=p.role) for p in parts],
                regions={p.instance: {str(e["id"]): e["entity"] for e in p.elements} for p in parts},
                sets={"edges": {e.id: f"{owners[e.component]}.EDGE_{i}" for i, e in enumerate(project.edges, 1)},
                      "regions": {f.id: f"{owners[f.component]}.REGION_{i}" for i, f in enumerate(project.faces, 1) if f.material},
                      "mounting": {project.mounting.selection: "WSFIX"}})
