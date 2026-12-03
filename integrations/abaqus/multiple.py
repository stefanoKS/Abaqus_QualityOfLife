"""Shared-motion 2D compression with independently identifiable physical parts."""

from collections import defaultdict
from dataclasses import dataclass, field

from packages.engineering import fixture, motion
from packages.engineering.roles import multi_instances
from . import deck


@dataclass
class Part:
    component: str
    alias: str
    role: str
    instance: str
    elements: list
    labels: list
    assessment: dict = field(default_factory=dict)

    @property
    def name(self):
        return self.instance.replace("-", "_")

    @property
    def reference(self):
        return max(self.labels) + 1

    @property
    def rp_set(self):
        return self.name + "_RP"

    @property
    def surface(self):
        return {"door": "PANEL_FACE", "body": "BODY_FACE", "seal": "SEAL_EXTERIOR"}[self.role]


def assembly(project, mesh):
    owners = multi_instances(project)
    if mesh["component_instances"] != owners:
        raise ValueError("Component instances differ from this setup. Regenerate the mesh.")
    nodes, solids, doors, bodies = deck._validated_elements(project, mesh)
    grouped = defaultdict(list)
    for element in solids + doors + bodies:
        grouped[element["component"]].append(element)
    parts = []
    issues = []
    boundary = deck.exterior(solids)
    seal = deck._boundary_segments(nodes, boundary)
    for component in project.components:
        instance = mesh["component_instances"].get(component.id)
        if not instance:
            continue
        elements = grouped[component.id]
        if not elements:
            raise ValueError(f"No elements for {component.name}. Regenerate the mesh.")
        role = {"moving_panel": "door", "vehicle_body": "body", "seal": "seal"}[component.role]
        part = Part(
            component.id,
            component.alias or component.name,
            role,
            instance,
            elements,
            deck.door_profile_labels(elements),
        )
        parts.append(part)
        if role == "seal":
            continue
        prescribed = project.motion if role == "door" else project.motion.body
        try:
            ordered = deck.panel_order(elements, nodes, role, part.alias)
            source = deck.reference_surfaces(project, component=component.id)
            measured = deck.motion_assessment(
                nodes,
                boundary,
                ordered,
                prescribed,
                role=role,
                label=role,
                instance=instance,
                schema_version=project.schema_version,
                reference=source,
            )
            part.elements = deck.orient_toward(
                ordered,
                nodes,
                measured["direction_to_seal"],
                seal=seal,
                role=role,
                label=part.alias,
                offset=prescribed.offset,
                delta=measured["delta_mm"],
                reference={"seal": source["seal"], "profile": source[role]},
            )
            conditional = role == "door" and bool(bodies)
            part.assessment = dict(
                measured,
                component=part.component,
                label=part.alias,
                role=role,
                conditional_on_previous_deformation=conditional,
                assessment_basis="undeformed_reference_conditional"
                if conditional
                else "undeformed_reference",
            )
        except deck.PreparationError as exc:
            issues.append(
                dict(
                    code=exc.code,
                    stage=exc.stage,
                    role=role,
                    label=part.alias,
                    message=str(exc),
                    details={**exc.details, "label": part.alias, "component": component.id},
                )
            )
    return nodes, parts, issues


def assess(project, mesh):
    _, parts, issues = assembly(project, mesh)
    measured = [p.assessment for p in parts if p.assessment]
    result = dict(
        issues=issues,
        panels=measured,
        mode=project.analysis.mode,
        schema_version=project.schema_version,
        basis="two_step_undeformed_reference"
        if project.analysis.mode == "body_then_door"
        else "door_only_undeformed_reference",
    )
    for role in ("door", "body"):
        result[role] = next((p for p in measured if p["role"] == role), None)
    if issues:
        result.update(
            error=issues[0]["message"],
            **{k: issues[0][k] for k in ("code", "stage", "role", "details")},
        )
    return result


def checked_parts(project, mesh):
    nodes, parts, issues = assembly(project, mesh)
    if issues:
        item = issues[0]
        details = {k: v for k, v in item["details"].items() if k not in ("role", "stage")}
        raise deck.PreparationError(
            item["code"], item["message"], stage=item["stage"], role=item["role"], **details
        )
    return nodes, parts


def mounted_nodes(project, mesh, reviewed):
    if reviewed is None:
        selection = next(
            (s for s in project.selections if s.id == project.mounting.selection), None
        )
        reviewed = fixture.from_edges(mesh, selection.entities if selection else [])
    grouped = defaultdict(list)
    for label in fixture.normalize(reviewed, mesh):
        instance, number = fixture.parse(label)
        grouped[instance].append(number)
    return grouped


