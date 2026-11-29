"""File documents, independent pagination and the saved-model prerequisite.

The index is exercised through the real HTTP contract on disposable data roots.
No solver is launched: the launcher double writes a manufactured result when a
publication test needs one.
"""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from packages.engineering import portable
from services import documents, portable_files, store
from services.api.main import app
from support import (
    bind_model,
    create_model,
    legacy_fixture,
    prepared,
    prepare_deck,
    prepare_mesh,
    save_fixture,
    save_model,
    start_run,
)

from fake_abaqus import install as install_fake_abaqus


def api_for(monkeypatch, data: Path, launcher=None):
    monkeypatch.setenv("SEAL_DATA", str(data))
    monkeypatch.setenv(
        "SIMPLIFY_ABAQUS_LAUNCHER",
        str(launcher or install_fake_abaqus(data.parent / "launcher")),
    )
    return TestClient(app, base_url="http://127.0.0.1")


def seed_documents(kind: str, count: int, folder: Path):
    """Insert file documents directly to exercise pagination without 25 solves."""
    folder.mkdir(parents=True, exist_ok=True)
    for index in range(count):
        path = folder / f"{kind}-{index:02d}.{'aqmodel' if kind == 'model' else 'aqresult'}"
        path.write_bytes(b"seeded container")
        documents._upsert(
            {
                "kind": kind,
                "path": path,
                "sha256": documents.digest(path),
                "size": path.stat().st_size,
                "last_used": 1000 + index,
            }
        )


@pytest.mark.parametrize("kind", ["model", "result"])
def test_each_list_has_independent_ten_row_pages(monkeypatch, tmp_path, kind):
    with api_for(monkeypatch, tmp_path / "data") as api:
        seed_documents(kind, 25, tmp_path / "files")
        seen = []
        for page in (1, 2, 3):
            body = api.get(f"/api/documents?kind={kind}&page={page}&page_size=10").json()
            assert body["total"] == 25
            assert body["pages"] == 3
            assert len(body["items"]) == (10 if page < 3 else 5)
            seen.extend(row["id"] for row in body["items"])
        assert len(set(seen)) == 25
        # The other kind is untouched and independently empty.
        other = "result" if kind == "model" else "model"
        assert api.get(f"/api/documents?kind={other}").json()["total"] == 0
        # Filters apply before pagination.
        assert api.get(f"/api/documents?search={kind}-1&page_size=10").json()["total"] == 10


def test_zero_one_ten_eleven_entries_and_stable_page_two(monkeypatch, tmp_path):
    with api_for(monkeypatch, tmp_path / "data") as api:
        for count in (0, 1, 10, 11):
            with store.connection(True) as db:
                db.execute("DELETE FROM documents")
            seed_documents("model", count, tmp_path / f"files-{count}")
            body = api.get("/api/documents?kind=model&page=1").json()
            assert body["total"] == count
            assert len(body["items"]) == min(10, count)
            if count == 11:
                # Page 2 pinned with before= avoids a later insertion shifting rows.
                anchor = body["anchor"]
                seed_documents("model", 1, tmp_path / "late")
                later = api.get(
                    f"/api/documents?kind=model&page=2&before={anchor}",
                ).json()
                assert later["total"] == 11
                assert len(later["items"]) == 1


def test_drafts_legacy_duplicates_missing_and_relocation(monkeypatch, tmp_path):
    with api_for(monkeypatch, tmp_path / "data") as api:
        draft = create_model(api, "Unsaved weatherstrip", example=False)
        rows = api.get("/api/documents?kind=model").json()["items"]
        row = next(item for item in rows if item["revision"] == draft["id"])
        assert row["source"] == "draft" and row["path"] == ""

        first = tmp_path / "A" / "same.aqmodel"
        second = tmp_path / "B" / "same.aqmodel"
        binding = bind_model(api, draft, name="same", folder=tmp_path / "A")
        assert binding["path"] == str(first)
        # A second model with the same basename in another folder is a distinct row.
        other = create_model(api, "Other", example=False)
        bind_model(api, other, name="same", folder=tmp_path / "B")
        rows = api.get("/api/documents?kind=model").json()["items"]
        names = [item for item in rows if item["name"] == "same.aqmodel"]
        assert {item["folder"] for item in names} == {str(first.parent), str(second.parent)}
        # Canonical deduplication: saving the same canonical path updates one row.
        before = api.get("/api/documents?kind=model").json()["total"]
        bind_model(api, draft, name="same", folder=tmp_path / "A")
        assert api.get("/api/documents?kind=model").json()["total"] == before

        # A moved file is reported missing and can be relocated without rewriting.
        first.rename(second.parent / "moved.aqmodel")
        missing = next(
            item
            for item in api.get("/api/documents?kind=model").json()["items"]
            if item["path"] == str(first)
        )
        assert missing["missing"] is True
        relocated = api.post(
            f"/api/documents/{missing['id']}/relocate",
            json={"path": str(second.parent / "moved.aqmodel")},
        )
        assert relocated.is_success, relocated.text
        assert relocated.json()["missing"] is False
        assert relocated.json()["path"].endswith("moved.aqmodel")


