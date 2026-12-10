"""Prevent known bad submissions and preserve specific terminal solver evidence."""
import pytest
from fastapi.testclient import TestClient
from integrations.abaqus import launcher
from services import store
from services.api.main import app
from support import prepared, run_response


@pytest.mark.parametrize("message,category", [
    (" ***ERROR: TOO MANY ATTEMPTS MADE FOR THIS INCREMENT", "convergence"),
    (" ***ERROR: TIME INCREMENT REQUIRED IS LESS THAN THE MINIMUM SPECIFIED", "convergence"),
    (" ***ERROR: EXCESSIVE DISTORTION AT ELEMENT 42", "distortion"),
    ("Numerical singularity at node WS-1.5 DOF 2\n ***ERROR: analysis terminated", "constraints"),
    ("No space left on device", "disk"),
    ("License checkout failed", "license"),
    (" ***ERROR: Process terminated by external request (SIGTERM)", "terminated"),
    (" ***ERROR: *CONTACT HAS TO BE DEFINED AS MODEL DATA\n           IN ABAQUS/STANDARD", "input_or_analysis"),
])
def test_terminal_cause_survives_nonzero_exit(tmp_path, message, category):
    (tmp_path / "analysis.msg").write_text(message)
    ok, reason = launcher.solver_evidence(tmp_path, 1)
    assert not ok and reason.startswith("[solver." + category + "]")
    assert "Evidence:" in reason
    if category == "input_or_analysis":
        assert "*CONTACT HAS TO BE DEFINED AS MODEL DATA IN ABAQUS/STANDARD" in reason


def test_warning_alone_does_not_turn_success_into_failure(tmp_path):
    (tmp_path / "analysis.msg").write_text("WARNING: numerical singularity resolved during iteration")
    (tmp_path / "analysis.sta").write_text("THE ANALYSIS HAS COMPLETED SUCCESSFULLY")
    (tmp_path / "analysis.odb").write_bytes(b"native placeholder")
    assert launcher.solver_evidence(tmp_path, 0)[0]


@pytest.mark.parametrize("artifact,damage", [
    ("analysis.inp", "changed"), ("mesh.json", "changed"),
    ("result-metadata.json", "missing"), ("result-metadata.json", "malformed"),
])
def test_preflight_refuses_damaged_deck_without_queueing(monkeypatch, tmp_path, artifact, damage):
    monkeypatch.setenv("SEAL_DATA", str(tmp_path / "data"))
    monkeypatch.setattr(launcher, "configured_launcher", lambda: tmp_path / "launcher")
    with TestClient(app, base_url="http://127.0.0.1") as api:
        revision, deck, mesh = prepared(api)
        path = store.job_dir(deck["id"]) / artifact
        if damage == "missing":
            path.unlink()
        else:
            path.write_text("invalid or changed bytes")
        readiness = api.get(f"/api/revisions/{revision['id']}/readiness").json()
        assert readiness["can_prepare"] and not readiness["can_submit"]
        assert "deck.artifact_invalid" in [f["code"] for f in readiness["submit_issues"]]
        response = run_response(api, revision, deck)
        assert response.status_code == 409, response.text
        assert "deck.artifact_invalid" in response.text
        assert not store.jobs(("ABAQUS",), project=revision["project"])
