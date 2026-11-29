"""Submitted two-step plan → parser → store snapshot → API progress summary."""

from pathlib import Path

from fastapi.testclient import TestClient

from integrations.abaqus import launcher
from services import store
from services.api.main import app
from support import create_model, post, prepared, start_run

from fake_abaqus import install as install_fake_abaqus

HEADER = (
    " STEP INC ATT SEVERE EQUIL TOTAL TOTAL STEP INC OF DOF IF\n"
    " DISCON ITERS ITERS TIME/ TIME/LPF TIME/LPF MONITOR RIKS\n"
    " ITERS FREQ\n"
)


def api_for(monkeypatch, data: Path, launcher_path):
    monkeypatch.setenv("SEAL_DATA", str(data))
    monkeypatch.setenv("SIMPLIFY_ABAQUS_LAUNCHER", str(launcher_path))
    return TestClient(app, base_url="http://127.0.0.1")


def test_two_step_status_rows_drive_the_api_percentage(monkeypatch, tmp_path):
    launch = install_fake_abaqus(tmp_path / "launch")
    with api_for(monkeypatch, tmp_path / "data", launch) as api:
        revision = post(
            api,
            "/api/projects",
            {"name": "Progress", "example": True, "template": "two-panel"},
        )
        # A two-step submitted plan with two 0.5 s steps.
        setup = revision["setup"]
        setup["motion"]["body"]["duration"] = 0.5
        setup["motion"]["duration"] = 0.5
        revision = api.put(
            "/api/projects/" + revision["project"],
            json={"base": revision["id"], "setup": setup},
        ).json()
        _, deck, _ = prepared(api, revision)
        run = start_run(api, revision, deck)

        # Claim the run as a live worker would, then replay a split native write.
        claimed = store.claim("test")
        assert claimed is not None and claimed["id"] == run["id"]
        directory = store.job_dir(run["id"])
        directory.mkdir(parents=True, exist_ok=True)
        (directory / "analysis.sta").write_text(
            HEADER
            + "1 1 1 0 2 1 0.020 0.020 0.020\n"
            + "1 12 1 0 2 2 0.500 0.500 0.020\n",
            encoding="ascii",
        )
        store.record_progress(run["id"], "test", launcher.progress(directory))
        with (directory / "analysis.sta").open("a", encoding="ascii") as stream:
            stream.write("2 26 1 1 0 1 0.760 0.260 0.02000\n")
        # A partial final line must not be attributed as the latest increment.
        with (directory / "analysis.sta").open("a", encoding="ascii") as stream:
            stream.write("2 27 1 0 1 1 0.8")
        store.record_progress(run["id"], "test", launcher.progress(directory))

        live = api.get("/api/jobs/" + run["id"]).json()
        assert live["progress"]["percent"] == 75
        assert live["progress"]["determinate"] is True
        assert live["progress"]["active"] == 1
        assert [step["name"] for step in live["progress"]["plan"]] == [
            "Body seating",
            "Closing",
        ]
        assert [step["duration"] for step in live["progress"]["plan"]] == [0.5, 0.5]
        assert live["increment"] == 26
        assert live["step"] == "2"

        # Solver completion is 99 while extraction and publication are pending.
        store.update(
            run["id"],
            "test",
            solver="Succeeded",
            extraction="Queued",
            phase="Awaiting extraction",
        )
        processing = api.get("/api/jobs/" + run["id"]).json()
        assert processing["progress"]["percent"] == 99
        assert processing["progress"]["awaiting_extraction"] is True

        # Publication failure stays at 99 with a visible retry state.
        store.update(
            run["id"],
            "test",
            extraction="Succeeded",
            phase="Results ready",
            result_state="complete",
        )
        store.set_publication(run["id"], None, "Failed", error="share unavailable")
        failed = api.get("/api/jobs/" + run["id"]).json()
        assert failed["progress"]["percent"] == 99
        assert failed["progress"]["stage"] == "publication"
        assert failed["progress"]["publication_pending"] is True
        assert failed["publication_error"] == "share unavailable"

        store.set_publication(run["id"], "C:/models/Progress.aqresult", "Saved")
        done = api.get("/api/jobs/" + run["id"]).json()
        assert done["progress"]["percent"] == 100
        assert done["progress"]["complete"] is True


def test_solver_failure_keeps_its_last_measured_percentage(monkeypatch, tmp_path):
    launch = install_fake_abaqus(tmp_path / "launch")
    with api_for(monkeypatch, tmp_path / "data", launch) as api:
        revision = create_model(api, "Failure", example=True)
        _, deck, _ = prepared(api, revision)
        run = start_run(api, revision, deck)
        store.claim("test")
        directory = store.job_dir(run["id"])
        directory.mkdir(parents=True, exist_ok=True)
        (directory / "analysis.sta").write_text(
            HEADER + "1 40 1 0 2 1 0.400 0.400 0.020\n", encoding="ascii"
        )
        store.record_progress(run["id"], "test", launcher.progress(directory))
        store.update(
            run["id"],
            "test",
            solver="Failed",
            phase="Solver failed",
            diagnostic="not converged",
        )
        failed = api.get("/api/jobs/" + run["id"]).json()
        assert failed["progress"]["percent"] == 39
        assert failed["progress"]["failed"] is True
        assert failed["progress"]["stage"] == "failed"

    # The dashboard paged endpoint exposes the same summary and a page-wide count.
    with api_for(monkeypatch, tmp_path / "data2", launch) as api:
        revision = create_model(api, "Paged progress", example=True)
        _, deck, _ = prepared(api, revision)
        run = start_run(api, revision, deck)
        store.claim("test")
        directory = store.job_dir(run["id"])
        directory.mkdir(parents=True, exist_ok=True)
        (directory / "analysis.sta").write_text(
            HEADER + "1 26 1 1 0 1 0.760 0.260 0.020\n", encoding="ascii"
        )
        store.record_progress(run["id"], "test", launcher.progress(directory))
        page = api.get("/api/runs/page?page=1&page_size=10").json()
        assert page["total"] >= 1
        row = next(item for item in page["items"] if item["id"] == run["id"])
        assert row["progress"]["percent"] == 25
        assert page["active"] >= 1