def test_runs_page_has_ten_rows_and_a_page_independent_active_count(monkeypatch, tmp_path):
    with api_for(monkeypatch, tmp_path / "data") as api:
        revision = create_model(api, "Paged runs", example=False)
        now = __import__("time").time()
        with store.connection(True) as db:
            for index in range(25):
                db.execute(
                    """INSERT INTO jobs(id,revision,name,mode,scenario,cpus,token,created,started,
                       ended,solver,extraction,phase,manifest)
                       VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (
                        store.new_id(),
                        revision["id"],
                        f"Run {index:02d}",
                        "ABAQUS",
                        "success",
                        1,
                        store.new_id(),
                        now - index,
                        now - index,
                        now - index + 10,
                        "Succeeded",
                        "Succeeded",
                        "Results ready",
                        "[]",
                    ),
                )
            live = store.new_id()
            db.execute(
                """INSERT INTO jobs(id,revision,name,mode,scenario,cpus,token,created,started,
                   heartbeat,solver,extraction,phase,manifest)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    live,
                    revision["id"],
                    "Live run",
                    "ABAQUS",
                    "success",
                    1,
                    store.new_id(),
                    now,
                    now,
                    now,
                    "Running",
                    "Pending",
                    "Panel closing",
                    "[]",
                ),
            )
        seen = []
        for page in (1, 2, 3):
            body = api.get(f"/api/runs/page?page={page}&page_size=10").json()
            assert body["total"] == 26
            assert body["pages"] == 3
            assert len(body["items"]) == (10 if page < 3 else 6)
            seen.extend(row["id"] for row in body["items"])
            assert body["active"] == 1
        assert len(set(seen)) == 26
        # The active count does not depend on the visible page or a status filter.
        filtered = api.get("/api/runs/page?state=Completed").json()
        assert filtered["total"] == 25
        assert filtered["active"] == 1
        # A page-two anchor keeps its rows while a newer run is inserted.
        anchor = api.get("/api/runs/page?page=1").json()["items"][0]["created"]
        before = api.get(f"/api/runs/page?page=2&before={anchor}").json()
        with store.connection(True) as db:
            db.execute(
                """INSERT INTO jobs(id,revision,name,mode,scenario,cpus,token,created,solver,
                   extraction,phase,manifest) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    store.new_id(),
                    revision["id"],
                    "Newest",
                    "ABAQUS",
                    "success",
                    1,
                    store.new_id(),
                    now + 5,
                    "Succeeded",
                    "Succeeded",
                    "Results ready",
                    "[]",
                ),
            )
        after = api.get(f"/api/runs/page?page=2&before={anchor}").json()
        assert [row["id"] for row in after["items"]] == [row["id"] for row in before["items"]]


def test_known_legacy_recent_paths_are_imported_once(monkeypatch, tmp_path):
    with api_for(monkeypatch, tmp_path / "data") as api:
        revision = create_model(api, "Legacy recent", example=False)
        path = tmp_path / "legacy" / "recent.aqmodel"
        path.parent.mkdir()
        portable_files.save_model(revision["id"], str(path))
        # The path is not in the index yet (as if it came from an older browser).
        assert api.get("/api/documents?kind=model").json()["total"] == 1  # draft only
        imported = api.post("/api/documents/import", json={"paths": [str(path)]})
        assert imported.is_success, imported.text
        assert imported.json()[0]["path"] == str(path)
        # The imported file is a new independent head; the original draft stays.
        assert api.get("/api/documents?kind=model").json()["total"] == 2
        # Re-import is canonical and never duplicates the row.
        again = api.post("/api/documents/import", json={"paths": [str(path)]})
        assert again.json()[0]["id"] == imported.json()[0]["id"]
        assert api.get("/api/documents?kind=model").json()["total"] == 2


def test_submit_requires_a_verified_saved_model_and_sibling_folder(monkeypatch, tmp_path):
    launch = install_fake_abaqus(tmp_path / "launch")
    with api_for(monkeypatch, tmp_path / "data", launch) as api:
        revision = create_model(api, "Prerequisite", example=True)
        _, deck, _ = prepared(api, revision)
        token = store.new_id()
        payload = {
            "revision": revision["id"],
            "deck": deck["id"],
            "token": token,
            "name": "No model",
            "mode": "ABAQUS",
        }
        missing = api.post("/api/runs", json=payload)
        assert missing.status_code == 422
        assert "Save the model" in missing.json()["detail"]

        binding = bind_model(api, revision, name="prereq", folder=tmp_path / "models")
        bypass = api.post(
            "/api/runs",
            json={
                **payload,
                "token": store.new_id(),
                "model_path": binding["path"],
                "model_sha": binding["sha256"],
                "output_dir": str(tmp_path / "elsewhere"),
            },
        )
        assert bypass.status_code == 422
        assert "beside the submitted .aqmodel" in bypass.json()["detail"]

        stale_sha = api.post(
            "/api/runs",
            json={
                **payload,
                "token": store.new_id(),
                "model_path": binding["path"],
                "model_sha": "0" * 64,
            },
        )
        assert stale_sha.status_code == 422
        assert "changed after" in stale_sha.json()["detail"]

        # An edit that was never saved into the file is refused before queueing.
        edited = json.loads(json.dumps(revision["setup"]))
        edited["name"] = "Edited after save"
        head = api.put(
            "/api/projects/" + revision["project"],
            json={"base": revision["id"], "setup": edited},
        ).json()
        dirty = api.post(
            "/api/runs",
            json={
                **payload,
                "revision": head["id"],
                "token": store.new_id(),
                "model_path": binding["path"],
                "model_sha": binding["sha256"],
            },
        )
        assert dirty.status_code == 422
        assert "current setup" in dirty.json()["detail"]
        assert not api.get("/api/runs").json()


def test_failed_publication_retries_the_captured_folder_without_a_solver(monkeypatch, tmp_path):
    launch = install_fake_abaqus(tmp_path / "launch")
    folder = tmp_path / "retry folder"
    folder.mkdir()
    with api_for(monkeypatch, tmp_path / "data", launch) as api:
        revision = create_model(api, "Retry publication", example=True)
        _, deck, _ = prepared(api, revision)
        run = start_run(api, revision, deck, name="Retry publication", folder=folder)
        from services.worker.__main__ import once

        assert once("test") and once("test")
        job = store.job(run["id"])
        assert job["publication"] == "Saved"
        original = Path(job["result_file"])
        # Simulate a failed publish that left the validated generation openable.
        store.set_publication(run["id"], None, "Failed", error="share unavailable")
        failed = api.get("/api/jobs/" + run["id"]).json()
        assert failed["progress"]["percent"] == 99
        assert failed["progress"]["publication_pending"] is True

        # The explicit retry targets the captured sibling folder and never
        # resubmits the solver.
        before_jobs = len(store.jobs())
        retried = api.post("/api/jobs/" + run["id"] + "/result-file", json={})
        assert retried.is_success, retried.text
        after = store.job(run["id"])
        assert after["publication"] == "Saved"
        assert Path(after["result_file"]).parent == folder
        assert Path(after["result_file"]).is_file()
        assert original.is_file(), "an earlier result file is never removed"
        assert len(store.jobs()) == before_jobs


def test_two_runs_from_the_same_model_publish_distinct_files_beside_it(monkeypatch, tmp_path):
    launch = install_fake_abaqus(tmp_path / "launch")
    folder_a = tmp_path / "run folder A"
    folder_b = tmp_path / "run folder B"
    folder_a.mkdir()
    folder_b.mkdir()
    with api_for(monkeypatch, tmp_path / "data", launch) as api:
        revision = create_model(api, "Two runs", example=True)
        _, deck, _ = prepared(api, revision)
        first = start_run(api, revision, deck, name="APLR closure", folder=folder_a)
        from services.worker.__main__ import once

        assert once("test") and once("test")
        one = store.job(first["id"])
        assert one["status"] == "Completed", one["diagnostic"]
        assert one["publication"] == "Saved"
        first_file = Path(one["result_file"])
        assert first_file.parent == folder_a and first_file.is_file()

        # A second run of the same saved model produces another unique file.
        second = start_run(api, revision, deck, name="APLR closure", folder=folder_a)
        assert once("test") and once("test")
        two = store.job(second["id"])
        assert two["publication"] == "Saved"
        second_file = Path(two["result_file"])
        assert second_file.parent == folder_a and second_file.is_file()
        assert first_file != second_file
        assert len(list(folder_a.glob("*.aqresult"))) == 2

        # Save As to B after the first submission: the next run lands in B while
        # the first run's destination and file stay exactly where they were.
        bind_model(api, revision, name="APLR", folder=folder_b)
        third = start_run(api, revision, deck, name="APLR closure", folder=folder_b)
        assert once("test") and once("test")
        moved = store.job(third["id"])
        assert Path(moved["result_file"]).parent == folder_b
        assert first_file.is_file() and first_file.parent == folder_a
        assert len(list(folder_b.glob("*.aqresult"))) == 1

        # Dashboard Open result reopens the portable file read-only in a fresh root.
    with api_for(monkeypatch, tmp_path / "fresh", launch) as fresh:
        for path in (first_file, second_file, Path(moved["result_file"])):
            opened = fresh.post("/api/files/result/open", json={"path": str(path)})
            assert opened.is_success, opened.text
            assert opened.json()["mode"] == "ABAQUS"
        listed = fresh.get("/api/documents?kind=result").json()
        assert listed["total"] == 3

def _post_run(api, revision, deck, path, sha, token=None, name="Document identity"):
    """Post a run directly, without saving the model again."""
    return api.post(
        "/api/runs",
        json={
            "name": name,
            "revision": revision["id"],
            "deck": deck["id"],
            "token": token or store.new_id(),
            "cpus": 1,
            "mode": "ABAQUS",
            "model_path": str(path),
            "model_sha": sha,
        },
    )


def _document_row(api, path):
    rows = api.get("/api/documents?kind=model&page_size=100").json()["items"]
    return next(row for row in rows if row["path"] == str(path))


def test_a_saved_file_only_submits_the_deck_it_actually_contains(monkeypatch, tmp_path):
    """A file with another fixed-node review must not enqueue the newer deck.

    Two models from the same example produce identical mesh bytes but different
    fixed-node reviews. The file-to-deck identity is the mesh *job*, so editing
    one model can never change what another model's unchanged file proves.
    """
    launch = install_fake_abaqus(tmp_path / "launch")
    with api_for(monkeypatch, tmp_path / "data", launch) as api:
        a = create_model(api, "Model A", example=True)
        mesh_a = prepare_mesh(api, a)
        labels_a = legacy_fixture(api, mesh_a["id"])["labels"]
        assert len(labels_a) >= 4
        save_fixture(api, mesh_a["id"], labels_a)
        deck_a = prepare_deck(api, a, mesh_a["id"])

        b = create_model(api, "Model B", example=True)
        mesh_b = prepare_mesh(api, b)
        assert mesh_b["mesh_digest"] == mesh_a["mesh_digest"]
        assert mesh_b["id"] != mesh_a["id"]
        save_fixture(api, mesh_b["id"], labels_a[:2])

        # Save A once while it still carries the full review.
        path_a = tmp_path / "A" / "model.aqmodel"
        saved = save_model(api, a, path_a)
        assert saved["sha256"] == documents.digest(path_a)
        container = portable.read_container(path_a, portable.MODEL_KIND)
        packaged = json.loads(container["members"]["fixture.json"])
        assert len(packaged["labels"]) == len(labels_a)

        # Editing B's review must not disturb A's unchanged file. A/A with the
        # saved binding is accepted and lands beside A.
        save_fixture(api, mesh_b["id"], labels_a[:1])
        before = len(store.jobs())
        accepted = _post_run(api, a, deck_a, path_a, saved["sha256"])
        assert accepted.is_success, accepted.text
        assert len(store.jobs()) == before + 1
        job = store.job(accepted.json()["id"])
        assert job["model_sha"] == saved["sha256"]
        assert job["mesh_digest"] == mesh_a["mesh_digest"]
        assert job["fixture_hash"] == store.fixture(mesh_a["id"])["hash"]
        assert len(job["fixture_labels"]) == len(labels_a)
        assert job["output_dir"] == str(path_a.parent)
        assert job["document"] == _document_row(api, path_a)["id"]

        # Drain the accepted run so deck preparation claims its own queue entry.
        from services.worker.__main__ import once

        while once("test"):
            pass

        # A newer three-node review and its deck no longer match the saved file.
        three = labels_a[:3]
        save_fixture(api, mesh_a["id"], three)
        deck_three = prepare_deck(api, a, mesh_a["id"])
        assert deck_three["fixture_hash"] == store.fixture(mesh_a["id"])["hash"]
        before = len(store.jobs())
        rejected = _post_run(api, a, deck_three, path_a, saved["sha256"])
        assert rejected.status_code in (409, 422), rejected.text
        detail = rejected.json()["detail"].lower()
        assert "fixed" in detail and ("node" in detail or "selection" in detail)
        assert len(store.jobs()) == before
        assert documents.digest(path_a) == saved["sha256"], "the rejected post never rewrites the file"

        # Saving A again embeds the three reviewed nodes, and exactly one run is
        # accepted against the new deck and the sibling folder.
        renewed = save_model(api, a, path_a)
        assert renewed["sha256"] != saved["sha256"]
        before = len(store.jobs())
        one = _post_run(api, a, deck_three, path_a, renewed["sha256"])
        assert one.is_success, one.text
        assert len(store.jobs()) == before + 1
        run = store.job(one.json()["id"])
        assert run["model_sha"] == renewed["sha256"]
        assert run["mesh_digest"] == deck_three["mesh_digest"] == mesh_a["mesh_digest"]
        assert run["fixture_hash"] == deck_three["fixture_hash"]
        assert len(run["fixture_labels"]) == 3
        assert run["fixture_labels"] == store.fixture(mesh_a["id"])["labels"]
        assert run["output_dir"] == str(path_a.parent)


def test_enqueue_rechecks_captured_file_evidence_against_the_deck(monkeypatch, tmp_path):
    """The queue transaction refuses a captured file that differs from the deck.

    ``resolve_for_submit`` checks live state before enqueue. This guard is the
    final comparison against the deck's immutable snapshot, so a fixture change
    between file capture and the enqueue can never be accepted silently.
    """
    launch = install_fake_abaqus(tmp_path / "launch")
    with api_for(monkeypatch, tmp_path / "data", launch) as api:
        revision = create_model(api, "Snapshot", example=True)
        revision, deck, mesh = prepared(api, revision)
        binding = bind_model(api, revision, name="snapshot", folder=tmp_path / "models")
        evidence = documents.resolve_for_submit(
            revision["id"], model_path=binding["path"], model_sha=binding["sha256"]
        )
        stale = dict(evidence["file"])
        stale["fixture_hash"] = "0" * 64
        stale["fixture_count"] = max(0, evidence["file"]["fixture_count"] - 1)
        with pytest.raises(store.Conflict) as raised:
            store.submit(
                revision["id"],
                "stale capture",
                "ABAQUS",
                store.new_id(),
                deck=str(deck["id"]),
                output_dir=evidence["folder"],
                document=evidence["id"],
                model_path=evidence["path"],
                model_sha=evidence["sha256"],
                file_evidence=stale,
            )
        assert "fixed nodes" in str(raised.value)
        assert not api.get("/api/runs").json()


def test_relocation_verifies_the_file_before_retiring_an_entry(monkeypatch, tmp_path):
    """Locate must never turn a different file into this entry or drop its twin."""
    with api_for(monkeypatch, tmp_path / "data") as api:
        a = create_model(api, "A", example=False)
        b = create_model(api, "B", example=False)
        c = create_model(api, "C", example=False)
        folder_a = tmp_path / "図面" / "A"
        folder_b = tmp_path / "予備" / "B"
        path_a = folder_a / "モデル.aqmodel"
        path_b = folder_b / "モデル.aqmodel"
        save_model(api, a, path_a)
        save_model(api, b, path_b)
        row_a = _document_row(api, path_a)
        row_b = _document_row(api, path_b)
        assert row_a["id"] != row_b["id"]
        assert row_a["sha256"] != row_b["sha256"]

        path_a.rename(folder_a / "moved.aqmodel")
        moved = folder_a / "moved.aqmodel"

        # Wrong file already indexed: both rows, ids, shas and paths survive.
        wrong = api.post(
            "/api/documents/" + row_a["id"] + "/relocate", json={"path": str(path_b)}
        )
        assert wrong.status_code == 422, wrong.text
        assert "documents.relocate.different_file" in wrong.json()["detail"]
        rows = api.get("/api/documents?kind=model&page_size=100").json()["items"]
        by_id = {row["id"]: row for row in rows}
        assert by_id[row_a["id"]]["path"] == str(path_a)
        assert by_id[row_a["id"]]["sha256"] == row_a["sha256"]
        assert by_id[row_b["id"]]["path"] == str(path_b)
        assert by_id[row_b["id"]]["sha256"] == row_b["sha256"]

        # Wrong file unindexed.
        path_c = tmp_path / "third" / "other.aqmodel"
        save_model(api, c, path_c)
        unindexed = api.post(
            "/api/documents/" + row_a["id"] + "/relocate", json={"path": str(path_c)}
        )
        assert unindexed.status_code == 422
        assert "documents.relocate.different_file" in unindexed.json()["detail"]

        # A model entry cannot be pointed at a result container, and vice versa.
        result_like = tmp_path / "third" / "as-result.aqresult"
        portable.write_container(
            result_like,
            portable.RESULT_KIND,
            {"setup.json": b"{}", "results.json": b"{}"},
            {"api": 3},
        )
        wrong_kind = api.post(
            "/api/documents/" + row_a["id"] + "/relocate", json={"path": str(result_like)}
        )
        assert wrong_kind.status_code == 422
        assert "documents.relocate.wrong_kind" in wrong_kind.json()["detail"]

        # The genuine moved file is accepted once it is selected.
        located = api.post(
            "/api/documents/" + row_a["id"] + "/relocate", json={"path": str(moved)}
        )
        assert located.is_success, located.text
        assert located.json()["id"] == row_a["id"]
        assert located.json()["path"] == str(moved)
        assert located.json()["missing"] is False


def test_relocation_merges_an_identical_copy_without_orphaning_runs(monkeypatch, tmp_path):
    launch = install_fake_abaqus(tmp_path / "launch")
    with api_for(monkeypatch, tmp_path / "data", launch) as api:
        revision = create_model(api, "Copy collision", example=True)
        revision, deck, mesh = prepared(api, revision)
        folder = tmp_path / "moved"
        path = folder / "model.aqmodel"
        binding = save_model(api, revision, path)
        row = _document_row(api, path)

        # Register an exact byte copy under a second path and accept a run on it.
        copy_path = tmp_path / "copy" / "model.aqmodel"
        copy_path.parent.mkdir(parents=True)
        copy_path.write_bytes(path.read_bytes())
        imported = api.post("/api/documents/import", json={"paths": [str(copy_path)]})
        assert imported.is_success, imported.text
        copy_row = next(row for row in imported.json() if row["path"] == str(copy_path))
        assert copy_row["sha256"] == row["sha256"]
        run = _post_run(api, revision, deck, copy_path, binding["sha256"], name="On the copy")
        assert run.is_success, run.text
        assert store.job(run.json()["id"])["document"] == copy_row["id"]

        path.rename(folder / "gone.aqmodel")

        # The original entry is the one the engineer located: it keeps its id and
        # the duplicate is retired, with the accepted run repointed to it.
        merged = api.post(
            "/api/documents/" + row["id"] + "/relocate", json={"path": str(copy_path)}
        )
        assert merged.is_success, merged.text
        assert merged.json()["id"] == row["id"]
        assert merged.json()["path"] == str(copy_path)
        assert store.job(run.json()["id"])["document"] == row["id"]
        rows = api.get("/api/documents?kind=model&page_size=100").json()["items"]
        assert [item["id"] for item in rows if item["path"] == str(copy_path)] == [row["id"]]
        assert copy_row["id"] not in {item["id"] for item in rows}
        # A stale tab holding the retired id cannot retire the survivor.
        stale = api.post(
            "/api/documents/" + copy_row["id"] + "/relocate", json={"path": str(copy_path)}
        )
        assert stale.status_code == 404
        assert _document_row(api, copy_path)["id"] == row["id"]


def test_relocation_refuses_an_occupied_path_with_a_different_file(monkeypatch, tmp_path):
    """Locate may merge only an occupant whose registered digest is the same bytes.

    A moved A file placed on B's old path must not retire B or absorb B's run.
    """
    launch = install_fake_abaqus(tmp_path / "launch")
    with api_for(monkeypatch, tmp_path / "data", launch) as api:
        revision_a = create_model(api, "Occupant A", example=True)
        revision_b = create_model(api, "Occupant B", example=True)
        revision_b, deck_b, _mesh_b = prepared(api, revision_b)
        folder = tmp_path / "locate"
        path_a = folder / "A.aqmodel"
        path_b = folder / "B.aqmodel"
        save_model(api, revision_a, path_a)
        binding_b = save_model(api, revision_b, path_b)
        row_a = _document_row(api, path_a)
        row_b = _document_row(api, path_b)
        assert row_a["sha256"] != row_b["sha256"]
        run = _post_run(api, revision_b, deck_b, path_b, binding_b["sha256"], name="B run")
        assert run.is_success, run.text
        job_id = run.json()["id"]
        assert store.job(job_id)["document"] == row_b["id"]

        # B moves aside; A's exact bytes are placed on B's old path.
        path_b.rename(folder / "B-moved.aqmodel")
        path_b.write_bytes(path_a.read_bytes())

        rejected = api.post(
            "/api/documents/" + row_a["id"] + "/relocate", json={"path": str(path_b)}
        )
        assert rejected.status_code == 422, rejected.text
        assert "documents.relocate.occupied" in rejected.json()["detail"]

        rows = api.get("/api/documents?kind=model&page_size=100").json()["items"]
        by_id = {row["id"]: row for row in rows}
        assert by_id[row_a["id"]]["path"] == str(path_a)
        assert by_id[row_a["id"]]["sha256"] == row_a["sha256"]
        assert by_id[row_b["id"]]["path"] == str(path_b)
        assert by_id[row_b["id"]]["sha256"] == row_b["sha256"]
        assert store.job(job_id)["document"] == row_b["id"]


def test_a_legacy_entry_without_a_digest_is_opened_not_relocated(monkeypatch, tmp_path):
    with api_for(monkeypatch, tmp_path / "data") as api:
        path = tmp_path / "legacy.aqmodel"
        portable.write_container(
            path,
            portable.MODEL_KIND,
            {"model.json": b"{}", "source.json": b"{}"},
            {"api": 3},
        )
        row = documents._upsert({"kind": documents.MODEL, "path": str(path), "sha256": ""})
        response = api.post(
            "/api/documents/" + row["id"] + "/relocate", json={"path": str(path)}
        )
        assert response.status_code == 422
        detail = response.json()["detail"]
        assert "documents.relocate.no_digest" in detail
        assert "Open model" in detail


def _run_post(api, revision, deck, path, sha, token):
    return _post_run(api, revision, deck, path, sha, token=token)


def test_one_submission_token_cannot_report_success_for_another_destination(
    monkeypatch, tmp_path
):
    launch = install_fake_abaqus(tmp_path / "launch")
    with api_for(monkeypatch, tmp_path / "data", launch) as api:
        revision = create_model(api, "Same setup", example=True)
        revision, deck, mesh = prepared(api, revision)
        folder_a = tmp_path / "run A"
        folder_b = tmp_path / "run B"
        binding_a = bind_model(api, revision, name="same", folder=folder_a)
        binding_b = bind_model(api, revision, name="same", folder=folder_b)
        token = store.new_id()

        first = _run_post(api, revision, deck, binding_a["path"], binding_a["sha256"], token)
        assert first.is_success, first.text
        assert len(store.jobs()) == 1
        job = store.job(first.json()["id"])
        assert job["document"] == _document_row(api, binding_a["path"])["id"]
        assert job["model_path"] == binding_a["path"]
        assert job["model_sha"] == binding_a["sha256"]
        assert job["output_dir"] == str(folder_a)

        # Replaying the same request finds the accepted job and adds nothing.
        again = _run_post(api, revision, deck, binding_a["path"], binding_a["sha256"], token)
        assert again.is_success, again.text
        assert again.json()["id"] == first.json()["id"]
        assert len(store.jobs()) == 1

        # The same token with B's binding must conflict and change nothing.
        clash = _run_post(api, revision, deck, binding_b["path"], binding_b["sha256"], token)
        assert clash.status_code == 409, clash.text
        assert "different" in clash.json()["detail"].lower()
        assert len(store.jobs()) == 1
        assert store.job(job["id"])["model_path"] == binding_a["path"]
        assert store.job(job["id"])["output_dir"] == str(folder_a)
        rows = {row["path"]: row for row in api.get("/api/documents?kind=model&page_size=100").json()["items"]}
        assert rows[binding_a["path"]]["sha256"] == binding_a["sha256"]
        assert rows[binding_b["path"]]["sha256"] == binding_b["sha256"]

        # A new token intentionally submits B as its own job and destination.
        second = _run_post(
            api, revision, deck, binding_b["path"], binding_b["sha256"], store.new_id()
        )
        assert second.is_success, second.text
        assert second.json()["id"] != first.json()["id"]
        assert len(store.jobs()) == 2
        assert store.job(second.json()["id"])["output_dir"] == str(folder_b)


def test_lost_response_retry_resolves_the_same_job_without_launching_twice(
    monkeypatch, tmp_path
):
    launch = install_fake_abaqus(tmp_path / "launch")
    with api_for(monkeypatch, tmp_path / "data", launch) as api:
        revision = create_model(api, "Lost response", example=True)
        revision, deck, mesh = prepared(api, revision)
        binding = bind_model(api, revision, name="lost", folder=tmp_path / "models")
        token = store.new_id()

        def lose_response(binding_argument, revision_id):
            raise RuntimeError("the response was lost after the job was queued")

        original = documents.rebind_after_submit
        monkeypatch.setattr(documents, "rebind_after_submit", lose_response)
        with pytest.raises(RuntimeError):
            _run_post(api, revision, deck, binding["path"], binding["sha256"], token)
        accepted = store.jobs()
        assert len(accepted) == 1, "exactly one job is accepted before the response fails"
        job_id = accepted[0]["id"]

        # A retry with the same token and binding resolves the durable job, even
        # though bookkeeping never completed.
        monkeypatch.setattr(documents, "rebind_after_submit", original)
        retried = _run_post(api, revision, deck, binding["path"], binding["sha256"], token)
        assert retried.is_success, retried.text
        assert retried.json()["id"] == job_id
        assert len(store.jobs()) == 1

        from services.worker.__main__ import once

        assert once("test") and once("test")
        assert once("test") is False, "a lost response never queues a second launch"
        finished = store.job(job_id)
        assert finished["status"] == "Completed"
        assert finished["publication"] == "Saved"
        assert len(list((tmp_path / "models").glob("*.aqresult"))) == 1

def _seed_large_index(drafts: int, files: int, folder: Path):
    """Fill the two sources directly; no solves and no HTTP overhead."""
    folder.mkdir(parents=True, exist_ok=True)
    with store.connection(True) as db:
        group = store.legacy_group(db)
        for index in range(drafts):
            pid, rid = store.new_id(), store.new_id()
            db.execute(
                "INSERT INTO projects(id,head,group_id) VALUES (?,?,?)", (pid, rid, group)
            )
            db.execute(
                "INSERT INTO revisions(id,project,number,created,setup) VALUES (?,?,?,?,?)",
                (rid, pid, 1, 1000 + index, json.dumps({"name": f"Draft {index:04d}"})),
            )
        for index in range(files):
            path = folder / f"file-{index:04d}.aqmodel"
            path.write_bytes(b"x")
            db.execute(
                """INSERT INTO documents(id,kind,path,canonical,name,folder,sha256,size,
                   created,last_used,source) VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    store.new_id(),
                    "model",
                    str(path),
                    documents.canonical(path),
                    path.name,
                    str(folder),
                    documents.digest(path),
                    1,
                    2000 + index,
                    2000 + index,
                    "file",
                ),
            )


