"""Live progress from accepted Standard status rows and the submitted step plan.

These tests use anonymised native status text, not a solver: the parser, the
monotonic snapshot fold and the server-side summary are exercised exactly as the
worker and API use them.
"""

import json
import math

from integrations.abaqus import launcher
from services import progress

HEADER = (
    " STEP      INC      ATT   SEVERE   EQUIL   TOTAL     TOTAL TIME   STEP TIME      DT\n"
)


def write(path, *rows, header=True):
    body = HEADER if header else ""
    body += "".join((row if row.endswith("\n") else row + "\n") for row in rows)
    (path / "analysis.sta").write_text(body, encoding="ascii")


def two_step_plan():
    return progress.normalise_plan(
        [
            {"name": "Body seating", "role": "body", "duration_s": 0.5},
            {"name": "Closing", "role": "door", "duration_s": 0.5},
        ]
    )


def test_status_parser_reads_the_last_accepted_two_step_row(tmp_path):
    write(
        tmp_path,
        "1 1 1 0 2 1 0.020 0.020 0.020",
        "1 12 1 0 2 2 0.500 0.500 0.020",
        "2 26 1 1 0 1 0.760 0.260 0.02000",
    )
    assert launcher.progress(tmp_path) == {
        "phase": "Running",
        "step": 2,
        "increment": 26,
        "step_time": 0.26,
    }
    # A split write cannot invent a sample from a partial last line.
    with (tmp_path / "analysis.sta").open("a", encoding="ascii") as stream:
        stream.write("2 27 1 0 1 1 0.8")
    assert launcher.progress(tmp_path)["increment"] == 26
    # An unsupported header is reported instead of a fake fraction.
    (tmp_path / "analysis.sta").write_text(
        " STEP INC ATT SEVERE EQUIL TOTAL  DT\n1 1 1 0 1 1 0.1\n", encoding="ascii"
    )
    unsupported = launcher.progress(tmp_path)
    assert unsupported["waiting"] is True
    assert unsupported["waiting_reason"] == "unsupported-status-format"
    (tmp_path / "analysis.sta").unlink()
    assert launcher.progress(tmp_path)["waiting"] is True


def test_status_parser_handles_fortran_exponents_extra_columns_and_cutbacks(tmp_path):
    write(
        tmp_path,
        "1 1 1 0 2 1 0.200 0.200 0.200",
        "1 2 1 0 2 2 0.250 0.250 0.050  extra-column",
        "1 2 2 0 2 2 0.240 0.240 0.020D+00",
        "2 1 1 0 2 3 0.500 0.260 0.020D+00",
    )
    found = launcher.progress(tmp_path)
    assert (found["step"], found["increment"]) == (2, 1)
    assert math.isclose(found["step_time"], 0.26)


def test_native_2024_multiline_header_and_unsuccessful_attempt(tmp_path):
    path = tmp_path / "analysis.sta"
    lines = [
        " STEP  INC ATT SEVERE EQUIL TOTAL  TOTAL      STEP       INC OF       DOF    IF",
        "               DISCON ITERS ITERS  TIME/    TIME/LPF    TIME/LPF    MONITOR RIKS",
        "               ITERS               FREQ",
    ]
    plan = progress.normalise_plan([{"name": n, "duration_s": 1} for n in ("Body", "Door")])
    for row, increment, percent in [
        ("1 63 1  0 1 1 1.00 1.00 .02000", 63, 49),
        ("2 26 1  0 1 1 1.26 .260 .02000", 26, 62),
        ("2 44 1  0 2 2 1.62 .620 .02000", 44, 80),
        ("2 45 1U 1 1 2 1.62 .620 .02000", 44, 80),
        ("2 45 2  0 1 1 1.63 .625 .005000", 45, 80),
        ("2 72 1  1 1 2 2.00 1.00 .02000", 72, 99),
    ]:
        lines.append(row)
        path.write_bytes(("\r\n".join(lines) + "\r\n").encode("ascii"))
        sample = launcher.progress(tmp_path)
        assert sample["increment"] == increment
        assert progress.advance(None, plan, sample)["percent"] == percent


