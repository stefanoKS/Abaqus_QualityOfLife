"""Local stdio MCP adapter for the running Abaqus QOL workbench."""
import os
import math
import webbrowser
from collections import defaultdict
from pathlib import Path
from typing import Annotated, Literal
from uuid import UUID, uuid4

import httpx
from mcp.server.fastmcp import FastMCP
from pydantic import BaseModel, ConfigDict, Field

ROOT = Path(__file__).resolve().parents[2]
URL = f"http://127.0.0.1:{int(os.getenv('ABAQUS_QOL_MCP_PORT', '8765'))}"
mcp = FastMCP("Abaqus QOL")
Role = Literal["seal", "moving_panel", "vehicle_body", "unassigned"]
Stroke = tuple[tuple[float, float], tuple[float, float]]
Multiplier = Annotated[float, Field(ge=0, allow_inf_nan=False)]


def api(method, route, **kwargs):
    with httpx.Client(base_url=URL, trust_env=False, timeout=120) as client:
        response = client.request(method, "/api/" + route, **kwargs)
    if not response.is_success:
        raise ValueError(f"{method} {route} ({response.status_code}): {response.text[:1500]}")
    return response.json()


def revision(rid):
    return api("GET", f"revisions/{rid}")


def summary(row):
    setup = row["setup"]
    faces = [{k: f[k] for k in ("id", "name", "component", "material", "cavity")}
             for f in setup["faces"]]
    return {"revision": row["id"], "project": row["project"],
            "workspace": f"{URL}/#workspace/{row['project']}", "source": setup["source"],
            "components": setup["components"], "faces": faces}


def save(row):
    return summary(api("PUT", f"projects/{row['project']}",
                       json={"base": row["id"], "setup": row["setup"]}))


@mcp.tool()
def import_drawing(path: str, detect_partition_guides: bool = True) -> dict:
    """Start a new compression draft from a local DWG or DXF. Relative paths use the repository root.
    Poll job_status for the imported revision. DWG guide detection recognizes isolated crossing LINEs.
    """
    source = (ROOT / path).resolve(strict=True)
    if not source.is_file() or source.suffix.lower() not in {".dwg", ".dxf"}:
        raise ValueError("Choose a .dwg or .dxf file.")
    if source.stat().st_size > 8 * 1024 * 1024:
        raise ValueError("Maximum drawing size is 8 MiB.")
    with source.open("rb") as drawing:
        row = api("POST", "projects", json={"name": source.stem[:100]})
        try:
            job = api("POST", f"projects/{row['project']}/drawing",
                      data={"base": row["id"], "detect_partition_guides": str(detect_partition_guides).lower()},
                      files={"file": (source.name, drawing, "application/octet-stream")})
        except (ValueError, httpx.HTTPError) as exc:
            raise ValueError(f"Draft {row['project']} was created. Check its workspace before retrying: {exc}") from exc
    return {"project": row["project"], "import_job": job["id"]}


@mcp.tool()
def job_status(job: UUID) -> dict:
    """Read worker state. A finished DWG import includes guide endpoints, CAD handles and target faces."""
    row = api("GET", f"jobs/{job}")
    result = {k: row[k] for k in ("id", "mode", "status", "solver", "extraction", "diagnostic",
                                  "result_state", "fixture_hash", "result_file", "cpus")}
    if row["mode"] == "MESH" and row["fixture"]:
        result["fixture_hash"] = row["fixture"]["hash"]
    if row["mode"] == "IMPORT" and row["status"] == "Completed":
        result.update(summary(api("GET", f"jobs/{job}/imported")))
        if "import-report.json" in row["manifest"]:
            report = api("GET", f"jobs/{job}/artifacts/import-report.json")
            if "partition_guides" in report:
                result["partition_guides"] = report["partition_guides"]
            result["warnings"] = report.get("warnings", [])
            result["skipped"] = report.get("skipped", [])
        if result["source"]["kind"] == "dwg" and "partition_guides" not in result:
            result["guide_detection"] = "Unavailable for this import. Check the import options and worker version."
    return result


def infer_roles(row):
    setup = row["setup"]
    material = {f["component"] for f in setup["faces"] if not f["cavity"]}
    display = api("POST", "display", json=setup)
    heights = defaultdict(list)
    for item in display["primitives"]:
        if item["kind"] == "edge":
            heights[item["component"]].extend(p[1] for p in item["points"])
    bounds = {cid: [min(y), max(y)] for cid, y in heights.items()}
    proposed = {}
    if setup["dimension"] == "2D" and len(material) == 1 and len(setup["components"]) == 3:
        seal = next(iter(material))
        low, high = bounds[seal]
        above = [cid for cid, (a, _) in bounds.items() if a > high]
        below = [cid for cid, (_, b) in bounds.items() if b < low]
        if len(above) == len(below) == 1:
            proposed = {seal: "seal", above[0]: "moving_panel", below[0]: "vehicle_body"}
    return {"roles": proposed, "y_ranges_mm": bounds,
            "rule": "One filled seal, one open profile wholly above (door), one wholly below (body)."}


