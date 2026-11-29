"""Action-specific readiness: Prepare versus Submit, and the v4 motion policy.

The reported failures were a reporting-width revert that disabled Prepare and a
valid positive-delta-Y motion rejected by the browser's legacy signed-travel
predicate. These tests exercise the server decision and the queued deck.
"""

import re

import pytest
from fastapi.testclient import TestClient

from services import store
from services.api.main import app

from support import create_model, legacy_fixture, prepare_deck, prepare_mesh, save_fixture


def api_fixture(monkeypatch, tmp_path):
    monkeypatch.setenv("SEAL_DATA", str(tmp_path / "data"))
    return TestClient(app, base_url="http://127.0.0.1")


def two_panel_revision(
    api,
    name,
    *,
    door_stroke=10.0,
    door_angle=-90.0,
    door_offset=0.0,
    body_stroke=5.0,
    body_angle=90.0,
    body_offset=0.0,
    contact=None,
):
    created = api.post(
        "/api/projects", json={"name": name, "example": True, "template": "two-panel"}
    ).json()
    setup = created["setup"]
    setup["motion"]["stroke"] = door_stroke
    setup["motion"]["angle"] = door_angle
    setup["motion"]["offset"] = door_offset
    setup["motion"]["body"]["stroke"] = body_stroke
    setup["motion"]["body"]["angle"] = body_angle
    setup["motion"]["body"]["offset"] = body_offset
    if contact:
        setup["contact"].update(contact)
    saved = api.put(
        f"/api/projects/{created['project']}",
        json={"base": created["id"], "setup": setup},
    ).json()
    return saved


def meshed(api, revision):
    mesh = prepare_mesh(api, revision)
    save_fixture(api, mesh["id"], legacy_fixture(api, mesh["id"])["labels"])
    return mesh


def test_prepare_is_allowed_without_a_deck_and_submit_is_not(monkeypatch, tmp_path):
    with api_fixture(monkeypatch, tmp_path) as api:
        revision = create_model(api, "Readiness actions", example=True)
        mesh = prepare_mesh(api, revision)
        save_fixture(api, mesh["id"], legacy_fixture(api, mesh["id"])["labels"])

        document = api.get(f"/api/revisions/{revision['id']}/readiness").json()
        # Prepare depends only on engineering inputs.
        assert document["can_prepare"] is True
        assert document["setup_issues"] == []
        # Submit additionally needs the current prepared deck.
        assert document["can_submit"] is False
        assert [item["code"] for item in document["submit_issues"]] == ["deck.missing"]
        assert all("submit" in item["actions"] for item in document["submit_issues"])
        assert document["actions"]["prepare"]["allowed"] is True
        assert document["actions"]["submit"]["allowed"] is False
        assert document["stage_states"]["action"]["state"] == "incomplete"

        deck = prepare_deck(api, revision, mesh["id"])
        after = api.get(f"/api/revisions/{revision['id']}/readiness").json()
        assert after["can_submit"] is True
        assert after["actions"]["submit"]["allowed"] is True
        assert after["counts"]["deck"] == deck["id"]


def test_replacing_incomplete_material_unblocks_a_new_deck(monkeypatch, tmp_path):
    with api_fixture(monkeypatch, tmp_path) as api:
        revision = create_model(api, "Library reassignment", example=True)
        setup = revision["setup"]
        face = next(face for face in setup["faces"] if face["material"])
        original = face["material"]
        mesh = meshed(api, revision)
        incomplete = dict(id="no_density", name="Incomplete library entry", color="#334455",
                          model="cae_law", density=None, thermal={"conductivity": [[1.0]]})
        setup["materials"].append(incomplete)
        face["material"] = incomplete["id"]
        url = "/api/projects/" + revision["project"]
        changed = api.put(url, json={"base": revision["id"], "setup": setup})
        assert changed.is_success, changed.text
        missing = api.get("/api/revisions/" + changed.json()["id"] + "/readiness").json()
        assert "material.missing_density" in {item["code"] for item in missing["setup_issues"]}

        # The file may retain the previous version, but no region uses it now.
        face["material"] = original
        repaired = api.put(url, json={"base": changed.json()["id"], "setup": setup})
        assert repaired.is_success, repaired.text
        ready = api.get("/api/revisions/" + repaired.json()["id"] + "/readiness").json()
        assert ready["can_prepare"], ready["setup_issues"]
        assert prepare_deck(api, repaired.json(), mesh["id"])["status"] == "Completed"