def test_advance_uses_step_durations_and_never_rewinds():
    plan = two_step_plan()
    state = progress.advance(None, plan, {"step": 2, "increment": 26, "step_time": 0.26})
    assert state["elapsed_s"] == 0.76
    assert state["total_s"] == 1.0
    assert state["percent"] == 75
    # A cutback keeps the displayed simulated time monotonic.
    back = progress.advance(state, plan, {"step": 2, "increment": 26, "step_time": 0.1})
    assert back["percent"] == 75
    assert back["step_time"] == 0.1
    # A stale row from step 1 cannot rewind the step ordinal.
    stale = progress.advance(state, plan, {"step": 1, "increment": 5, "step_time": 0.4})
    assert stale["step_ordinal"] == 2
    # Unknown step ordinals and unusable samples keep the prior snapshot.
    assert progress.advance(state, plan, {"step": 3, "increment": 1, "step_time": 0.1}) is state
    assert progress.advance(state, plan, {"step": 2, "increment": 1}) is state


def test_two_second_body_and_eight_second_door_at_local_three_is_49_percent():
    plan = progress.normalise_plan(
        [
            {"name": "Body seating", "role": "body", "duration_s": 2.0},
            {"name": "Closing", "role": "door", "duration_s": 8.0},
        ]
    )
    state = progress.advance(None, plan, {"step": 2, "increment": 4, "step_time": 3.0})
    assert state["elapsed_s"] == 5.0
    assert state["percent"] == 49


def job(**values):
    base = {
        "status": "Running",
        "solver": "Running",
        "extraction": "Pending",
        "publication": None,
        "output_dir": None,
        "result_file": None,
        "result": {"available": False},
    }
    base.update(values)
    return base


def test_summary_covers_queued_running_failure_and_completion():
    plan = two_step_plan()
    queued = progress.summary(job(status="Queued", solver="Queued"), plan, None)
    assert (queued["determinate"], queued["percent"], queued["stage"]) == (True, 0, "queued")

    waiting = progress.summary(job(solver="Preparing"), plan, None)
    assert waiting["determinate"] is False and waiting["waiting"] is True

    state = progress.advance(None, plan, {"step": 2, "increment": 26, "step_time": 0.26})
    running = progress.summary(job(), plan, state)
    assert (running["percent"], running["active"], running["determinate"]) == (75, 1, True)

    failed = progress.summary(job(status="Failed", solver="Failed"), plan, state)
    assert (failed["percent"], failed["failed"], failed["stage"]) == (75, True, "failed")

    cancelled = progress.summary(
        job(status="Cancelled", solver="Cancelled"), plan, state
    )
    assert cancelled["cancelled"] is True and cancelled["percent"] == 75

    extraction = progress.summary(
        job(
            status="Processing results",
            solver="Succeeded",
            extraction="Running",
            output_dir="C:/models",
        ),
        plan,
        state,
    )
    assert extraction["percent"] == 99 and extraction["awaiting_extraction"] is True

    published = progress.summary(
        job(
            status="Completed",
            solver="Succeeded",
            extraction="Succeeded",
            publication="Saved",
            output_dir="C:/models",
            result_file="C:/models/APLR-Closing-1.aqresult",
            result={"available": True},
        ),
        plan,
        state,
    )
    assert published["percent"] == 100 and published["complete"] is True

    unwritten = progress.summary(
        job(
            status="Completed",
            solver="Succeeded",
            extraction="Succeeded",
            publication="Failed",
            output_dir="C:/models",
            result={"available": True},
        ),
        plan,
        state,
    )
    assert unwritten["percent"] == 99 and unwritten["publication_pending"] is True

    partial = progress.summary(
        job(
            status="Completed",
            solver="Succeeded",
            extraction="Succeeded",
            publication="Saved",
            output_dir="C:/models",
            result={"available": True, "state": "partial"},
        ),
        plan,
        state,
    )
    assert partial["percent"] == 99
    assert partial["complete"] is False
    assert partial["stage"] == "partial"


def test_legacy_plan_is_derived_from_the_saved_motion():
    setup = {
        "analysis": {"mode": "body_then_door"},
        "motion": {"duration": 1.3, "body": {"duration": 1.0}},
    }
    plan = progress.plan_from_setup(setup)
    assert [(step["name"], step["duration"]) for step in plan] == [
        ("Body seating", 1.0),
        ("Closing", 1.3),
    ]


def test_plan_from_submitted_metadata_is_ordered_and_timed(tmp_path):
    (tmp_path / "result-metadata.json").write_text(
        json.dumps(
            {
                "steps": [
                    {"name": "Body seating", "role": "body", "duration_s": 0.5},
                    {"name": "Closing", "role": "door", "duration_s": 0.5},
                ]
            }
        ),
        encoding="utf-8",
    )
    plan = progress.plan_from_metadata(tmp_path)
    assert [step["duration"] for step in plan] == [0.5, 0.5]
    assert len(progress.parse_plan(json.dumps(plan))) == 2