@mcp.tool()
def inspect_model(revision_id: UUID) -> dict:
    """Inspect CAD IDs, assignments and predicted SingleWS roles before applying changes."""
    row = revision(revision_id)
    return {**summary(row), "proposal": infer_roles(row)}


@mcp.tool()
def assign_roles(revision_id: UUID, roles: dict[str, Role] | None = None) -> dict:
    """Save explicit CAD component roles, or automatically apply the unambiguous upper-door rule."""
    row = revision(revision_id)
    setup = row["setup"]
    if setup["dimension"] != "2D":
        raise ValueError("Door/body assignment requires a 2D compression model.")
    if roles is None:
        roles = infer_roles(row)["roles"]
        if not roles:
            raise ValueError("Ambiguous geometry. Supply roles keyed by the inspected component IDs.")
    components = {c["id"]: c for c in setup["components"]}
    if not roles or roles.keys() - components.keys():
        raise ValueError("Supply roles for known component IDs.")
    if all(components[cid]["role"] == role for cid, role in roles.items()):
        return summary(row)
    for cid, role in roles.items():
        components[cid]["role"] = role
    return save(row)


@mcp.tool()
def partition_region(revision_id: UUID, face: str, strokes: list[Stroke], apply: bool = False) -> dict:
    """Preview straight guides in drawing XY millimetres. Use detected strokes from job_status or specified
    engineering coordinates. Set apply=true to commit the same valid plan to its saved base revision."""
    row = revision(revision_id)
    body = {"base": str(revision_id), "face": face, "strokes": strokes}
    plan = api("POST", "partition/preview", json={**body, "setup": row["setup"]})["plan"]
    if not apply or plan["status"] != "valid":
        return {"applied": False, "plan": plan, "revision": row["id"]}
    updated = api("POST", f"projects/{row['project']}/partition", json=body)
    return {"applied": True, "plan": plan, **summary(updated)}


@mcp.tool()
def list_materials() -> list[dict]:
    """List active registered materials and their version numbers."""
    return [{k: m[k] for k in ("id", "name", "current_version")} for m in api("GET", "materials")
            if not m["archived"]]


@mcp.tool()
def assign_material_by_name(revision_id: UUID, faces: list[str], name: str, version: int | None = None) -> dict:
    """Assign an active library card by exact name to selected seal faces. Default to its current version."""
    matches = [m for m in list_materials() if m["name"].strip().casefold() == name.strip().casefold()]
    if len(matches) != 1:
        raise ValueError("No unique active material with that name. Use list_materials to select a library ID.")
    entry = matches[0]
    pinned = entry["current_version"] if version is None else version
    result = assign_material(revision_id, faces, UUID(entry["id"]), pinned)
    return {**result, "assigned_material": {"name": entry["name"], "id": entry["id"], "version": pinned}}


@mcp.tool()
def assign_material(revision_id: UUID, faces: list[str], library_id: UUID, version: int) -> dict:
    """Assign a specific registered material version to seal region CAD IDs, including partition children."""
    row = revision(revision_id)
    setup = row["setup"]
    seals = {c["id"] for c in setup["components"] if c["role"] == "seal"}
    eligible = {f["id"]: f for f in setup["faces"] if not f["cavity"] and f["component"] in seals}
    if not faces or set(faces) - eligible.keys():
        raise ValueError("Choose material-bearing seal region IDs.")
    entry = api("GET", f"materials/{library_id}")
    selected = next((v for v in entry["versions"] if v["version"] == version), None)
    if not selected or entry["archived"]:
        raise ValueError("Choose an active library entry and an existing version.")
    pinned = next((m for m in setup["materials"] if m.get("library_id") == entry["id"]
                   and m.get("library_version") == version), None)
    if pinned is None:
        pinned = {**selected["card"], "id": "mat" + uuid4().hex, "name": entry["name"],
                  "version": 1, "library_id": entry["id"], "library_version": version}
        setup["materials"].append(pinned)
    for fid in faces:
        eligible[fid]["material"] = pinned["id"]
    return save(row)


@mcp.tool()
def check_readiness(revision_id: UUID) -> dict:
    """Read the application's setup, mesh, fixture and submission findings."""
    return api("GET", f"revisions/{revision_id}/readiness")


class PanelMotion(BaseModel):
    model_config = ConfigDict(extra="forbid")
    angle: float
    stroke: float
    duration: float


