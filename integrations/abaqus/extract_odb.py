"""Run with 'abaqus python extract_odb.py' in the run directory. No application packages."""

import json
import math
from pathlib import Path

if __package__:
    from . import door_pressure
    from .interchange import (
        align_histories,
        canonical_step,
        finish,
        mises_from_components,
        reset_staging,
        result_header,
        save_frame,
    )
else:
    import door_pressure
    from interchange import (
        align_histories,
        canonical_step,
        finish,
        mises_from_components,
        reset_staging,
        result_header,
        save_frame,
    )


def _data(value):
    raw = value.dataDouble if str(value.precision) == "DOUBLE_PRECISION" else value.data
    return [float(x) for x in raw] if hasattr(raw, "__len__") else [float(raw)]


def _coordinates(values, dimension):
    xyz = [float(x) for x in values]
    if dimension == "2D" and len(xyz) == 2:
        xyz.append(0.0)  # Out-of-plane kinematics in this plane-stress template.
    if len(xyz) != 3:
        raise ValueError("Unrecognized nodal coordinate or displacement dimension.")
    return xyz


def _sample_key(value):
    """Identity of one field sample, used to align the Mises invariant with S."""
    section = getattr(value, "sectionPoint", None)
    return (
        value.instance.name if value.instance is not None else None,
        str(value.position),
        getattr(value, "elementLabel", None),
        getattr(value, "nodeLabel", None),
        getattr(value, "integrationPoint", None),
        section.number if section is not None else None,
    )


def _mises_invariant(field):
    """The ODB's own invariant when this Abaqus runtime provides it."""
    try:
        from abaqusConstants import MISES

        scalar = field.getScalarField(invariant=MISES)
    except Exception:
        return {}
    try:
        return {_sample_key(value): _data(value)[0] for value in scalar.values}
    except Exception:
        return {}


def _finite(values):
    """True only when every component is a finite number (measured zero counts)."""
    try:
        return bool(values) and all(math.isfinite(float(value)) for value in values)
    except (TypeError, ValueError):
        return False


def _fields(frame, requested, dimension, problems=None):
    displacement, fields, seen = {}, {}, set()
    produced = set()
    problems = problems if problems is not None else {}
    for name in frame.fieldOutputs.keys():
        key = name.split()[0]
        if key not in requested:
            continue
        try:
            field = frame.fieldOutputs[name]
            raw = {
                "components": list(field.componentLabels),
                "type": str(field.type),
                "averaging": "as_stored",
                "values": [],
            }
        except Exception as error:  # noqa: BLE001 - one channel must not hide others
            problems[key] = f"unreadable field: {type(error).__name__}: {error}"
            continue
        try:
            invariant = _mises_invariant(field) if key == "S" else {}
            values = list(field.values)
        except Exception as error:  # noqa: BLE001 - optional channel is independent
            problems[key] = f"unreadable field values: {type(error).__name__}: {error}"
            continue
        mises_values = []
        for value in values:
            try:
                instance = value.instance
                if instance is None:
                    continue
                position = str(value.position)
                data = _data(value)
                if not _finite(data):
                    # A non-finite record is not a measurement; leave it out and
                    # let the channel stay unavailable instead of plotting NaN.
                    problems[key] = "non_finite_sample"
                    continue
                if key == "U" and position == "NODAL":
                    displacement.setdefault(instance.name, []).append(
                        [value.nodeLabel, *_coordinates(data, dimension)]
                    )
                    produced.add(key)
                else:
                    entry = {"instance": instance.name, "position": position, "data": data}
                    if position in ("NODAL", "ELEMENT_NODAL"):
                        entry["node"] = value.nodeLabel
                    if position != "NODAL":
                        entry["element"] = value.elementLabel
                    if position == "INTEGRATION_POINT":
                        entry["integration_point"] = value.integrationPoint
                    section = getattr(value, "sectionPoint", None)
                    if section is not None:
                        entry["section_point"] = section.number
                    orientation = (
                        value.localCoordSystemDouble
                        if str(value.precision) == "DOUBLE_PRECISION"
                        else value.localCoordSystem
                    )
                    if orientation is not None:
                        entry["local_axes"] = [[float(x) for x in axis] for axis in orientation]
                    raw["values"].append(entry)
                    produced.add(key)
                    if key == "S":
                        # Prefer the solver's own invariant; fall back to a
                        # component-label-aware plane/3D calculation. The sample
                        # identity (instance, element, IP, section point) is kept.
                        mises = invariant.get(_sample_key(value))
                        if mises is None:
                            mises = mises_from_components(field.componentLabels, data)
                        if mises is not None and math.isfinite(float(mises)):
                            sample = {
                                "instance": instance.name,
                                "position": position,
                                "data": [float(mises)],
                            }
                            if position in ("NODAL", "ELEMENT_NODAL"):
                                sample["node"] = value.nodeLabel
                            if position != "NODAL":
                                sample["element"] = value.elementLabel
                            if position == "INTEGRATION_POINT":
                                sample["integration_point"] = value.integrationPoint
                            if section is not None:
                                sample["section_point"] = section.number
                            mises_values.append(sample)
            except Exception as error:  # noqa: BLE001 - skip one bad sample only
                problems[key] = f"unreadable sample: {type(error).__name__}: {error}"
                continue
        if raw["values"]:
            fields[name] = raw
        if mises_values:
            fields["Mises"] = {
                "components": ["Mises"],
                "type": "SCALAR",
                "averaging": "as_stored",
                "values": mises_values,
            }
    seen.update(produced)
    return displacement, fields, seen


