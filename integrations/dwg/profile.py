"""Export the displayed XY section from a pinned result frame, in model millimetres."""

from collections import Counter, defaultdict
import json
import math
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

from . import DwgError, HELPER, TIMEOUT


def _paths(edges):
    """Trace continuous polylines, ending at real branches and closing rings."""
    adjacent = defaultdict(set)
    for a, b in edges:
        adjacent[a].add(b)
        adjacent[b].add(a)
    junctions = {node for node, near in adjacent.items() if len(near) != 2}

    def follow(start, neighbor):
        labels = [start]
        current = start
        while True:
            adjacent[current].remove(neighbor)
            adjacent[neighbor].remove(current)
            labels.append(neighbor)
            current = neighbor
            if current in junctions or not adjacent[current]:
                return labels
            neighbor = next(iter(adjacent[current]))

    for start in sorted(junctions):
        while adjacent[start]:
            yield follow(start, min(adjacent[start]))
    for start in sorted(adjacent):
        if adjacent[start]:
            yield follow(start, min(adjacent[start]))


def profile_paths(index, frame, scale):
    if not math.isfinite(scale) or scale < 0:
        raise DwgError("Invalid deformation scale.")
    paths = []
    measured = False
    for ordinal, instance in enumerate(index["instances"], start=1):
        name = instance["name"]
        nodes = {row[0]: row[1:3] for row in instance["nodes"]}
        shifts = {row[0]: row[1:3] for row in frame.get("displacements", {}).get(name, [])}
        sides = Counter()
        lines = set()
        for element in instance["elements"]:
            ring = element["connectivity"]
            if not all(label in nodes for label in ring):
                continue
            if element["type"] == "R2D2" and len(ring) == 2:
                lines.add(tuple(sorted(ring)))
            elif element["type"] in {"CPS3", "CPS4", "CPS4R"}:
                sides.update(tuple(sorted(pair)) for pair in zip(ring, ring[1:] + ring[:1]))
        lines.update(pair for pair, count in sides.items() if count == 1)
        layer = f"{ordinal}-" + re.sub("[^a-zA-Z0-9_-]", "_", name)[:90]
        for chain in _paths((a, b) for a, b in lines if a != b):
            closed = chain[0] == chain[-1]
            labels = chain[:-1] if closed else chain
            points = []
            missing = False
            for label in labels:
                x, y = nodes[label]
                u = shifts.get(label)
                if u is None:
                    # The viewport renders an unmeasured node at its initial position.
                    missing = True
                else:
                    x += scale * u[0]
                    y += scale * (u[1] if len(u) > 1 else 0)
                    measured = True
                if not all(map(math.isfinite, (x, y))):
                    raise DwgError("Non-finite profile coordinate.")
                points.append([x, y])
            paths.append({"layer": layer + ("-INCOMPLETE-U" if missing else ""),
                          "closed": closed, "points": points})
    if not measured or not paths:
        raise DwgError("No measured displacement on this frame's profile.")
    return paths


def render(index, frame, scale):
    paths = profile_paths(index, frame, scale)
    with TemporaryDirectory() as folder:
        target = Path(folder) / "profile.dwg"
        try:
            completed = subprocess.run([str(HELPER.with_name("dwg-profile.exe")), str(target)],
                                       input=json.dumps(paths, allow_nan=False).encode("ascii"),
                                       capture_output=True, timeout=TIMEOUT, check=False)
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise DwgError("The native DWG writer could not run.") from exc
        if completed.returncode or not target.is_file():
            raise DwgError("DWG export failed: " + completed.stderr.decode(errors="replace")[:300])
        return target.read_bytes()
