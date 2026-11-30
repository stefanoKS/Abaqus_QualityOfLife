"""Reverse FE-to-CAD fidelity must use the true nearest source segment."""

import pytest

from packages.engineering import fidelity, generate_mesh, synthetic, two_panel_section
from packages.engineering.geometry import Builder


@pytest.mark.parametrize("offset", [0.001, 0.05])
def test_reverse_distance_uses_nearest_segment(offset):
    cad = [(0, 0), (4, 4), (0, 4)]
    fe_ring = [(0, 0), (4, 4), (2, 4 - offset), (0, 4)]

    assert fidelity._reverse_deviation(cad + cad[:1], fe_ring + fe_ring[:1]) == pytest.approx(offset)


def thin_section(thickness, mid_height):
    project = synthetic()
    builder = Builder()
    corners = [(0, 0, 0), (1, 0, 0), (1, thickness, 0), (0, thickness, 0)]
    loop = [builder.edge(a, b, "seal") for a, b in zip(corners, corners[1:] + corners[:1])]
    builder.edge((0, 1, 0), (1, 1, 0), "panel")
    project.vertices, project.edges = builder.vertices, builder.edges
    project.faces = project.faces[:1]
    project.faces[0].loops = [loop]
    nodes = [{"id": i, "xyz": v.xyz} for i, v in enumerate(project.vertices, 1)]
    edge_nodes = {edge.id: [int(edge.start[1:]), int(edge.end[1:])] for edge in project.edges}
    midpoint = len(nodes) + 1
    nodes.append({"id": midpoint, "xyz": (0.5, mid_height, 0)})
    edge_nodes[loop[2]].insert(1, midpoint)
    return project, {"nodes": nodes, "edge_nodes": edge_nodes}, loop[2]


def test_opposite_wall_cannot_mask_an_error_on_the_assigned_edge():
    project, mesh, top = thin_section(0.035, 0.005)
    result = fidelity.measure(project, mesh)
    assert result["worst"] == pytest.approx(0.030)
    assert result["reverse_edges"]["outerWs"][top] == pytest.approx(0.030)


def test_subtolerance_wall_is_allowed_but_cannot_pinch_closed():
    project, mesh, _ = thin_section(0.010, 0.010)
    assert fidelity.measure(project, mesh)["worst"] == pytest.approx(0)
    mesh["nodes"][-1]["xyz"] = (0.5, 0, 0)
    with pytest.raises(fidelity.InvalidMeshContour, match="contour"):
        fidelity.measure(project, mesh)


def test_included_body_profile_is_measured_on_its_own_open_chain():
    project = two_panel_section()
    mesh = generate_mesh(project)
    chain = mesh["edge_nodes"]["body-profile"]
    midpoint = next(node for node in mesh["nodes"] if node["id"] == chain[len(chain) // 2])
    midpoint["xyz"][1] += 0.03
    assert fidelity.measure(project, mesh)["reverse"]["body"] == pytest.approx(0.03)
    project.analysis.mode = "door_only"
    assert "body" not in fidelity.measure(project, mesh)["reverse"]