def _field_keys(fields, variables):
    wanted = {name.upper() for name in variables}
    return [name for name in fields if name.split()[0].upper() in wanted]


def _contact_samples(fields, name, scalar=False, transform=False):
    """instance -> node label -> list of observations, NODAL only.

    ``CPRESS`` is a stored scalar; the ODB exposes it through a one-element data
    array, so it is unwrapped here. ``CNORMF`` keeps its signed components. A
    vector stored in a local coordinate system is rotated into the assembly
    frame before it reaches the arrow direction.
    """
    samples = {}
    for value in fields[name].get("values") or []:
        if value.get("position") != "NODAL":
            continue
        instance = value.get("instance")
        label = value.get("node")
        if instance is None or label is None:
            continue
        data = value.get("data") or []
        axes = value.get("local_axes")
        if transform and axes and data:
            rows = [[float(item) for item in row] for row in axes]
            width = min(len(data), len(rows))
            columns = min(len(data), len(rows[0]) if rows else 0)
            if width and columns:
                data = [
                    sum(float(data[row]) * rows[row][column] for row in range(width))
                    for column in range(columns)
                ]
        observation = data[0] if scalar and data else data
        samples.setdefault(instance, {}).setdefault(label, []).append(observation)
    return samples


def _coverage(samples):
    return {name: sum(len(nodes) for nodes in by_instance.values()) for name, by_instance in samples.items()}


def _select_domain(keys, samples):
    """Pick one contact domain deterministically and report the alternatives.

    A general-contact aggregate (``General_Contact_Faces``) is the total on the
    mapped door and is preferred when it carries samples. Named-pair keys are
    never combined with it: a different contact domain is a different identity.
    """
    if not keys:
        return None
    coverage = _coverage({name: samples[name] for name in keys})
    preferred = next((name for name in keys if "General_Contact_Faces" in name), None)
    if preferred is not None and coverage.get(preferred):
        return preferred
    return max(keys, key=lambda name: (coverage.get(name, 0), name))


