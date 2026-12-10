"""Geometric review evidence; passing these heuristics is not solver convergence."""
import math


def audit(mesh):
    nodes = {n["id"]: n["xyz"][:2] for n in mesh["nodes"]}
    flagged = []
    minimum = 180.0
    maximum = 0.0
    count = 0
    for element in mesh["elements"]:
        if element["type"] not in {"CPS3", "CPS4", "CPS4R"}:
            continue
        points = [nodes[n] for n in element["nodes"]]
        angles = []
        lengths = []
        for i, point in enumerate(points):
            a = [points[i - 1][k] - point[k] for k in (0, 1)]
            b = [points[(i + 1) % len(points)][k] - point[k] for k in (0, 1)]
            angles.append(math.degrees(math.atan2(abs(a[0]*b[1]-a[1]*b[0]), a[0]*b[0]+a[1]*b[1])))
            lengths.append(math.hypot(*b))
        low, high = min(angles), max(angles)
        ratio = max(lengths) / min(lengths) if min(lengths) else None
        minimum, maximum = min(minimum, low), max(maximum, high)
        count += 1
        # Review thresholds, not rejection limits or Abaqus CHECK equivalence.
        if low < (20 if len(points) == 3 else 45) or high > (140 if len(points) == 3 else 135):
            flagged.append(dict(element=element["id"], component=element["component"],
                                region=element["entity"], min_angle_deg=low,
                                max_angle_deg=high, edge_length_ratio=ratio))
    return dict(basis="initial_corner_angles", elements=count, flagged_count=len(flagged),
                min_angle_deg=minimum if count else None, max_angle_deg=maximum if count else None,
                review_elements=sorted(flagged, key=lambda e:e["min_angle_deg"])[:100],
                truncated=len(flagged)>100, solver_success_guaranteed=False)
