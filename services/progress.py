"""One server-side simulated-progress summary for every submitted run.

The percentage is a fraction of the *submitted* two-step (or one-step) analysis
time, never an increment count or a wall-clock estimate. Its inputs are three
independent, durable facts:

* the ordered step plan captured from the immutable ``result-metadata.json`` at
  submission (step id, role, display name and duration);
* the last accepted Abaqus/Standard status-file sample (1-based step ordinal,
  increment, step time) recorded by the worker;
* the terminal solver, extraction and portable-publication states.

The module is deliberately free of store/API imports so the worker, the API and
the tests all compute the same number.
"""

from __future__ import annotations

import json
import math

# 99% is the ceiling while any extraction, validation or file publication is
# still outstanding. 100% is reserved for a run whose result can be opened.
EXTRACTION_CEILING = 99


def normalise_plan(steps):
    """Validate the ordered step metadata into a stable plan list.

    An unusable duration stays ``None`` but the step is kept: an engineer still
    needs to see which step is running even when the deck did not record a
    supported time period.
    """
    if not isinstance(steps, (list, tuple)):
        return []
    plan = []
    for index, step in enumerate(steps):
        if not isinstance(step, dict):
            continue
        role = step.get("role")
        name = step.get("name")
        if not isinstance(name, str) or not name:
            name = f"Step {index + 1}"
        duration = step.get("duration_s", step.get("duration"))
        if isinstance(duration, bool) or not isinstance(duration, (int, float)):
            duration = None
        elif not math.isfinite(float(duration)) or float(duration) < 0:
            duration = None
        else:
            duration = float(duration)
        plan.append(
            {
                "id": str(step.get("id") or step.get("name") or f"step-{index + 1}"),
                "role": role if role in ("body", "door") else None,
                "name": name,
                "duration": duration,
            }
        )
    return plan


def plan_from_metadata(directory):
    """Read the submitted ``result-metadata.json`` step order, or ``[]``."""
    from pathlib import Path

    path = Path(directory) / "result-metadata.json"
    try:
        metadata = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    return normalise_plan(metadata.get("steps"))


def plan_from_setup(setup):
    """Legacy fallback for a run queued before plans were persisted."""
    try:
        if setup.get("formulation") == "otr_followability":
            return normalise_plan([{"name": name, "duration_s": 1.0} for name in ("Seating", "Followability")])
        if setup.get("formulation") == "welt_followability":
            return normalise_plan([{"name": "Followability", "duration_s": 1.0}])
        motion = setup.get("motion") or {}
        if (setup.get("analysis") or {}).get("mode") == "holding_force":
            return normalise_plan([
                {"name": "Insertion", "role": "door", "duration_s": motion.get("duration")},
                {"name": "Withdrawal", "role": "door", "duration_s": setup["analysis"]["holding"]["withdrawal_duration"]},
            ])
        if (setup.get("analysis") or {}).get("mode") == "body_then_door":
            body = (motion.get("body") or {}).get("duration")
            door = motion.get("duration")
            return normalise_plan(
                [
                    {"name": "Body seating", "role": "body", "duration_s": body},
                    {"name": "Closing", "role": "door", "duration_s": door},
                ]
            )
        return normalise_plan(
            [{"name": "Closing", "role": "door", "duration_s": motion.get("duration")}]
        )
    except (AttributeError, TypeError):
        return []


def parse_plan(raw):
    if not raw:
        return []
    try:
        value = json.loads(raw) if isinstance(raw, str) else raw
    except (TypeError, ValueError):
        return []
    return normalise_plan(value)


def parse_state(raw):
    if not raw:
        return None
    try:
        value = json.loads(raw) if isinstance(raw, str) else raw
    except (TypeError, ValueError):
        return None
    return value if isinstance(value, dict) else None


def total_duration(plan):
    return sum(step["duration"] for step in plan if step.get("duration") is not None)


def _sample_value(sample, key):
    if not isinstance(sample, dict):
        return None
    value = sample.get(key)
    if isinstance(value, bool) or value is None:
        return None
    if key in ("step", "increment"):
        try:
            return int(value)
        except (TypeError, ValueError):
            return None
    try:
        value = float(str(value).replace("D", "E").replace("d", "e"))
    except (TypeError, ValueError):
        return None
    return value if math.isfinite(value) else None


def advance(state, plan, sample):
    """Fold one accepted status-file row into a coherent monotonic snapshot.

    A cutback or a split write can move ``step_time`` backwards or repeat an
    increment; the displayed elapsed time must not. The returned snapshot is
    ``None`` when the row cannot be attributed to the submitted plan.
    """
    plan = normalise_plan(plan)
    if not plan:
        return state
    step = _sample_value(sample, "step")
    increment = _sample_value(sample, "increment")
    step_time = _sample_value(sample, "step_time")
    if step is None or increment is None or step_time is None:
        return state
    if step < 1 or step > len(plan) or increment < 0 or step_time < 0:
        return state
    index = step - 1
    duration = plan[index].get("duration")
    total = total_duration(plan)
    prior = state if isinstance(state, dict) else {}
    # A repeated or stale row from an earlier step must not rewind the display.
    if prior.get("step_ordinal") is not None and step < int(prior["step_ordinal"]):
        return state
    if duration is not None:
        elapsed = sum(
            item["duration"] for item in plan[:index] if item.get("duration") is not None
        ) + min(max(step_time, 0.0), duration)
    else:
        # The current step has no supported duration: keep the last trustworthy
        # elapsed value rather than inventing one from an increment count.
        elapsed = prior.get("elapsed_s")
    if elapsed is None or total <= 0:
        percent = prior.get("percent")
    else:
        percent = int(max(0.0, min(float(EXTRACTION_CEILING), math.floor(99.0 * elapsed / total))))
    previous_elapsed = prior.get("elapsed_s")
    if previous_elapsed is not None and elapsed is not None:
        elapsed = max(float(previous_elapsed), float(elapsed))
        if total > 0:
            percent = int(
                max(0.0, min(float(EXTRACTION_CEILING), math.floor(99.0 * elapsed / total)))
            )
    previous_increment = prior.get("increment")
    if previous_increment is not None and increment < int(previous_increment):
        increment = int(previous_increment)
    return {
        "step_ordinal": step,
        "step_index": index,
        "increment": increment,
        "step_time": max(0.0, float(step_time)),
        "elapsed_s": None if elapsed is None else round(float(elapsed), 6),
        "total_s": round(float(total), 6) if total > 0 else None,
        "percent": percent,
        "at": prior.get("at"),
    }