def _door_frame(fields, displacement, door):
    if not door or not door.get("enabled"):
        return None
    profiles = door.get("profiles") or []
    pressure_keys = _field_keys(fields, ("CPRESS",))
    force_keys = _field_keys(fields, ("CNORMF", "CFORCE"))
    pressure_samples = {
        name: _contact_samples(fields, name, scalar=True) for name in pressure_keys
    }
    force_samples = {
        name: _contact_samples(fields, name, transform=True) for name in force_keys
    }
    pressure_domain = _select_domain(pressure_keys, pressure_samples)
    force_domain = _select_domain(force_keys, force_samples)
    pressure_coverage = _coverage(pressure_samples)
    force_coverage = _coverage(force_samples)
    frame = {
        "profiles": {},
        "pressure_domain": pressure_domain,
        "force_domain": force_domain,
        "domains": {
            "pressure": sorted(pressure_keys),
            "force": sorted(force_keys),
        },
        "coverage": {
            "pressure": pressure_coverage,
            "force": force_coverage,
        },
        "unavailable": [],
    }
    if not pressure_keys:
        frame["unavailable"].append("pressure_field_missing")
    if not force_keys:
        frame["unavailable"].append("force_field_missing")
    for profile in profiles:
        identifier = profile.get("id")
        if not profile.get("supported"):
            frame["profiles"][identifier] = {
                "supported": False,
                "reason": profile.get("reason"),
            }
            continue
        instance = profile["instance"]
        pressure = (pressure_samples.get(pressure_domain) or {}).get(instance, {})
        force = (force_samples.get(force_domain) or {}).get(instance, {})
        aligned = door_pressure.align_profile(
            profile,
            pressure,
            force,
            bool(displacement.get(instance)),
        )
        aligned["supported"] = True
        if not pressure_keys:
            aligned["availability"]["pressure"] = "pressure_field_missing"
        elif not pressure:
            aligned["availability"]["pressure"] = "pressure_not_reported_for_instance"
        if not force_keys:
            aligned["availability"]["force"] = "force_field_missing"
        elif not force:
            aligned["availability"]["force"] = "force_not_reported_for_instance"
        frame["profiles"][identifier] = aligned
    return frame


def _history(step, metadata, start_time, reference=None):
    """History from the reference point that owns this step.

    Legacy metadata has only ``panel_reference``/``closing``; two-step metadata
    names a body reference in step 1 and the door reference in step 2. Each
    step carries its own projection direction, so the body's upward seating is
    never projected onto the door's downward closing axis.
    """
    steps = metadata.get("steps") or []
    step_id = canonical_step(step.name)
    motion = next(
        (
            entry
            for entry in steps
            if canonical_step(entry.get("name")) == step_id
            or canonical_step(entry.get("id")) == step_id
        ),
        None,
    )
    if steps and motion is None:
        # Never project an unknown step onto the door reference: that would
        # label body seating as a door response.
        return []
    ref = reference or (
        {"instance": motion["instance"], "label": motion["reference_label"]}
        if motion and "reference_label" in motion
        else metadata["panel_reference"]
    )
    motion = motion or metadata.get("closing")
    display = motion.get("name") if motion and motion.get("name") else step.name
    region = "Node {}.{}".format(ref["instance"], ref["label"]).upper()
    for name in step.historyRegions.keys():
        if name.upper() != region:
            continue
        outputs = step.historyRegions[name].historyOutputs
        series = {
            key: outputs[key].data for key in ("U1", "U2", "RF1", "RF2") if key in outputs
        }
        if series:
            return align_histories(
                series,
                metadata,
                start_time,
                step=display,
                step_id=step_id,
                motion=motion,
            )
    return []


def section_y_extrema(labels, coords, shifts):
    if not labels or any(n not in coords or n not in shifts for n in labels):
        return None, None
    ys = [coords[n][1] + shifts[n][1] for n in labels]
    return min(ys), max(ys)


def welt_measurements(welt, coords, displacement):
    """Measurements on original material slices; preserve absent ODB samples."""
    shifts = {row[0]: row[1:] for row in displacement.get("WS-1", [])}
    rows = []
    for i, (s, guide, target) in enumerate(zip(welt["stations"], welt["guide"], welt["target"])):
        labels = [node + i * welt["stride"] for node in welt["section_nodes"]]
        low_y, peak_y = section_y_extrema(labels, coords, shifts)
        span = peak_y - low_y if peak_y is not None else None
        xyz = [coords[guide][k] + shifts[guide][k] for k in range(3)] if guide in shifts and guide in coords else [None] * 3
        error = math.dist(xyz, target) if xyz[0] is not None else None
        rows.append([s, *target, *xyz, error, span, peak_y])
    return rows