def test_a_large_index_pages_and_stats_only_the_returned_rows(monkeypatch, tmp_path):
    """Pages stay bounded: no every-draft scan and no stat of off-page rows."""
    import time

    with api_for(monkeypatch, tmp_path / "data") as api:
        _seed_large_index(1200, 1200, tmp_path / "files")
        rendered = []
        real_public = documents._public

        def counted(row):
            rendered.append(row["id"])
            return real_public(row)

        monkeypatch.setattr(documents, "_public", counted)

        started = time.perf_counter()
        first = documents.page(page=1)
        elapsed_first = time.perf_counter() - started
        rendered.clear()

        started = time.perf_counter()
        twentieth = documents.page(page=20)
        elapsed_twentieth = time.perf_counter() - started
        rendered.clear()

        started = time.perf_counter()
        late = documents.page(page=200)
        elapsed_late = time.perf_counter() - started

        assert first["total"] == 2400
        assert len(first["items"]) == 10
        assert len(twentieth["items"]) == 10
        assert len(late["items"]) == 10
        # Only the requested page is materialized and therefore stat'ed; the
        # 2 000+ off-page documents and drafts are never touched in Python.
        assert len(rendered) == 10
        assert len({row["id"] for row in first["items"]}) == 10
        assert first["items"][0]["last_used"] > twentieth["items"][0]["last_used"]
        # Filters still apply before pagination across both sources.
        assert documents.page(search="Draft 0007")["total"] == 1
        assert documents.page(search="Draft 0007", kind="result")["total"] == 0
        assert documents.page(kind="result")["total"] == 0
        # Generous ceilings; the recorded measurements are reported from evidence.
        assert elapsed_first < 1.0, elapsed_first
        assert elapsed_twentieth < 1.0, elapsed_twentieth
        assert elapsed_late < 1.0, elapsed_late
        print(
            "document page timings:",
            {"page1_s": round(elapsed_first, 4), "page20_s": round(elapsed_twentieth, 4),
             "page200_s": round(elapsed_late, 4)},
        )