@mcp.tool()
def configure_compression(revision_id: UUID, door: PanelMotion, body: PanelMotion,
                          thickness_mm: float, reporting_width_mm: float, mesh_size_mm: float) -> dict:
    """Set panel angles (degrees CCW from +X), strokes (mm), durations (s), thickness, width and mesh size."""
    row = revision(revision_id)
    setup = row["setup"]
    if setup["dimension"] != "2D":
        raise ValueError("Select a 2D compression revision.")
    setup["motion"].update(door.model_dump())
    setup["motion"]["body"].update(body.model_dump())
    setup["analysis"].update(thickness=thickness_mm, reporting_width=reporting_width_mm)
    setup["mesh"]["size"] = mesh_size_mm
    return save(row)


@mcp.tool()
def generate_mesh(revision_id: UUID, token: UUID) -> dict:
    """Queue a mesh for a configured revision. Reuse the same request token on retry."""
    job = api("POST", "meshes", json={"revision": str(revision_id), "token": str(token)})
    return {"mesh_job": job["id"], "status": job["status"]}


@mcp.tool()
def save_model(revision_id: UUID, path: str, base_sha: str | None = None) -> dict:
    """Save the model as a local .aqmodel. To update an existing file pass its previous saved hash."""
    target = (ROOT / path).resolve()
    if target.suffix.lower() != ".aqmodel":
        raise ValueError("Choose an .aqmodel path.")
    return api("POST", "files/model/save", json={"revision": str(revision_id), "path": str(target),
                                                "base_sha": base_sha})


@mcp.tool()
def seal_edges(revision_id: UUID) -> list[dict]:
    """Inspect seal CAD edge IDs, source handles and endpoint coordinates (mm) for mounting selection."""
    setup = revision(revision_id)["setup"]
    seals = {c["id"] for c in setup["components"] if c["role"] == "seal"}
    vertices = {v["id"]: v["xyz"] for v in setup["vertices"]}
    return [{"id": e["id"], "component": e["component"], "kind": e["kind"],
             "handle": e["source_handle"], "start": vertices[e["start"]], "end": vertices[e["end"]]}
            for e in setup["edges"] if e["component"] in seals]


@mcp.tool()
def select_mounting_edges(revision_id: UUID, edges: list[str]) -> dict:
    """Set the mounting selection using engineer-specified seal CAD edges on this revision."""
    row = revision(revision_id)
    setup = row["setup"]
    seals = {c["id"] for c in setup["components"] if c["role"] == "seal"}
    allowed = {e["id"] for e in setup["edges"] if e["component"] in seals}
    if not edges or set(edges) - allowed:
        raise ValueError("Select known seal edges.")
    selection = next(s for s in setup["selections"] if s["id"] == setup["mounting"]["selection"])
    selection["entities"] = list(dict.fromkeys(edges))
    return save(row)


@mcp.tool()
def resolve_mounting_nodes(revision_id: UUID, mesh_job: UUID) -> dict:
    """Preview the instance-qualified node labels for this revision's saved CAD mounting selection."""
    return api("POST", f"meshes/{mesh_job}/fixture/edges", params={"revision": str(revision_id)}, json={})


@mcp.tool()
def set_mesh_fixture(mesh_job: UUID, labels: list[str], expected_hash: str) -> dict:
    """Save reviewed instance-qualified fixed-node labels. Use the current fixture hash, initially empty."""
    row = api("PUT", f"meshes/{mesh_job}/fixture", json={"labels": labels, "expected_hash": expected_hash})
    return {"fixture": row["fixture"], "fixture_hash": row["fixture"]["hash"]}


@mcp.tool()
def prepare_deck(revision_id: UUID, mesh_job: UUID, fixture_hash: str, token: UUID) -> dict:
    """Prepare an Abaqus input deck for the reviewed mesh and fixture. Reuse token on retry."""
    row = api("POST", "decks", json={"revision": str(revision_id), "mesh": str(mesh_job),
                                     "fixture_hash": fixture_hash, "token": str(token)})
    return {"deck_job": row["id"], "status": row["status"]}


@mcp.tool()
def submit_run(revision_id: UUID, deck_job: UUID, document: str, name: str, token: UUID,
               cpus: Annotated[int, Field(ge=1, le=32)] = 1) -> dict:
    """Launch a licensed Abaqus run only when requested. Use the saved document ID and reuse token on retry."""
    row = api("POST", "runs", json={"revision": str(revision_id), "deck": str(deck_job),
                                    "document": document, "name": name, "cpus": cpus, "token": str(token)})
    return {"run_job": row["id"], "status": row["status"], "cpus": row["cpus"]}


@mcp.tool()
def result_index(run_job: UUID) -> dict:
    """Read the run's published result index with frame and measurement metadata."""
    return api("GET", f"jobs/{run_job}/artifacts/results.json")


