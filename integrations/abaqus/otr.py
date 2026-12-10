"""Abaqus/Standard contact seating and finite-length bonded OTR installation."""

import math

from packages.engineering import otr

from .deck import material_cards, set_lines
from .welt import fixture_labels, solid_part


def _output(lines):
    lines.extend(
        [
            "*Output, field, number interval=10",
            "*Node Output",
            "U, RF",
            "*Element Output, elset=WS-1.RUBBER",
            "S, LE",
            "*Contact Output",
            "CSTRESS",
            "*Output, history, frequency=1",
            "*Energy Output",
            "ALLSD, ALLIE",
            "*End Step",
        ]
    )


def _wall_start_offset(project, data):
    if "wall_start_offset" in data:
        return data["wall_start_offset"]
    # Older mesh files retained the offset of a joined channel. Recheck their
    # nominal facets before using them to write a new, wall-only seating deck.
    return otr.seating_offset(
        project, data["roll"], data["panel_points"], data["panel_faces"]
    )


def _rigid_surface(lines, name, points, faces, offset):
    # The two parts have independent nodes even where their nominal toes coincide.
    nodes, cells = otr.panel_surface(points, faces, offset)
    dx, dy = offset
    lines.extend([f"*Part, name={name}", "*Node"])
    for i, (x, y, z) in enumerate(nodes, 1):
        lines.append(f"{i}, {x:.12g}, {y:.12g}, {z:.12g}")
    ref = len(nodes) + 1
    lines.extend(
        [
            f"{ref}, {dx:.12g}, {dy:.12g}, 0.",
            "*Nset, nset=RP",
            str(ref),
            "*Element, type=R3D4, elset=FACETS",
        ]
    )
    for i, face in enumerate(cells, 1):
        lines.append(", ".join(map(str, [i, *(n + 1 for n in face)])))
    lines.extend(
        [
            "*Surface, name=CONTACT",
            "FACETS, SPOS",
            "*Rigid Body, ref node=RP, elset=FACETS",
            "*End Part",
        ]
    )


