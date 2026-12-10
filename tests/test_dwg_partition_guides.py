import pytest

from packages.engineering.dwg import import_inventory
from packages.engineering.partition import arrange


def test_crossing_dwg_line_is_opt_in_and_survives_as_a_partition_guide():
    def line(handle, start, end):
        return {"type": "LINE", "layer": "0", "handle": handle,
                "start": [*start, 0], "end": [*end, 0]}

    square = [(0, 0), (8, 0), (8, 5), (0, 5), (0, 0)]
    inventory = {"source": {"insUnits": 4}, "entities": [
        *(line(str(i), a, b) for i, (a, b) in enumerate(zip(square, square[1:]))),
        line("upper", (-2, 9), (10, 9)), line("lower", (-2, -4), (10, -4)),
        line("guide", (-1, 2), (9, 2))]}
    with pytest.raises(ValueError, match="cross or overlap"):
        import_inventory(inventory, "plain")
    model, report = import_inventory(inventory, "guided", detect_guides=True)
    assert len(model.components) == 3
    [face] = model.faces
    [guide] = report["partition_guides"]
    assert guide["handle"] == "guide" and guide["faces"] == [face.id]
    next(c for c in model.components if c.id == face.component).role = "seal"
    plan = arrange(model, face.id, [guide["stroke"]], seed="test")
    assert plan["status"] == "valid"
    assert sorted(plan["areas"]) == pytest.approx([16, 24])