@mcp.tool()
def open_results(run_job: UUID | None = None, display_multiplier: Multiplier = 1,
                 result_path: str | None = None) -> dict:
    """Open a run ID or a local .aqresult path in the workstation's default browser at the requested display multiplier."""
    if (run_job is None) == (result_path is None):
        raise ValueError("Supply exactly one run_job or result_path.")
    if result_path is not None:
        source = (ROOT / result_path).resolve(strict=True)
        if source.suffix.lower() != ".aqresult" or not source.is_file():
            raise ValueError("Choose an .aqresult file.")
        job = api("POST", "files/result/open", json={"path": str(source)})
        run_job = UUID(job["id"])
    else:
        job = api("GET", f"jobs/{run_job}")
    if not job["result"]["available"]:
        raise ValueError(f"Results unavailable: {job['status']}, extraction {job['extraction']}.")
    url = f"{URL}/#results/{run_job}"
    if display_multiplier != 1:
        url += f"/{display_multiplier}"
    return {"run_job": str(run_job), "browser_launch_requested": webbrowser.open_new_tab(url), "url": url,
            "result_state": job["result_state"], "display_multiplier": display_multiplier}


@mcp.tool()
def final_closing_load(run_job: UUID, display_multiplier: Multiplier = 1) -> dict:
    """Report signed door reference reaction projected onto the closing axis at the completed end of a single W/S run.
    Return the archived force in its recorded unit and a separately labeled display-scaled value."""
    job = api("GET", f"jobs/{run_job}")
    if (job["solver"] != "Succeeded" or job["extraction"] != "Succeeded"
            or job["result_state"] != "complete" or not job["result"]["available"]):
        raise ValueError(f"Final load unavailable: solver {job['solver']}, extraction {job['extraction']}, "
                         f"results {job['result_state']}.")
    generation = job["result"]["generation"]
    path = f"results/{generation}" if generation else "artifacts"
    index = api("GET", f"jobs/{run_job}/{path}/results.json")
    instances = [item["name"].upper() for item in index.get("instances", [])]
    if (index.get("dimension") != "2D" or index.get("welt") or index.get("otr")
            or sum(name.startswith("WS-") for name in instances) != 1
            or sum(name.startswith("PANEL-") for name in instances) != 1):
        raise ValueError("Final closing load requires a single W/S and one door in a 2D compression result.")
    if index.get("availability", "complete") != "complete":
        raise ValueError("The published result is incomplete.")
    steps = index.get("steps") or []
    closing = index.get("closing") or {}
    door = next((s for s in steps if s.get("role") == "door"), closing)
    frames = [f for f in index.get("frames", []) if (f.get("step_id") or f.get("step") or "").lower() == "closing"]
    # Earlier one-step results can have unnamed rows; require independent evidence of their owning step.
    single_step = (not index.get("body") and len(steps) <= 1 and frames
                   and len(frames) == len(index["frames"]))
    fallback_step = "closing" if single_step else ""
    samples = [r for r in index.get("history", []) if (r.get("step_id") or r.get("step") or fallback_step).lower() == "closing"
               and r.get("role") in (None, "door")]
    if not samples:
        raise ValueError("No measured Closing door history is available.")
    last = max(samples, key=lambda r: r["time"])
    end_times = []
    if steps and all(s.get("duration_s") is not None for s in steps):
        end_times.append(sum(s["duration_s"] for s in steps))
    if frames:
        end_times.append(max(f["total_time"] if f.get("total_time") is not None else f["time"] for f in frames))
    if not end_times or not math.isclose(last["time"], max(end_times), rel_tol=1e-6, abs_tol=1e-9):
        raise ValueError("The door history does not establish a measurement at the end of Closing.")
    force = last.get("force")
    if force is None or not math.isfinite(force) or not index.get("force_unit"):
        raise ValueError("The final projected force or its unit is unavailable.")
    if not door.get("direction"):
        raise ValueError("The archive does not identify the closing projection axis.")
    scaled = force * display_multiplier
    if not math.isfinite(scaled):
        raise ValueError("The display multiplier exceeds the measurable numeric range.")
    return {"run": str(run_job), "generation": generation, "execution": index["mode"],
            "step": last.get("step") or "Closing", "total_time_s": last["time"],
            "panel_instance": door.get("instance"), "reference_node": door.get("reference_label"),
            "closing_direction_xy": door.get("direction"), "projection": "signed RF along closing direction",
            "closing_displacement_mm": last.get("displacement"), "archived_load": force,
            "display_multiplier": display_multiplier, "display_load": scaled,
            "unit": index["force_unit"], "force_normalization": index.get("force_normalization"),
            "force_basis": index.get("force_basis"), "reporting_width_mm": index.get("reporting_width_mm"),
            "thickness_mm": index.get("thickness_mm", index.get("thickness"))}


if __name__ == "__main__":
    mcp.run(transport="stdio")
