"""Derive shared body-seating and door-closing steps from participating components."""

from typing import Iterable, Mapping

SEAL = "seal"
DOOR = "moving_panel"
BODY = "vehicle_body"
UNASSIGNED = "unassigned"

BODY_THEN_DOOR = "body_then_door"
DOOR_ONLY = "door_only"


def _value(item, name, default=None):
    if isinstance(item, Mapping):
        return item.get(name, default)
    return getattr(item, name, default)


def _id(item):
    return _value(item, "id")


def _role(item):
    return _value(item, "role")


def component_instances(project):
    """Give each participating physical component a deterministic Abaqus name."""
    solids = {face.component for face in project.material_regions}
    curves = {edge.component for edge in project.edges}
    mapping = {}
    for role, prefix in ((SEAL, "WS"), (DOOR, "PANEL"), (BODY, "BODY")):
        if role == BODY and project.analysis.mode not in (BODY_THEN_DOOR, "holding_force"):
            continue
        ids = solids if role == SEAL else curves
        participants = [c for c in project.components if c.role == role and c.id in ids]
        for number, component in enumerate(participants, 1):
            mapping[component.id] = f"{prefix}-{number}"
    return mapping


def multi_instances(project):
    if project.schema_version < 4:
        return {}
    instances = component_instances(project)
    return instances if project.is_holding or any(name.endswith("-2") for name in instances.values()) else {}


def counts(components: Iterable, edges: Iterable, faces: Iterable) -> dict[str, int]:
    """Count participating components per role.

    ``edges`` and ``faces`` are the project's owned geometry. A component with no
    geometry at all is not participating yet; a seal without a solid region is
    not a valid seal assembly.
    """
    curved = {_value(edge, "component") for edge in edges}
    solid = {_value(face, "component") for face in faces if not _value(face, "cavity", False)}
    participating = curved | solid
    result = {SEAL: 0, DOOR: 0, BODY: 0, UNASSIGNED: 0}
    for component in components:
        identifier = _id(component)
        role = _role(component)
        if role not in result:
            continue
        if role == SEAL:
            if identifier in solid:
                result[SEAL] += 1
        elif identifier in participating:
            result[role] += 1
    return result


def findings(components: Iterable, edges: Iterable, faces: Iterable) -> list[dict]:
    """Actionable, code-bearing role findings for readiness and the browser."""
    tally = counts(components, edges, faces)
    result: list[dict] = []
    if tally[UNASSIGNED]:
        result.append({"code": "components.unassigned", "count": tally[UNASSIGNED]})
    if tally[SEAL] == 0:
        result.append({"code": "components.no_seal", "count": 0})
    if tally[DOOR] == 0:
        result.append({"code": "components.no_moving_panel", "count": 0})
    return result


def derive_mode(components: Iterable, edges: Iterable, faces: Iterable) -> str:
    """The step sequence implied by the participating roles.

    A complete setup with participating bodies seats every body first. All doors
    then close together. Unassigned components remain visible to readiness.
    """
    tally = counts(components, edges, faces)
    if (
        tally[SEAL] >= 1
        and tally[DOOR] >= 1
        and tally[BODY] >= 1
        and tally[UNASSIGNED] == 0
    ):
        return BODY_THEN_DOOR
    return DOOR_ONLY


def step_plan(components: Iterable, edges: Iterable, faces: Iterable) -> dict:
    """A readable summary of the derived sequence (mode, steps, findings)."""
    mode = derive_mode(components, edges, faces)
    steps = (
        [
            {"id": "bodyseating", "name": "Body seating", "role": "body"},
            {"id": "closing", "name": "Closing", "role": "door"},
        ]
        if mode == BODY_THEN_DOOR
        else [{"id": "closing", "name": "Closing", "role": "door"}]
    )
    return {
        "mode": mode,
        "steps": steps,
        "counts": counts(components, edges, faces),
        "findings": findings(components, edges, faces),
    }
