"""Batch exports derived from one immutable result generation and displayed frame."""

import csv
import io
import json
import math
import re
from xml.sax.saxutils import escape
from zipfile import ZipFile, ZIP_DEFLATED

import ezdxf

from integrations.dwg.profile import profile_paths


def table(rows):
    stream = io.StringIO(newline="")
    csv.writer(stream).writerows(rows)
    return stream.getvalue()


def chart(title, xlabel, ylabel, series):
    """SVG with engineering axes. Missing samples split the trace."""
    points = [(x, y) for _, rows in series for x, y in rows if x is not None and y is not None]
    if not points:
        return None
    xs, ys = zip(*points)
    x0, x1 = min(xs), max(xs)
    y0, y1 = min(0, min(ys)), max(0, max(ys))
    w, h = 640, 370 + 18 * len(series)

    def sx(x):
        return 75 + (x - x0) / (x1 - x0 or 1) * 530

    def sy(y):
        return 285 - (y - y0) / (y1 - y0 or 1) * 225

    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
        '<rect width="100%" height="100%" fill="white"/><g font-family="sans-serif" font-size="13">',
        f'<text x="75" y="24" font-size="17">{escape(title)}</text>',
        f'<text x="75" y="47">{escape(ylabel)}</text>',
        f'<text x="340" y="332" text-anchor="middle">{escape(xlabel)}</text>',
        '<path d="M75 60V285H605" fill="none" stroke="#334155"/>',
    ]
    for i in range(5):
        x = x0 + i / 4 * (x1 - x0)
        y = y0 + i / 4 * (y1 - y0)
        if i == 0 or x1 > x0:
            lines.append(f'<text x="{sx(x):.2f}" y="305" text-anchor="middle">{x:.4g}</text>')
        if i == 0 or y1 > y0:
            lines.append(f'<text x="68" y="{sy(y):.2f}" text-anchor="end">{y:.4g}</text>')
    for i, (label, rows) in enumerate(series):
        color = f"hsl({(205 + i * 131) % 360},65%,36%)"
        commands = []
        move = True
        for x, y in rows:
            if x is None or y is None:
                move = True
                continue
            commands.append(f"{'M' if move else 'L'}{sx(x):.3f} {sy(y):.3f}")
            if move:
                lines.append(f'<circle cx="{sx(x):.3f}" cy="{sy(y):.3f}" r="1.8" fill="{color}"/>')
            move = False
        lines.extend(
            [
                f'<path d="{" ".join(commands)}" fill="none" stroke="{color}" stroke-width="2"/>',
                f'<text x="75" y="{354 + 18 * i}" fill="{color}">{escape(label)}</text>',
            ]
        )
    return "".join(lines) + "</g></svg>"


def force_files(archive, index, selected):
    unit = index["force_unit"]
    all_history = index.get("panel_history") or {}
    for step in index.get("steps") or []:
        refs = [r for r in step.get("references", []) if r["instance"] in selected]
        if not refs:
            continue
        step_id = step["id"]
        series, measured = [], {}
        for ref in refs:
            name = ref["instance"]
            rows = [r for r in all_history.get(name, []) if r.get("step_id") == step_id]
            measured[name] = {r["time"]: r for r in rows}
            curve = [(r["displacement"], r["force"]) for r in rows]
            label = f"{ref['alias']} ({name})"
            series.append((label, curve))
            image = chart(step["name"], "Stroke (mm)", f"Reaction ({unit})", [(label, curve)])
            if image:
                archive.writestr(f"forces/{step_id}-{name}.svg", image)
        times = sorted(set().union(*(rows.keys() for rows in measured.values())))
        rows = [
            ["time_s", "stroke_mm", *(f"{n}_{unit}" for n in measured), f"selected_total_{unit}"]
        ]
        totals = []
        for t in times:
            samples = [by_time.get(t) for by_time in measured.values()]
            stroke = next(r["displacement"] for r in samples if r)
            values = [r["force"] if r else None for r in samples]
            total = sum(values) if None not in values else None
            rows.append([t, stroke, *values, total])
            totals.append((stroke, total))
        archive.writestr(f"forces/{step_id}.csv", table(rows))
        image = chart(
            step["name"], "Stroke (mm)", f"Reaction ({unit})", series + [("Selected total", totals)]
        )
        if image:
            archive.writestr(f"forces/{step_id}.svg", image)