def otr_measurements(otr, coords, displacement):
    """Project each deformed material section onto its nominal local panel frame."""
    shifts = {row[0]: row[1:] for row in displacement.get("WS-1", [])}
    tilt = math.radians(otr["base_tilt"])
    side = 1 if otr["wall_offset"] >= 0 else -1
    beta = math.radians(otr["wall_angle"])
    wall_u, wall_v = -side * math.cos(beta), math.sin(beta)
    rows = []
    for i, s in enumerate(otr["stations"]):
        labels = [n + i * otr["stride"] for n in otr["section_nodes"]]
        if i >= len(otr["target"]) or any(n not in shifts or n not in coords for n in labels):
            rows.append([s, None, None])
            continue
        target = otr["target"][i]
        theta = otr["section_angles"][i]
        heights, gaps = [], []
        for n in labels:
            x,y,z = (a+b-c for a,b,c in zip(coords[n], shifts[n], target))
            transverse_y = y*math.cos(theta) + z*math.sin(theta)
            u = x*math.cos(tilt) + transverse_y*math.sin(tilt) - otr["wall_offset"]
            v = -x*math.sin(tilt) + transverse_y*math.cos(tilt)
            heights.append(v)
            if 0 <= u*wall_u + v*wall_v <= otr["wall_height"]:
                gaps.append(side * (wall_u*v - wall_v*u))
        rows.append([s, max(heights), min(gaps) if gaps else None])
    return rows


def instance_topology(odb, metadata):
    instances = []
    for name in odb.rootAssembly.instances.keys():
        inst = odb.rootAssembly.instances[name]
        regions = metadata["regions"].get(name, {})
        instances.append(
            {
                "name": name,
                "nodes": [
                    [n.label, *_coordinates(n.coordinates, metadata["dimension"])]
                    for n in inst.nodes
                ],
                "elements": [
                    {
                        "label": e.label,
                        "type": e.type,
                        "connectivity": list(e.connectivity),
                        "region": regions.get(str(e.label)),
                    }
                    for e in inst.elements
                ],
            }
        )
    return instances