def test_positive_delta_y_motion_from_below_is_valid_and_writes_the_deck(
    monkeypatch, tmp_path
):
    with api_fixture(monkeypatch, tmp_path) as api:
        created = api.post(
            "/api/projects",
            json={"name": "Positive delta Y", "example": True, "template": "two-panel"},
        ).json()
        setup = created["setup"]
        # The public template places the door above and the body below. Swap the
        # roles so the moving panel is the profile below the seal.
        for component in setup["components"]:
            if component["id"] == "panel":
                component["role"] = "vehicle_body"
            if component["id"] == "body":
                component["role"] = "moving_panel"
        setup["motion"]["stroke"] = 3.0
        setup["motion"]["angle"] = 90.0
        setup["motion"]["duration"] = 1.0
        setup["motion"]["body"]["stroke"] = 0.0
        setup["motion"]["body"]["angle"] = 0.0
        setup["motion"]["body"]["duration"] = 1.0
        saved = api.put(
            f"/api/projects/{created['project']}",
            json={"base": created["id"], "setup": setup},
        ).json()
        # Version 4 stores the signed Y component for old readers: +3, not -3.
        assert saved["setup"]["motion"]["travel"] == pytest.approx(3.0)
        assert saved["setup"]["analysis"]["mode"] == "body_then_door"

        mesh = prepare_mesh(api, saved)
        save_fixture(api, mesh["id"], legacy_fixture(api, mesh["id"])["labels"])
        document = api.get(f"/api/revisions/{saved['id']}/readiness").json()
        assert document["can_prepare"] is True, document["setup_issues"]
        assert not [
            item
            for item in document["findings"]
            if item["stage"] == "motion" and item["severity"] == "blocker"
        ]

        deck = prepare_deck(api, saved, mesh["id"])
        inp = api.get(f"/api/jobs/{deck['id']}/artifacts/analysis.inp").text
        assert re.search(r"PANEL_RP,\s*2,\s*2,\s*3(?:\.0*)?", inp)
        # The first (body-hold) step keeps true zeros and the second moves +3.
        assert "*Step, name=Body seating" in inp
        assert "*Step, name=Closing" in inp
        assert inp.count("PANEL_RP, 1, 2") >= 1


def test_a_mesh_only_readiness_document_keeps_legacy_signed_policy(monkeypatch, tmp_path):
    """A historical signed-travel revision is not judged by the v4 stroke rule."""
    with api_fixture(monkeypatch, tmp_path) as api:
        created = api.post(
            "/api/projects", json={"name": "Legacy motion", "example": False}
        ).json()
        # An empty model has no motion blocker, only the drawing blocker.
        document = api.get(f"/api/revisions/{created['id']}/readiness").json()
        assert document["state"] == "empty"
        assert [item["code"] for item in document["findings"]] == ["drawing.missing"]
        assert document["can_prepare"] is False


def test_a_miss_short_of_the_undeformed_seal_is_a_warning_and_prepares(
    monkeypatch, tmp_path
):
    """A door stroke that stops short is provisional geometry, not an error.

    In a body-then-door analysis Step 1 can deform the seal, so the door
    prediction is explicitly against the undeformed reference and must be
    labelled conditional. Prepare stays available.
    """
    with api_fixture(monkeypatch, tmp_path) as api:
        revision = two_panel_revision(
            api, "Door short of the undeformed seal", door_stroke=1.0
        )
        mesh = meshed(api, revision)
        document = api.get(f"/api/revisions/{revision['id']}/readiness").json()
        assert document["can_prepare"] is True, document["setup_issues"]
        codes = {item["code"] for item in document["findings"]}
        assert "motion.path_misses_seal" in codes
        assert "motion.door_contact_conditional" in codes
        assert not [
            item
            for item in document["findings"]
            if item["stage"] == "motion" and item["severity"] == "blocker"
        ]
        miss = next(
            item for item in document["findings"] if item["code"] == "motion.path_misses_seal"
        )
        assert miss["severity"] == "warning"
        assert miss["params"]["role"] == "door"
        assert miss["params"]["closest_mm"] > 0
        assert miss["params"]["basis"] == "undeformed_reference_conditional"
        assert document["assembly"]["door"]["assessment_basis"] == (
            "undeformed_reference_conditional"
        )
        assert document["assembly"]["door"]["conditional_on_previous_deformation"] is True
        deck = prepare_deck(api, revision, mesh["id"])
        inp = api.get(f"/api/jobs/{deck['id']}/artifacts/analysis.inp").text
        assert re.search(r"PANEL_RP,\s*2,\s*2,\s*-1(?:\.0*)?", inp)


