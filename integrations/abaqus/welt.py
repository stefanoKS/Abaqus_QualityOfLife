"""Abaqus/Standard finite-strain installation of a straight extruded seal."""

import json

from packages.engineering.welt import position
from .deck import material_cards, set_lines


def deck_issue(directory, formulation="welt_followability"):
    try:
        with (directory / "result-metadata.json").open(encoding="utf-8") as stream:
            recorded = json.load(stream)
    except (OSError, ValueError):
        recorded = {}
    if recorded.get("sets", {}).get("xy_symmetry") != "XY_SYMM":
        return "deck.otr_symmetry" if formulation == "otr_followability" else "deck.welt_symmetry"
    if formulation == "welt_followability" and "S" not in recorded.get("requested", []):
        return "deck.welt_stress"
    return None


def _element_outputs(project):
    # Older portable models requested only U and RF. Every newly prepared
    # followability deck records integration-point stress for the contour.
    return ["S", "LE"] if "LE" in project.analysis.outputs else ["S"]


def fixture_labels(mesh):
    return [f"WS-1:{n}" for n in sorted((mesh.get("otr") or mesh.get("welt"))["base"])]


def solid_part(project, mesh, title):
    lines = ["*Heading", title + ", N-mm-s-tonne", "*Part, name=WS", "*Node"]
    lines.extend(
        f"{n['id']}, " + ", ".join(f"{x:.12g}" for x in n["xyz"]) for n in mesh["nodes"]
    )
    for kind in mesh["counts"]:
        lines.append(f"*Element, type={kind}")
        lines.extend(
            f"{e['id']}, " + ", ".join(map(str, e["nodes"]))
            for e in mesh["elements"]
            if e["type"] == kind
        )
    materials = {m.id: (m, f"MAT_{i}") for i, m in enumerate(project.materials, 1)}
    for i, face in enumerate(project.material_regions, 1):
        region = f"REGION_{i}"
        lines.extend(
            set_lines(f"*Elset, elset={region}", mesh["face_elements"][face.id])
        )
        lines.extend(
            [
                f"*Solid Section, elset={region}, material={materials[face.material][1]}",
                ",",
            ]
        )
    lines.append("*End Part")
    return lines


def write_inp(project, mesh, fixture):
    w = mesh["welt"]
    if set(fixture or []) != set(fixture_labels(mesh)):
        raise ValueError("The Welt base constraint must match the swept Y=0 base.")
    lines = solid_part(project, mesh, "Welt followability")
    materials = {m.id: (m, f"MAT_{i}") for i, m in enumerate(project.materials, 1)}
    lines.extend(
        [
            "*Assembly, name=Assembly",
            "*Instance, name=WS-1, part=WS",
            "*End Instance",
        ]
    )
    lines.extend(set_lines("*Nset, nset=BASE, instance=WS-1", w["base"]))
    lines.extend(set_lines("*Nset, nset=XY_SYMM, instance=WS-1", w["section_nodes"]))
    for i, node in enumerate(w["guide"]):
        lines.extend([f"*Nset, nset=GUIDE_{i}, instance=WS-1", str(node)])
    lines.append("*End Assembly")
    for mat_id in sorted({f.material for f in project.material_regions}):
        lines.extend(material_cards(*materials[mat_id], require_density=False))
    # Each station moves on the progressively bent path. Sampling is in step
    # time, not along a straight chord from its initial to final position.
    boundaries = []
    for i, s in enumerate(w["stations"]):
        samples = [position(project.extrusion, s, t / 40) for t in range(41)]
        for axis, initial in ((1, 0.0), (3, -s)):
            if i == 0 and axis == 3:
                continue  # ZSYMM already owns U3 on the origin section.
            values = [point[axis - 1] - initial for point in samples]
            if max(abs(v) for v in values) < 1e-12:
                boundaries.extend(["*Boundary", f"GUIDE_{i}, {axis}, {axis}, 0."])
                continue
            amp = f"A_{i}_{axis}"
            lines.append(f"*Amplitude, name={amp}")
            lines.extend(f"{t / 40:.6g}, {v:.12g}" for t, v in enumerate(values))
            boundaries.extend(
                [f"*Boundary, amplitude={amp}", f"GUIDE_{i}, {axis}, {axis}, 1."]
            )
    lines.extend(
        [
            "*Contact",
            "*Contact Inclusions, all exterior",
            "*Boundary",
            "BASE, 2, 2",
            "XY_SYMM, ZSYMM",
            "*Step, name=Followability, nlgeom=YES, inc=1000",
            "*Static",
            "0.025, 1., 1e-7, 0.05",
        ]
    )
    lines.extend(boundaries)
    lines.extend(["*Output, field, number interval=10", "*Node Output", "U, RF"])
    lines.extend(
        [
            "*Element Output, position=INTEGRATION POINTS",
            ", ".join(_element_outputs(project)),
        ]
    )
    return "\n".join([*lines, "*End Step", ""])


def metadata(project, mesh):
    spec = project.extrusion
    return {
        "version": 1,
        "schema_version": project.schema_version,
        "dimension": "3D",
        "units": project.units,
        "formulation": project.formulation,
        "welt": {**mesh["welt"], **spec.model_dump()},
        "steps": [{"name": "Followability", "id": "followability", "duration_s": 1.0}],
        "placement": {},
        "sets": {"mounting": "BASE", "xy_symmetry": "XY_SYMM"},
        "thickness": None,
        "force_normalization": "total",
        "force_basis": "solid_3d",
        "requested": ["U", "RF", *_element_outputs(project)],
        "regions": {"WS-1": {str(e["id"]): e["entity"] for e in mesh["elements"]}},
    }