def extract(odb, metadata, directory):
    instances = instance_topology(odb, metadata)
    result = result_header(metadata, "ABAQUS", instances)
    welt = metadata.get("welt")
    otr = metadata.get("otr")
    if otr:
        coords = {n[0]: n[1:] for inst in instances if inst["name"] == "WS-1" for n in inst["nodes"]}
        result["otr"] = {k:v for k,v in otr.items() if k not in ("section_nodes", "section_angles", "stride")}
        result["otr"]["measurements"] = []
        result.update(history_description="Original material stations projected onto the nominal OTR floor and wall.",
                      history_components=[], reporting_width_mm=None)
    if welt:
        result["welt"] = {k: welt[k] for k in ("length", "radius", "tangent_angle", "reference_height", "target")}
        result["welt"]["measurements"] = []
        coords = {node[0]: node[1:] for inst in instances if inst["name"] == "WS-1" for node in inst["nodes"]}
        result["welt"]["reference_peak_y"] = max(xyz[1] for xyz in coords.values())
        result.update(history_description="Measured guide positions, section spans and peak global Y by material station.",
                      history_components=[], reporting_width_mm=None)
    reset_staging(directory)
    # The door profile axis is derived once from the ODB's own assembled R2D2
    # connectivity, so translating or rotating the door and changing frames or
    # zoom cannot move a station. No profile is invented for an absent instance.
    door = dict(metadata.get("door_pressure") or {"enabled": False})
    if door.get("enabled"):
        door["profiles"] = door_pressure.profile_definitions(
            instances, door.get("instances") or []
        )
        door["field_location"] = "NODAL"
        door["fields"] = {"pressure": [], "force": []}
    result["door_pressure"] = door
    # Normalize every step identity to the one canonical form used by frames,
    # histories, the plot selector and CSV rows. Older metadata may carry an
    # identifier produced by an earlier canonicalization.
    for entry in result.get("steps") or []:
        entry["id"] = canonical_step(entry.get("name"))
    requested = set(metadata["requested"])
    if "CSTRESS" in requested:
        requested.remove("CSTRESS")
        requested.update(("CPRESS", "CSHEAR1"))
    if door.get("enabled"):
        # The graph and the arrow anchor need exactly these three fields. U is
        # added by the deck writer when the wider U field was deselected.
        requested.update(("CPRESS", "CNORMF", "U"))
    if "U" not in requested:
        result["unavailable"].append("U (not requested)")
    seen = set()
    contact_fields = {"pressure": set(), "force": set()}
    profile_max = {
        profile.get("id"): 0.0
        for profile in (door.get("profiles") or [])
        if profile.get("supported")
    }
    frame_ordinal = 0
    skipped = []
    planned_steps = [
        canonical_step(entry.get("name")) for entry in (metadata.get("steps") or [])
    ]
    present_steps = set()
    for step_ordinal, name in enumerate(odb.steps.keys()):
        step = odb.steps[name]
        step_id = canonical_step(name)
        matched = next(
            (
                entry
                for entry in metadata.get("steps") or []
                if canonical_step(entry.get("name")) == step_id
                or canonical_step(entry.get("id")) == step_id
            ),
            None,
        )
        # Display/provenance uses the configured name; the ODB's own label is
        # retained separately where Abaqus has stripped its whitespace.
        display_name = matched.get("name") if matched else name
        for step_frame_ordinal, frame in enumerate(step.frames):
            # Every visited record keeps its ordinal, even when it cannot be
            # read, so a skipped trailing record never renumbers the readable
            # ones and a duplicate recovery frame keeps its own identity.
            ordinal = frame_ordinal
            frame_ordinal += 1
            increment = getattr(frame, "incrementNumber", None)
            native_id = getattr(frame, "frameId", None)
            problems = {}
            try:
                displacement, fields, available = _fields(
                    frame, requested, metadata["dimension"], problems
                )
            except Exception as error:  # noqa: BLE001 - reported, never hidden
                skipped.append(
                    {
                        "step": display_name,
                        "step_id": step_id,
                        "step_ordinal": step_ordinal,
                        "step_frame_ordinal": step_frame_ordinal,
                        "frame_ordinal": ordinal,
                        "native_frame_id": native_id,
                        "increment": increment,
                        "reason": f"{type(error).__name__}: {error}",
                    }
                )
                continue
            local_time = float(frame.frameValue)
            total_time = step.totalTime + local_time
            # A frame header alone is not a result. At least one supported,
            # identifiable finite measurement is required before a record becomes
            # a playable frame; a measured all-zero field still counts. The
            # dropped record keeps its native identity for diagnostics, and the
            # previous usable frame remains the last result.
            if not displacement and not fields:
                skipped.append(
                    {
                        "step": display_name,
                        "step_id": step_id,
                        "step_ordinal": step_ordinal,
                        "step_frame_ordinal": step_frame_ordinal,
                        "frame_ordinal": ordinal,
                        "native_frame_id": native_id,
                        "increment": increment,
                        "local_time": local_time,
                        "total_time": total_time,
                        "reason": "no supported finite field measurement",
                    }
                )
                continue
            payload = {
                "time": total_time,
                "step": display_name,
                "step_id": step_id,
                "odb_step": name,
                "step_ordinal": step_ordinal,
                "step_frame_ordinal": step_frame_ordinal,
                "frame_ordinal": ordinal,
                "native_frame_id": native_id,
                "increment": increment,
                "local_time": local_time,
                "total_time": total_time,
                "displacements": displacement,
                "fields": fields,
                # Optional fields absent from this frame stay identifiable
                # instead of being interpolated from a neighbour. The reason is
                # per variable: an unreadable CPRESS must not hide a good U/S.
                "unavailable": sorted(requested - available),
                "unavailable_reasons": {
                    key: problems.get(key, "field_not_reported")
                    for key in sorted(requested - available)
                },
            }
            if otr:
                result["otr"]["measurements"].append({"step":display_name, "time":total_time,
                    "rows":otr_measurements(otr, coords, displacement)})
            if welt:
                rows = welt_measurements(welt, coords, displacement)
                result["welt"]["measurements"].append({"time": total_time, "rows": rows})
            present_steps.add(step_id)
            if door.get("enabled"):
                payload["door_pressure"] = _door_frame(fields, displacement, door)
                for category, variables in (
                    ("pressure", ("CPRESS",)),
                    ("force", ("CNORMF", "CFORCE")),
                ):
                    contact_fields[category].update(_field_keys(fields, variables))
                for identifier, aligned in payload["door_pressure"]["profiles"].items():
                    for value in aligned.get("pressure_kpa") or []:
                        if value is not None:
                            profile_max[identifier] = max(
                                profile_max.get(identifier, 0.0), abs(float(value))
                            )
            save_frame(
                directory,
                result,
                payload,
            )
            seen.update(available)
        try:
            references = matched.get("references") if matched else None
            if references:
                per_panel = {}
                for ref in references:
                    rows = _history(step, metadata, step.totalTime, ref)
                    result.setdefault("panel_history", {}).setdefault(ref["instance"], []).extend(rows)
                    if not rows:
                        result["unavailable"].append(f"{display_name}: {ref['instance']} reference history")
                    per_panel[ref["instance"]] = {row["time"]: row for row in rows}
                # Only synchronized measured samples contribute to an assembly total.
                common = set.intersection(*(set(rows) for rows in per_panel.values()))
                for time in sorted(common):
                    rows = [series[time] for series in per_panel.values()]
                    total = dict(rows[0])
                    for key in ("force", "total_force_N", "rf1", "rf2"):
                        values = [row[key] for row in rows]
                        total[key] = sum(values) if None not in values else None
                    result["history"].append(total)
            elif not (welt or otr):
                result["history"].extend(_history(step, metadata, step.totalTime))
        except Exception as error:  # noqa: BLE001 - a missing history keeps its reason
            skipped.append(
                {
                    "step": display_name,
                    "step_id": step_id,
                    "step_ordinal": step_ordinal,
                    "reason": f"history: {type(error).__name__}: {error}",
                }
            )
    if door.get("enabled"):
        door["fields"] = {
            "pressure": sorted(contact_fields["pressure"]),
            "force": sorted(contact_fields["force"]),
        }
        for profile in door.get("profiles") or []:
            if profile.get("supported"):
                profile["maximum_pressure_kpa"] = profile_max.get(profile.get("id"), 0.0)
    result["unavailable"].extend(sorted(requested - seen))
    if not (welt or otr) and not result["history"]:
        result["unavailable"].append("Panel U2/RF2 history on a common time interval")
    result["skipped_frames"] = skipped
    result["gaps"] = [
        {
            "kind": "unreadable_frame",
            "frame_ordinal": entry.get("frame_ordinal"),
            "reason": entry.get("reason"),
        }
        for entry in skipped
        if "frame_ordinal" in entry
    ]
    # Completeness is only claimed from positive evidence: a successful solver,
    # no unreadable records and every planned step present. A planned step that
    # never ran (for example Closing after a Body seating failure) makes the
    # generation partial; it is never inferred from duration or interval.
    outcome = metadata.get("solver_outcome") or "Succeeded"
    complete = (
        outcome == "Succeeded"
        and not skipped
        and bool(result["frames"])
        and all(step in present_steps for step in planned_steps)
    )
    result["solver_outcome"] = outcome
    result["failure_reason"] = metadata.get("failure_reason") or ""
    finish(
        directory,
        result,
        availability="complete" if complete else "partial",
        # A successful solve can legitimately expose measured history with no
        # usable field frame; that history-only generation is still publishable.
        require_frames=outcome == "Succeeded" and not result["history"],
    )


def main():
    from odbAccess import openOdb

    with Path("result-metadata.json").open(encoding="utf-8") as f:
        metadata = json.load(f)
    if metadata.get("version") != 1:
        raise ValueError("Unsupported extractor metadata version.")
    # Terminal solver facts are attempt-scoped and never rewrite the submitted
    # metadata artifact.
    context_path = Path("extraction-context.json")
    if context_path.is_file():
        with context_path.open(encoding="utf-8") as f:
            context = json.load(f)
        for key in ("solver_outcome", "failure_reason"):
            if context.get(key):
                metadata[key] = context[key]
    odb = openOdb(path="analysis.odb", readOnly=True)
    try:
        extract(odb, metadata, Path.cwd())
    finally:
        odb.close()


if __name__ == "__main__":
    main()
