"""Shared workflow helpers for the mesh-first pipeline (not a test module)."""

from pathlib import Path

from services import store


def post(api, path, data):
    res = api.post(path, json=data)
    assert res.is_success, res.text
    return res.json()


def revision_id(revision):
    return str(revision["id"] if isinstance(revision, dict) else revision)


def save_model(api, revision, path):
    """Save the head as an .aqmodel and return the verified file binding."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    res = api.post(
        "/api/files/model/save",
        json={"revision": revision_id(revision), "path": str(path), "overwrite": True},
    )
    assert res.is_success, res.text
    return res.json()


def bind_model(api, revision, name="model", folder=None):
    target = Path(folder) if folder else store.root() / "models"
    return save_model(api, revision, target / (name + ".aqmodel"))


def create_model(api, name, example=True, dimension="2D", group=None):
    """Create a model. Tests that need geometry opt in to the example section."""
    body = {"name": name, "dimension": dimension, "example": example}
    if group:
        body["group"] = str(group)
    return post(api, "/api/projects", body)


def run_worker(owner="test"):
    from services.worker.__main__ import once

    assert once(owner)


def prepare_mesh(api, revision, owner="test"):
    mesh = post(api, "/api/meshes", {"revision": revision["id"], "token": store.new_id()})
    run_worker(owner)
    job = store.job(mesh["id"])
    assert job["status"] == "Completed", job["diagnostic"]
    return job


def save_fixture(api, mesh_id, labels):
    res = api.put("/api/meshes/" + str(mesh_id) + "/fixture", json={"labels": labels})
    assert res.is_success, res.text
    return res.json()


def legacy_fixture(api, mesh_id):
    """Resolve the stored CAD-edge mounting selection to nodes of this mesh."""
    return post(api, "/api/meshes/" + str(mesh_id) + "/fixture/edges", {})


def prepare_deck(api, revision, mesh_id, owner="test"):
    deck = post(
        api, "/api/decks", {"revision": revision["id"], "token": store.new_id(), "mesh": mesh_id}
    )
    run_worker(owner)
    job = store.job(deck["id"])
    assert job["status"] == "Completed", job["diagnostic"]
    return job


def prepared(api, revision=None, owner="test"):
    """Create (if needed) a model with a completed mesh, fixture and deck."""
    if revision is None:
        revision = create_model(api, "Section")
    mesh = prepare_mesh(api, revision, owner)
    labels = legacy_fixture(api, mesh["id"])["labels"]
    save_fixture(api, mesh["id"], labels)
    deck = prepare_deck(api, revision, mesh["id"], owner)
    return revision, deck, mesh


def run_response(api, revision, deck, name="Test run", mode="ABAQUS", cpus=1, folder=None, **extra):
    """Submit without asserting success, for negative and conflict cases."""
    binding = bind_model(api, revision, name=name.replace(" ", "-"), folder=folder)
    return api.post(
        "/api/runs",
        json={
            "revision": revision_id(revision),
            "deck": deck["id"] if isinstance(deck, dict) else str(deck),
            "token": store.new_id(),
            "name": name,
            "mode": mode,
            "cpus": cpus,
            "model_path": binding["path"],
            "model_sha": binding["sha256"],
            **extra,
        },
    )


def start_run(api, revision, deck, name="Test run", cpus=1, folder=None):
    """Submit an ABAQUS run through the saved-model prerequisite.

    The test launcher double supplies manufactured results. The model is saved
    beside the derived result destination, exactly as the normal UI does.
    """
    binding = bind_model(api, revision, name=name.replace(" ", "-"), folder=folder)
    return post(
        api,
        "/api/runs",
        {
            "revision": revision_id(revision),
            "deck": deck["id"] if isinstance(deck, dict) else str(deck),
            "token": store.new_id(),
            "name": name,
            "mode": "ABAQUS",
            "cpus": cpus,
            "model_path": binding["path"],
            "model_sha": binding["sha256"],
        },
    )