def pressure_files(archive, index, frame, selected):
    data = (frame.get("door_pressure") or {}).get("profiles") or {}
    selected_doors = {c["instance"] for c in index["components"] if c["role"] == "door"} & selected
    for n, profile in enumerate((index.get("door_pressure") or {}).get("profiles", []), 1):
        name = profile["instance"]
        if name not in selected_doors or not profile.get("supported"):
            continue
        result = data.get(profile["id"], {})
        labels = result.get("labels") or []
        values = result.get("pressure_kpa") or []
        aligned = (
            dict(zip(labels, values))
            if result.get("instance") == name and len(labels) == len(set(labels)) == len(values)
            else {}
        )
        rows = [
            (station, aligned.get(node))
            for node, station in zip(profile["labels"], profile["stations_mm"])
        ]
        prefix = f"pressure/{name}-{n}"
        archive.writestr(
            prefix + ".csv",
            table(
                [
                    ["instance", "node", "station_mm", "CPRESS_kPa"],
                    *([name, node, *row] for node, row in zip(profile["labels"], rows)),
                ]
            ),
        )
        image = chart(
            f"{profile['alias']} · {frame['step']} · {frame['time']:.6g} s",
            "Profile distance (mm)",
            "CPRESS (kPa)",
            [(name, rows)],
        )
        if image:
            archive.writestr(prefix + ".svg", image)


def drawing(paths):
    doc = ezdxf.new()
    doc.units = ezdxf.units.MM
    for path in paths:
        layer = path["layer"]
        if layer not in doc.layers:
            doc.layers.new(layer)
        doc.modelspace().add_lwpolyline(
            path["points"], close=path["closed"], dxfattribs={"layer": layer}
        )
    stream = io.StringIO()
    doc.write(stream)
    return stream.getvalue()


def deformation_files(archive, index, frame, selected, scale):
    shapes, missing = {}, []
    magnitudes = []
    for inst in index["instances"]:
        name = inst["name"]
        if name not in selected:
            continue
        used = {n for e in inst["elements"] for n in e["connectivity"]}
        nodes = {r[0]: r[1:3] for r in inst["nodes"] if r[0] in used}
        shifts = {r[0]: r[1:3] for r in frame.get("displacements", {}).get(name, []) if len(r) >= 3}
        rows = [
            ["instance", "node", "X_mm", "Y_mm", "U1_mm", "U2_mm", "deformed_X_mm", "deformed_Y_mm"]
        ]
        xy, magnitude = {}, {}
        for label, (x, y) in nodes.items():
            u = shifts.get(label)
            if u is None:
                rows.append([name, label, x, y, None, None, None, None])
                continue
            xy[label] = (x + scale * u[0], y + scale * u[1])
            magnitude[label] = math.hypot(*u)
            rows.append([name, label, x, y, *u, x + u[0], y + u[1]])
        archive.writestr(f"deformation/{name}.csv", table(rows))
        if len(xy) != len(nodes) or not xy:
            missing.append(name)
            continue
        paths = profile_paths({"instances": [inst]}, frame, scale)
        archive.writestr(f"deformation/{name}.dxf", drawing(paths))
        magnitudes.extend(magnitude.values())
        shapes[name] = (inst["elements"], xy, magnitude)
    if not shapes:
        return missing
    peak = max(magnitudes)
    captions = {c["instance"]: c["alias"] for c in index["components"]}

    def image(names, title):
        xs, ys = zip(*(point for name in names for point in shapes[name][1].values()))
        min_x, min_y = min(xs), min(ys)
        width, height = max(xs) - min_x, max(ys) - min_y
        zoom = min(750 / (width or 1), 460 / (height or 1))
        lines = [
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 560">',
            '<rect width="840" height="560" fill="white"/>',
            f'<text x="25" y="26" font-family="sans-serif">{escape(title)} · {escape(frame["step"])} · {frame["time"]:.5g} s · ×{scale:g}</text>',
        ]
        for name in names:
            elements, xy, mag = shapes[name]
            for e in elements:
                labels = e["connectivity"]
                points = " ".join(
                    f"{40 + (xy[n][0] - min_x) * zoom:.3f},{510 - (xy[n][1] - min_y) * zoom:.3f}"
                    for n in labels
                )
                value = sum(mag[n] for n in labels) / len(labels)
                color = f"hsl({240 * (1 - value / (peak or 1)):.2f},72%,50%)"
                tag = "polyline" if e["type"] == "R2D2" else "polygon"
                fill = "none" if tag == "polyline" else color
                lines.append(
                    f'<{tag} points="{points}" fill="{fill}" stroke="{color}" stroke-width="1"/>'
                )
        lines.append(
            f'<text x="25" y="545" font-family="sans-serif">|U| (mm), element mean · blue 0 / red {peak:.5g} · XY (mm)</text></svg>'
        )
        return "".join(lines)

    for name in shapes:
        archive.writestr(f"deformation/{name}.svg", image([name], captions[name]))
    archive.writestr("deformation/assembly.svg", image(shapes, "Selected assembly"))
    return missing