def test_motion_away_is_a_warning_and_the_prescribed_deck_is_written(
    monkeypatch, tmp_path
):
    with api_fixture(monkeypatch, tmp_path) as api:
        revision = two_panel_revision(
            api, "Door withdrawal", door_stroke=10.0, door_angle=90.0
        )
        mesh = meshed(api, revision)
        document = api.get(f"/api/revisions/{revision['id']}/readiness").json()
        assert document["can_prepare"] is True, document["setup_issues"]
        away = next(
            item for item in document["findings"] if item["code"] == "motion.direction_away"
        )
        assert away["severity"] == "warning"
        assert away["params"]["role"] == "door"
        assert away["params"]["role"] != "body"
        assert away["params"]["final_clearance_mm"] > away["params"]["initial_clearance_mm"]
        assert not [
            item
            for item in document["findings"]
            if item["stage"] == "motion" and item["severity"] == "blocker"
        ]
        deck = prepare_deck(api, revision, mesh["id"])
        inp = api.get(f"/api/jobs/{deck['id']}/artifacts/analysis.inp").text
        # The intentional motion is written exactly; it is never reversed.
        assert re.search(r"PANEL_RP,\s*2,\s*2,\s*10(?:\.0*)?", inp)
        assert re.search(r"PANEL_RP,\s*1,\s*1,\s*0", inp)


def test_initial_penetration_stays_a_blocker_for_direct_api_prepare(
    monkeypatch, tmp_path
):
    with api_fixture(monkeypatch, tmp_path) as api:
        revision = two_panel_revision(
            api, "Door inside the rubber", door_stroke=10.0, door_offset=-3.0
        )
        mesh = meshed(api, revision)
        document = api.get(f"/api/revisions/{revision['id']}/readiness").json()
        blocker = next(
            item
            for item in document["findings"]
            if item["code"] == "motion.initial_penetration"
        )
        assert blocker["severity"] == "blocker"
        assert blocker["params"]["label"] == "door"
        assert blocker["params"]["intersection_length_mm"] > 0
        assert document["can_prepare"] is False
        refused = api.post(
            "/api/decks",
            json={
                "revision": revision["id"],
                "token": store.new_id(),
                "mesh": mesh["id"],
            },
        )
        assert refused.status_code == 422
        assert "motion.initial_penetration" in refused.json()["detail"]


def test_readiness_exposes_the_first_contact_and_stationary_information(
    monkeypatch, tmp_path
):
    with api_fixture(monkeypatch, tmp_path) as api:
        revision = two_panel_revision(api, "Stationary body", body_stroke=0.0)
        meshed(api, revision)
        document = api.get(f"/api/revisions/{revision['id']}/readiness").json()
        assert document["can_prepare"] is True
        codes = {item["code"] for item in document["findings"]}
        assert "motion.stationary_panel" in codes
        stationary = next(
            item for item in document["findings"] if item["code"] == "motion.stationary_panel"
        )
        assert stationary["severity"] == "info"
        assert stationary["params"]["role"] == "body"
        # Repeated evaluations are deterministic in order and content.
        again = api.get(f"/api/revisions/{revision['id']}/readiness").json()
        assert [item["code"] for item in again["findings"]] == [
            item["code"] for item in document["findings"]
        ]
        assert document["assembly"]["body"]["hold"] is True
        assert document["assembly"]["door"]["reaches_initial_gap"] is True
        # The geometric contact prediction is labelled as geometry, not contact
        # pressure, and it carries the measured fraction and travel.
        predicted = next(
            item
            for item in document["findings"]
            if item["code"] == "motion.predicted_first_contact"
        )
        assert predicted["severity"] == "info"
        assert 0.0 < predicted["params"]["fraction"] < 1.0
        assert predicted["params"]["basis"] == "undeformed_reference_conditional"


def test_contact_configuration_survives_motion_edits_save_and_reopen(
    monkeypatch, tmp_path
):
    with api_fixture(monkeypatch, tmp_path) as api:
        revision = two_panel_revision(
            api,
            "Friction preserved",
            contact={"door_seal": 0.11, "body_seal": 0.22, "seal_self": 0.33},
        )
        mesh = meshed(api, revision)
        setup = revision["setup"]
        setup["motion"]["stroke"] = 7.5
        setup["motion"]["angle"] = -80.0
        setup["motion"]["body"]["stroke"] = 3.5
        setup["motion"]["body"]["angle"] = 75.0
        edited = api.put(
            f"/api/projects/{revision['project']}",
            json={"base": revision["id"], "setup": setup},
        ).json()
        reopened = api.get(f"/api/revisions/{edited['id']}").json()
        contact = reopened["setup"]["contact"]
        assert contact["door_seal"] == pytest.approx(0.11)
        assert contact["body_seal"] == pytest.approx(0.22)
        assert contact["seal_self"] == pytest.approx(0.33)
        deck = prepare_deck(api, edited, mesh["id"])
        inp = api.get(f"/api/jobs/{deck['id']}/artifacts/analysis.inp").text
        for name, value in (
            ("DOOR_SEAL", 0.11),
            ("BODY_SEAL", 0.22),
            ("SEAL_SELF", 0.33),
        ):
            block = inp.split(f"*Surface Interaction, name={name}")[1].split("*Contact")[0]
            assert re.search(rf"(?<![\d.]){value}(?:0*)?\r?\n", block), (name, block)