def write_inp(project, mesh, fixture):
    data = mesh["otr"]
    if set(fixture or []) != set(fixture_labels(mesh)):
        raise ValueError(
            "The OTR mounting nodes must match the selected CAD footprint."
        )
    spec = project.extrusion
    lines = solid_part(project, mesh, "OTR W/S bonded followability")
    lines[-1:-1] = set_lines(
        "*Elset, elset=RUBBER", [e["id"] for e in mesh["elements"]]
    )
    footprint = ["*Surface, name=SKIN", "RUBBER,"]
    for side, labels in data["footprint_sides"].items():
        footprint.extend(set_lines(f"*Elset, elset=LAND{side}", labels))
    footprint.append("*Surface, name=TAPE")
    footprint.extend(f"LAND{side}, S{side}" for side in data["footprint_sides"])
    lines[-1:-1] = footprint
    off_x, off_y = _wall_start_offset(project, data)
    _rigid_surface(
        lines, "FLOOR", data["panel_points"], data["panel_faces"][::2], (0.0, 0.0)
    )
    _rigid_surface(
        lines, "WALL", data["panel_points"], data["panel_faces"][1::2], (off_x, off_y)
    )
    lines.extend(
        [
            "*Assembly, name=Assembly",
            "*Instance, name=WS-1, part=WS",
            "*End Instance",
            "*Instance, name=FLOOR-1, part=FLOOR",
            "*End Instance",
            "*Instance, name=WALL-1, part=WALL",
            "*End Instance",
        ]
    )
    lines.extend(set_lines("*Nset, nset=BOND, instance=WS-1", data["base"]))
    origin_section = set(data["section_nodes"])
    lines.extend(
        set_lines("*Nset, nset=XY_SYMM, instance=WS-1", sorted(origin_section))
    )
    # The start face owns U3 in both steps, including nodes on the tape.
    axial_bond = sorted(set(data["base"]) - origin_section)
    if axial_bond:
        lines.extend(set_lines("*Nset, nset=BOND_AXIAL, instance=WS-1", axial_bond))
    lines.extend(["*End Assembly"])
    for i, material in enumerate(project.materials, 1):
        if any(f.material == material.id for f in project.material_regions):
            lines.extend(material_cards(material, f"MAT_{i}", require_density=False))
    lines.extend(
        [
            "*Contact",
            "*Contact Inclusions",
            "WS-1.SKIN, WS-1.SKIN",
            "WS-1.SKIN, FLOOR-1.CONTACT",
            "WS-1.SKIN, WALL-1.CONTACT",
            "*Contact Exclusions",
            "WS-1.TAPE, FLOOR-1.CONTACT",
        ]
    )
    bonded = set(data["base"])
    coords = {n["id"]: n["xyz"] for n in mesh["nodes"]}
    # The tail already follows its final tangent once the front reaches arc end.
    sweep_length = min(
        spec.length,
        spec.otr.guide_length,
        spec.radius * abs(math.radians(90 - spec.tangent_angle)),
    )
    fronts = [sweep_length * (i / 40) ** 2 * (3 - 2 * i / 40) for i in range(41)]
    driven = []
    for layer, s in enumerate(data["stations"]):
        for foot in data["bond_nodes"]:
            n = layer * data["stride"] + foot
            if n not in bonded:
                continue
            x, y, z = coords[n]
            samples = [otr.position(spec, s, x, y, front=q) for q in fronts]
            for axis, initial in [(2, y), (3, z)]:
                if axis == 3 and n in origin_section:
                    continue
                values = [p[axis - 1] - initial for p in samples]
                boundary = f"WS-1.{n}, {axis}, {axis}"
                if max(map(abs, values)) < 1e-12:
                    driven.extend(["*Boundary, op=NEW", boundary + ", 0."])
                else:
                    name = f"A{n}_{axis}"
                    lines.append("*Amplitude, name=" + name)
                    lines.extend(
                        f"{i / 40:.6g}, {v:.12g}" for i, v in enumerate(values)
                    )
                    driven.extend(
                        ["*Boundary, op=NEW, amplitude=" + name, boundary + ", 1."]
                    )
    # A sliding lip may require additional Newton iterations as contact changes.
    # Keep the default force, correction and penetration tolerances.
    contact_controls = (
        [
            "*Controls, parameters=LINE SEARCH",
            "5",
            "*Controls, parameters=TIME INCREMENTATION",
            "12, 18, , 48",
        ]
        if off_x or off_y
        else []
    )
    procedure = (
        "*Static, stabilize=0.0002, allsdtol=0.02" if contact_controls else "*Static"
    )
    panel_bc = [
        "FLOOR-1.RP, 1, 6, 0.",
        f"WALL-1.RP, 1, 1, {-off_x:.12g}",
        f"WALL-1.RP, 2, 2, {-off_y:.12g}",
        "WALL-1.RP, 3, 6, 0.",
    ]
    lines.extend(
        [
            "*Step, name=Seating, nlgeom=YES, inc=1500"
            + (", unsymm=YES" if contact_controls else ""),
            procedure,
            "0.05, 1., 1e-8, 0.1",
            *contact_controls,
            "*Boundary",
            "XY_SYMM, ZSYMM",
            "BOND, 1, 2, 0.",
            *(["BOND_AXIAL, 3, 3, 0."] if axial_bond else []),
            *panel_bc,
        ]
    )
    _output(lines)
    lines.extend(
        [
            "*Step, name=Followability, nlgeom=YES, inc=2000"
            + (", unsymm=YES" if contact_controls else ""),
            procedure,
            "0.01, 1., 1e-8, 0.04",
            "*Boundary, op=NEW",
            "XY_SYMM, ZSYMM",
            "BOND, 1, 1, 0.",
            *panel_bc,
            *driven,
        ]
    )
    _output(lines)
    return "\n".join([*lines, ""])


def metadata(project, mesh):
    spec = project.extrusion
    data = mesh["otr"]
    offset = _wall_start_offset(project, data)
    facets = len(data["panel_faces"]) // 2
    return {
        "version": 1,
        "dimension": "3D",
        "schema_version": project.schema_version,
        "formulation": project.formulation,
        "units": project.units,
        "thickness": None,
        "force_basis": "solid_3d",
        "force_normalization": "total",
        "placement": {},
        "sets": {"mounting": "BOND", "xy_symmetry": "XY_SYMM"},
        "requested": ["U", "RF", "S", "LE", "CSTRESS"],
        "steps": [
            {"name": name, "id": name.lower(), "duration_s": 1.0}
            for name in ("Seating", "Followability")
        ],
        "regions": {
            "WS-1": {str(e["id"]): e["entity"] for e in mesh["elements"]},
            "FLOOR-1": {str(i + 1): "floor" for i in range(facets)},
            "WALL-1": {str(i + 1): "wall" for i in range(facets)},
        },
        "otr": {
            **spec.otr.model_dump(),
            "length": spec.length,
            "radius": spec.radius,
            "tangent_angle": spec.tangent_angle,
            "target": data["target"],
            "roll_rad": data["roll"],
            "stabilization_fraction": 0.0002 if any(offset) else 0.0,
            "section_nodes": data["section_nodes"],
            "stations": data["stations"],
            "stride": data["stride"],
            "seating_offset": offset,
            "moving_instance": "WALL-1",
            "fixed_instance": "FLOOR-1",
            "selected_edges": data["bond_edges"],
            "section_angles": [
                otr.frame(spec, s, math.inf)[2] for s in data["stations"]
            ],
        },
    }
