import os

import pytest

from integrations import dwg
from integrations.dwg.profile import profile_paths, render


def ring_and_panels():
    xy = [(0, 0), (4, 0), (4, 4), (0, 4), (1, 1), (3, 1), (3, 3), (1, 3)]
    instances = [{
        "name": "WS-1", "nodes": [[i, *pt] for i, pt in enumerate(xy, 1)],
        "elements": [{"type": "CPS4R", "connectivity": face} for face in
                     [[1, 2, 6, 5], [2, 3, 7, 6], [3, 4, 8, 7], [4, 1, 5, 8]]],
    }]
    displacements = {"WS-1": [[i, 0, 0.25] for i in range(8, 0, -1)]}
    for name, y, dy in [("BODY-1", -2, 1), ("PANEL-1", 7, -1.5)]:
        instances.append({"name": name, "nodes": [[1, 0, y], [2, 4, y]],
                          "elements": [{"type": "R2D2", "connectivity": [2, 1]}]})
        displacements[name] = [[2, 0, dy], [1, 0, dy]]
    return {"instances": instances}, {"displacements": displacements}


@pytest.mark.skipif(os.name != "nt", reason="shipped ACadSharp helper targets Windows")
def test_native_dwg_roundtrip_display_scale_two_cavity_and_independent_instances(tmp_path):
    index, frame = ring_and_panels()
    path = tmp_path / "displayed.dwg"
    path.write_bytes(render(index, frame, 2))
    drawing = dwg.read(path)
    assert drawing["source"]["insUnits"] == 4
    assert drawing["source"]["version"] == "AC1027"
    entities = drawing["entities"]
    assert len(entities) == 4
    seal = [e for e in entities if "WS-1" in e["layer"]]
    assert all(e["closed"] and len(e["vertices"]) == 4 for e in seal)
    assert sorted(min(p["y"] for p in e["vertices"]) for e in seal) == [0.5, 1.5]
    panels = [e for e in entities if not e["closed"]]
    assert sorted([p["y"] for p in e["vertices"]] for e in panels) == [[0, 0], [4, 4]]


def test_unmeasured_profile_and_reference_fallback():
    index, frame = ring_and_panels()
    del frame["displacements"]["BODY-1"]
    paths = profile_paths(index, frame, 1)
    body = next(p for p in paths if "BODY-1" in p["layer"])
    assert body["layer"].endswith("INCOMPLETE-U")
    assert all(y == -2 for x, y in body["points"])
    with pytest.raises(dwg.DwgError, match="No measured"):
        profile_paths(index, {}, 1)