def write_assembly(project, mesh, reviewed):
    nodes, parts = checked_parts(project, mesh)
    fixed = mounted_nodes(project, mesh, reviewed)
    edge_sets = defaultdict(list)
    for idx, edge in enumerate(project.edges, 1):
        if edge.id in mesh["edge_nodes"]:
            edge_sets[edge.component].extend(
                deck.set_lines(f"*Nset, nset=EDGE_{idx}", mesh["edge_nodes"][edge.id])
            )
    lines = ["*Heading", "Abaqus QOL shared-motion 2D plane stress compression"]
    surfaces = {"door": [], "body": [], "seal": []}
    for part in parts:
        lines += [f"*Part, name={part.name}", "*Node"]
        if part.role == "seal":
            if not fixed[part.instance]:
                raise deck.PreparationError(
                    "fixture.component_empty",
                    f"Select fixed nodes on {part.alias}.",
                    stage="mounting",
                    component=part.component,
                    label=part.alias,
                )
            sections, _, _ = deck.solid_sections(project, nodes, part.elements, part.labels)
            lines += sections
            surface_rows = [
                f"{eid}, S{side}" for eid, side in deck.exterior(part.elements).values()
            ]
        else:
            for n in part.labels:
                lines.append(f"{n}, {deck.scalar(nodes[n][0])}, {deck.scalar(nodes[n][1])}")
            center = [sum(nodes[n][ax] for n in part.labels) / len(part.labels) for ax in (0, 1)]
            lines += [
                f"{part.reference}, {deck.scalar(center[0])}, {deck.scalar(center[1])}",
                "*Element, type=R2D2, elset=PROFILE",
            ]
            lines.extend(", ".join(map(str, [e["id"], *e["nodes"]])) for e in part.elements)
            surface_rows = ["PROFILE, SPOS"]
        lines += edge_sets[part.component]
        lines += [f"*Surface, type=ELEMENT, name={part.surface}", *surface_rows, "*End Part"]
        surfaces[part.role].append(f"ASSEMBLY_{part.instance}_{part.surface}")
    lines.append("*Assembly, name=ASSEMBLY")
    rigid = [p for p in parts if p.role != "seal"]
    for part in parts:
        lines.append(f"*Instance, name={part.instance}, part={part.name}")
        if part.role != "seal":
            prescribed = project.motion if part.role == "door" else project.motion.body
            lines.append(f"0., {deck.scalar(prescribed.offset)}, 0.")
        lines.append("*End Instance")
    for part in parts:
        if part.role == "seal":
            lines += deck.set_lines(
                f"*Nset, nset=WSFIX, instance={part.instance}", fixed[part.instance]
            )
        else:
            lines += [
                f"*Nset, nset={part.rp_set}, instance={part.instance}",
                str(part.reference),
                f"*Rigid Body, ref node={part.rp_set}, elset={part.instance}.PROFILE",
            ]
            if project.analysis.door_pressure:
                lines += deck.set_lines(
                    f"*Nset, nset=PANEL_PROFILE_NODES, instance={part.instance}", part.labels
                )
    lines.append("*End Assembly")
    used_materials = {f.material for f in project.material_regions}
    for idx, material in enumerate(project.materials, 1):
        if material.id in used_materials:
            lines += deck.material_cards(material, f"MAT_{idx}")
    lines += deck._contact_properties(project, bool(surfaces["body"]), surfaces)
    lines += ["*Boundary", "WSFIX, ENCASTRE"]
    for part in rigid:
        lines += [f"{part.rp_set}, 1, 2", f"{part.rp_set}, 6, 6"]
    phases = []
    if surfaces["body"]:
        phases.append(("Body seating", project.motion.body.duration))
    phases.append(("Closing", project.motion.duration))
    for name, duration in phases:
        lines += [
            f"*Step, name={name}, nlgeom=YES, amplitude=RAMP, inc=100000, unsymm=YES",
            "*Dynamic",
            f"{deck.scalar(min(0.0001, duration / 100))}, {deck.scalar(duration)}, 1e-13",
            "*Boundary",
        ]
        for part in rigid:
            prescribed = project.motion if part.role == "door" else project.motion.body
            target = motion.resolve(prescribed, project.schema_version, body=part.role == "body")
            if part.role == "door" and name == "Body seating":
                target = {"delta": [0.0, 0.0]}
            lines += deck._motion_boundary_lines(target, part.rp_set)
        lines += deck.output_cards(
            project, duration, [p.rp_set for p in rigid], "PANEL_PROFILE_NODES"
        )
        lines.append("*End Step")
    return "\n".join(lines + [""])