def single_set_export_index(index):
    """Adapt retained single-set measurements in memory for the component exporter."""
    panels = {
        p["instance"]: p
        for p in (index.get("closing"), index.get("body"))
        if p and p.get("instance")
    }
    roles = {"WS-1": "seal", "PANEL-1": "door", "BODY-1": "body"}
    components = []
    for inst in index["instances"]:
        name = inst["name"]
        if name in roles:
            panel = panels.get(name, {})
            components.append({
                "instance": name,
                "role": roles[name],
                "component": panel.get("panel"),
                "alias": panel.get("panel_name") or name,
            })
    steps, histories = [], {}
    for step in index.get("steps") or []:
        name = step.get("instance")
        if name not in panels or step.get("id") not in ("bodyseating", "closing"):
            raise ValueError("This result does not identify the panel for each compression step.")
        ref = {
            "instance": name,
            "label": step.get("reference_label"),
            "alias": panels[name].get("panel_name") or name,
        }
        steps.append(dict(step, references=[ref]))
        histories[name] = [
            dict(row, step_id=step["id"])
            for row in index["history"]
            if (row.get("step_id") or row.get("step")) in (step["id"], step["name"])
        ]
    return dict(index, components=components, steps=steps, panel_history=histories)


def export(index, frame, selected, scale, provenance):
    if "components" not in index and index.get("mode") == "ABAQUS" and index.get("steps"):
        index = single_set_export_index(index)
    if not math.isfinite(scale) or scale < 0:
        raise ValueError("Invalid deformation scale.")
    known = {c["instance"] for c in index.get("components", [])}
    if any(not re.fullmatch(r"(?:WS|PANEL|BODY)-[1-9][0-9]*", name) for name in selected):
        raise ValueError("Invalid component instance.")
    if any(s.get("id") not in ("closing", "bodyseating") for s in index.get("steps", [])):
        raise ValueError("Unknown compression step.")
    if not selected or not selected <= known:
        raise ValueError("Select participating components from this result.")
    buffer = io.BytesIO()
    with ZipFile(buffer, "w", ZIP_DEFLATED) as archive:
        force_files(archive, index, selected)
        pressure_files(archive, index, frame, selected)
        missing = deformation_files(archive, index, frame, selected, scale)
        manifest = {
            k: index.get(k)
            for k in (
                "mode",
                "units",
                "thickness_mm",
                "reporting_width_mm",
                "force_basis",
                "force_unit",
                "steps",
                "availability",
            )
        }
        manifest.update(
            provenance,
            step=frame["step"],
            time_s=frame["time"],
            deformation_scale=scale,
            components=[c for c in index["components"] if c["instance"] in selected],
            missing_deformation=missing,
            pressure_location="door panel profile nodes",
            force_axis="signed reaction projected along prescribed step motion",
            deformation_csv="true XY, mm; SVG and DXF use deformation_scale",
        )
        archive.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2))
    return buffer.getvalue()
