"""Read-only checks on prepared artifacts before accepting a new analysis."""
import json
from services import store


def prepared_artifact_issue(record):
    directory = store.job_dir(record["id"])
    try:
        inp = directory / "analysis.inp"
        mesh = directory / "mesh.json"
        if not record.get("input_hash") or not inp.stat().st_size or store.digest(inp) != record["input_hash"]:
            return "deck.artifact_invalid"
        if not record.get("mesh_digest") or store.digest(mesh) != record["mesh_digest"]:
            return "deck.artifact_invalid"
        for name in ("mesh.json", "result-metadata.json"):
            content = json.loads((directory / name).read_text(encoding="utf-8"))
            if not isinstance(content, dict) or not content:
                return "deck.artifact_invalid"
    except (OSError, ValueError, TypeError):
        return "deck.artifact_invalid"
    return None
