from packages.engineering.mesh_quality import audit
from integrations.abaqus.diagnostics import failure_message


def test_quality_audit_keeps_ids_and_distinguishes_skew_from_size():
    mesh = {"nodes": [{"id": i+1, "xyz": p} for i,p in enumerate([(0,0),(2,0),(2,1),(0,1),(3,0),(5,0),(6,1),(5,1)])],
            "elements": [{"id": 10, "nodes": [1,2,3,4], "type": "CPS4R", "component": "seal", "entity": "rubber"},
                         {"id": 20, "nodes": [5,6,7,8], "type": "CPS4", "component": "seal", "entity": "metal"}]}
    report = audit(mesh)
    assert report["elements"] == 2 and report["flagged_count"] == 1
    assert report["review_elements"][0]["element"] == 20
    assert report["review_elements"][0]["region"] == "metal"
    assert not report["solver_success_guaranteed"]


def test_terminal_cutback_failure_is_not_replaced_by_distortion_warning():
    message = failure_message("***WARNING: EXCESSIVE DISTORTION AT 3 INTEGRATION POINTS\n***ERROR: TOO MANY ATTEMPTS MADE FOR THIS INCREMENT", 1)
    assert message.startswith("[solver.convergence]")
    assert "distortion" in message