def waiting(reason=""):
    return {
        "determinate": False,
        "percent": None,
        "waiting": True,
        "reason": reason,
    }


def summary(job, plan, state, now=None):
    """Compose the display summary from the persisted plan/sample and outcomes.

    ``job`` is the public run row (status, solver, extraction, publication,
    output_dir, result). It must already carry those terminal facts.
    """
    plan = normalise_plan(plan)
    state = state if isinstance(state, dict) else None
    total = total_duration(plan)
    status = job.get("status") or ""
    solver = job.get("solver") or ""
    extraction = job.get("extraction") or ""
    publication = job.get("publication")
    result = job.get("result") or {}
    available = bool(result.get("available"))
    stale = status == "Unknown / worker disconnected"
    publication_pending = False
    awaiting_extraction = False
    complete = False
    failed = False
    cancelled = False
    stage = "waiting"
    percent = None
    determinate = False
    waiting_for = ""

    snapshot = None
    if state and state.get("step_ordinal") is not None:
        snapshot = {
            "step_ordinal": int(state.get("step_ordinal") or 0),
            "increment": state.get("increment"),
            "step_time": state.get("step_time"),
            "elapsed_s": state.get("elapsed_s"),
        }
    active = snapshot["step_ordinal"] - 1 if snapshot else None
    completed = active if active is not None else 0

    file_based = bool(job.get("output_dir") or job.get("result_file"))

    if solver == "Queued" or status == "Queued":
        determinate = True
        percent = 0
        stage = "queued"
    elif solver == "Waiting for license":
        stage = "license"
        if state and state.get("percent") is not None:
            determinate = True
            percent = int(state["percent"])
        else:
            waiting_for = "license"
    elif solver == "Succeeded":
        if extraction in ("Queued", "Running"):
            determinate = True
            percent = EXTRACTION_CEILING
            stage = "extraction"
            awaiting_extraction = True
            if active is None and plan:
                active = len(plan) - 1
                completed = len(plan)
        elif extraction == "Succeeded" and available:
            partial = (result or {}).get("state") == "partial"
            if partial:
                # A validated partial result is openable but the analysis did not
                # complete; it must never read as a 100% successful run.
                determinate = True
                percent = EXTRACTION_CEILING
                stage = "partial"
                if active is None and plan:
                    active = len(plan) - 1
                    completed = len(plan)
            elif file_based and publication not in ("Saved", "Imported"):
                determinate = True
                percent = EXTRACTION_CEILING
                stage = "publication"
                publication_pending = True
                if active is None and plan:
                    active = len(plan) - 1
                    completed = len(plan)
            else:
                determinate = True
                percent = 100
                stage = "complete"
                complete = True
                active = len(plan) - 1 if plan else active
                completed = len(plan)
        elif extraction in ("Failed", "Cancelled"):
            determinate = True
            percent = EXTRACTION_CEILING
            stage = "extraction_failed"
        else:
            determinate = True
            percent = EXTRACTION_CEILING
            stage = "extraction"
            awaiting_extraction = True
    elif solver in ("Failed", "Cancelled"):
        failed = solver == "Failed"
        cancelled = solver == "Cancelled"
        stage = "failed" if failed else "cancelled"
        if state and state.get("percent") is not None:
            determinate = True
            percent = int(state["percent"])
    elif solver in ("Preparing", "Running") or status in (
        "Preparing",
        "Running",
        "Cancel requested",
        "Processing results",
    ):
        stage = "solver" if solver != "Preparing" else "preparing"
        if state and state.get("percent") is not None:
            determinate = True
            percent = int(state["percent"])
        else:
            waiting_for = "solver"
    elif status == "Completed":
        determinate = True
        percent = 100
        stage = "complete"
        complete = True
        active = len(plan) - 1 if plan else active
        completed = len(plan)
    else:
        waiting_for = "solver"

    if stale:
        # The last trustworthy measurement and phase remain visible; only the
        # live claim is removed.
        stage = "stale"
        waiting_for = "stale"

    return {
        "plan": plan,
        "total_s": round(float(total), 6) if total > 0 else None,
        "active": active,
        "completed": completed,
        "percent": percent,
        "determinate": determinate,
        "stage": stage,
        "waiting": bool(waiting_for) and not determinate,
        "waiting_for": waiting_for,
        "complete": complete,
        "awaiting_extraction": awaiting_extraction,
        "publication_pending": publication_pending,
        "publication": publication,
        "failed": failed,
        "cancelled": cancelled,
        "stale": stale,
        "sample": snapshot,
        "updated": (state or {}).get("at") if state else None,
    }
