"""Read one saved displacement frame from the running solver using Abaqus Python."""
import json
import math
from pathlib import Path

if __package__:
    from .extract_odb import _fields, _history, canonical_step, instance_topology, welt_measurements
else:
    from extract_odb import _fields, _history, canonical_step, instance_topology, welt_measurements


def latest_frame(odb, metadata):
    """The newest native frame with readable nodal U; frame zero is valid."""
    for step_ordinal, name in reversed(list(enumerate(odb.steps.keys()))):
        step = odb.steps[name]
        for ordinal in reversed(range(len(step.frames))):
            try:
                frame = step.frames[ordinal]
                displacements, _, _ = _fields(frame, {"U"}, metadata["dimension"])
                if not displacements:
                    continue
                total = float(step.totalTime + frame.frameValue)
                increment = frame.incrementNumber
            except Exception:
                # Abaqus may still be writing this frame. Try the previous saved one.
                continue
            instances = instance_topology(odb, metadata)
            payload = {
                "status": "ready", "step": name, "step_ordinal": step_ordinal,
                "frame_ordinal": ordinal, "increment": increment,
                "dimension": metadata["dimension"], "instances": instances,
                "frame": {"time": total, "displacements": displacements},
                "maximum": max(math.sqrt(sum(x*x for x in row[1:])) for rows in displacements.values() for row in rows),
            }
            welt = metadata.get("welt")
            if metadata.get("otr"):
                otr = metadata["otr"]
                payload.update(guide=otr["target"], local_time=float(frame.frameValue),
                               otr_mount={k: otr[k] for k in ("length", "guide_length", "radius", "tangent_angle", "base_tilt")})
            elif welt:
                coords = {n[0]: n[1:] for inst in instances if inst["name"] == "WS-1" for n in inst["nodes"]}
                rows = welt_measurements(welt, coords, displacements)
                payload.update(guide=welt["target"], heights=[[row[0], row[9]] for row in rows])
            else:
                motion = next((s for s in metadata.get("steps", []) if canonical_step(s["name"]) == canonical_step(name)), {})
                series = {}
                for ref in motion.get("references") or [None]:
                    instance = (ref or motion).get("instance") or (metadata.get("panel_reference") or {}).get("instance")
                    try:
                        rows = _history(step, metadata, step.totalTime, ref)
                        if instance and rows:
                            series[instance] = [[r["displacement"], r["force"]] for r in rows if r["time"] <= total + 1e-10]
                    except Exception:
                        # History may be flushed independently of nodal field output.
                        continue
                payload.update(curves=series, force_unit="N/mm" if metadata.get("force_normalization") == "per_mm" else "N")
            return payload
    return {"status": "waiting"}


def main():
    from odbAccess import openOdb

    # This private temporary directory belongs to this read, directly below the job.
    run = Path.cwd().parent
    metadata = json.loads((run / "result-metadata.json").read_text(encoding="utf-8"))
    try:
        odb = openOdb(path=str(run / "analysis.odb"), readOnly=True)
        try:
            payload = latest_frame(odb, metadata)
        finally:
            odb.close()
    except Exception as error:
        payload = {"status": "unavailable", "detail": str(error)}
    Path("preview.json").write_text(json.dumps(payload, allow_nan=False, separators=(",", ":")), encoding="utf-8")


if __name__ == "__main__":
    main()
