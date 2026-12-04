"""On-demand read-only ODB previews. Final extraction and publication are worker-owned."""
import json
import subprocess
import threading
from pathlib import Path
from tempfile import TemporaryDirectory

from integrations.abaqus import launcher
from services import store

_readers = set()
_lock = threading.Lock()


def snapshot(jid):
    job = store.job(jid)
    if job["mode"] != "ABAQUS":
        raise ValueError("A measured preview requires an Abaqus solver run.")
    if job["solver"] in {"Failed", "Cancelled", "Succeeded"}:
        return {"status": "finished"}
    directory = store.job_dir(jid)
    if not (directory / "analysis.odb").is_file() or not (directory / "result-metadata.json").is_file():
        return {"status": "waiting"}
    with _lock:
        if jid in _readers:
            return {"status": "busy"}
        _readers.add(jid)
    try:
        with TemporaryDirectory(prefix="preview-", dir=directory) as name:
            workspace = Path(name)
            with (workspace / "reader.log").open("wb") as stream:
                process = launcher.start_preview(launcher.configured_launcher(), workspace, stream)
                try:
                    code = process.wait(timeout=180)
                except subprocess.TimeoutExpired:
                    return {"status": "unavailable", "detail": "The ODB reader timed out."}
                finally:
                    if process.poll() is None:
                        launcher.stop_process(process)
                        process.wait(timeout=20)
            output = workspace / "preview.json"
            if code or not output.is_file():
                return {"status": "unavailable", "detail": (workspace / "reader.log").read_bytes()[-1200:].decode(errors="replace")}
            return json.loads(output.read_bytes())
    finally:
        with _lock:
            _readers.discard(jid)