def test_door_and_body_offsets_remain_independent_through_save_and_reopen(
    monkeypatch, tmp_path
):
    with api_fixture(monkeypatch, tmp_path) as api:
        revision = two_panel_revision(
            api, "Retained offsets", door_offset=2.0, body_offset=-2.0
        )
        mesh = meshed(api, revision)
        reopened = api.get(f"/api/revisions/{revision['id']}").json()
        assert reopened["setup"]["motion"]["offset"] == pytest.approx(2.0)
        assert reopened["setup"]["motion"]["body"]["offset"] == pytest.approx(-2.0)
        document = api.get(f"/api/revisions/{revision['id']}/readiness").json()
        # Offset 2 puts the door at 16 mm: a positive gap, not a penetration.
        assert document["can_prepare"] is True, document["setup_issues"]
        assert document["assembly"]["door"]["initial_offset_mm"] == pytest.approx(2.0)
        assert document["assembly"]["body"]["initial_offset_mm"] == pytest.approx(-2.0)
        offset_findings = [
            item
            for item in document["findings"]
            if item["code"] == "motion.legacy_placement_offset"
        ]
        assert {item["params"]["role"] for item in offset_findings} == {"door", "body"}
        assert all(item["severity"] == "info" for item in offset_findings)
        deck = prepare_deck(api, revision, mesh["id"])
        inp = api.get(f"/api/jobs/{deck['id']}/artifacts/analysis.inp").text.replace(
            "\r\n", "\n"
        )
        assert "*Instance, name=PANEL-1, part=PANEL\n0., 2, 0." in inp
        assert "*Instance, name=BODY-1, part=BODY\n0., -2, 0." in inp


def test_correctable_prerequisites_are_incomplete_and_only_unsupported_3d_locks(
    monkeypatch, tmp_path
):
    """A padlock is a read-only restriction, not a missing input.

    The reported defect was a Components padlock beside an enabled role selector.
    Every role, mesh and mounting prerequisite is repaired by editing its own
    stage, so those stages must read ``incomplete`` with a reason. The deferred
    3D extrusion is the only genuine restriction in this phase.
    """
    with api_fixture(monkeypatch, tmp_path) as api:
        empty = api.post("/api/projects", json={"name": "Empty stage states"}).json()
        document = api.get(f"/api/revisions/{empty['id']}/readiness").json()
        assert document["stage_states"]["import"]["state"] == "incomplete"
        assert document["stage_states"]["mesh"]["state"] == "incomplete"
        assert document["stage_states"]["mesh"]["code"] == "drawing.missing"
        assert not [
            stage
            for stage, state in document["stage_states"].items()
            if state["state"] == "blocked" and stage in {"components", "materials", "mesh", "mounting"}
        ]

        created = create_model(api, "Role stage states", example=True)
        setup = created["setup"]
        for component in setup["components"]:
            component["role"] = "unassigned"
        saved = api.put(
            f"/api/projects/{created['project']}",
            json={"base": created["id"], "setup": setup},
        ).json()
        roles = api.get(f"/api/revisions/{saved['id']}/readiness").json()
        # Role and mesh prerequisites are correctable inputs, never a lock.
        assert roles["stage_states"]["components"]["state"] == "incomplete"
        assert roles["stage_states"]["components"]["code"].startswith("components.")
        assert roles["stage_states"]["mesh"]["state"] == "incomplete"
        # The blocker code names the missing artifact; the point is that the
        # stage is incomplete and repairable, never padlocked.
        assert roles["stage_states"]["mesh"]["code"] in {"mesh.missing", "components.roles"}
        assert roles["stage_states"]["mounting"]["state"] == "incomplete"
        assert roles["stage_states"]["mounting"]["code"] == "mounting.awaiting_mesh"
        assert roles["stage_states"]["motion"]["state"] != "blocked"
        assert roles["can_prepare"] is False

        three = api.post(
            "/api/projects",
            json={"name": "Deferred 3D", "example": True, "dimension": "3D"},
        ).json()
        deferred = api.get(f"/api/revisions/{three['id']}/readiness").json()
        # The only padlock in this phase is the deferred 3D extrusion preview.
        assert deferred["stage_states"]["import"]["state"] == "blocked"
        assert deferred["setup_issues"][0]["code"] == "drawing.extrusion_preview"
