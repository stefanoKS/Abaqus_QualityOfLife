"""Host-side, explicitly configured commands. All job arguments are built internally."""

import os
from pathlib import Path
import math
import re
import shutil
import signal
import subprocess

ENV_LAUNCHER = "SIMPLIFY_ABAQUS_LAUNCHER"
ENV_LAUNCHER_ALIAS = "ABAQUS_QOL_LAUNCHER"
HERE = Path(__file__).resolve().parent


def launcher_setting():
    """Return the configured launcher variable name and value.

    The legacy variable wins so existing startup scripts keep working exactly as
    before; the new alias is only consulted when the legacy one is unset.
    """
    for name in (ENV_LAUNCHER, ENV_LAUNCHER_ALIAS):
        value = os.environ.get(name)
        if value:
            return name, value
    return ENV_LAUNCHER, ""


def _launcher(value, name=ENV_LAUNCHER):
    if not value:
        raise ValueError(
            f"Abaqus launcher not configured. Set {ENV_LAUNCHER} "
            f"(or its alias {ENV_LAUNCHER_ALIAS}) to the installed launcher."
        )
    path = Path(value)
    if not path.is_absolute() or not path.is_file():
        raise ValueError("Abaqus launcher must be an existing absolute file path.")
    path = path.resolve()
    if os.name == "nt":
        if path.suffix.lower() not in (".bat", ".cmd", ".exe"):
            raise ValueError("Select an Abaqus .bat, .cmd or .exe launcher.")
        # Batch commands receive an extra cmd.exe parse. Reject expansion/control syntax.
        if str(path).startswith("\\\\") or re.search(r'[%!&|<>^"\r\n]', str(path)):
            raise ValueError("Use a local launcher path without shell metacharacters.")
    elif not os.access(path, os.X_OK):
        raise ValueError("Configured Abaqus launcher is not executable.")
    return path


def configured_launcher():
    _, value = launcher_setting()
    return _launcher(value)


# Discovery order for an installation the user did not configure explicitly.
DISCOVERY_NAMES = ("abq2024", "abaqus")
DISCOVERY_DIRS = (
    Path("C:/SIMULIA/Commands"),
    Path("C:/SIMULIA/Commands/abq2024"),
    Path("C:/Program Files/SIMULIA/Commands"),
    Path("C:/Program Files (x86)/SIMULIA/Commands"),
    Path("C:/SIMULIA/CAE/Commands"),
)
LAUNCHER_SUFFIXES = ("", ".bat", ".cmd", ".exe")


def _checked(path):
    """Validate a candidate launcher and return its resolved path."""
    return _launcher(str(path))


def _excluded(path):
    """Never run an executable that arrived with a drawing or a queued job."""
    roots = []
    data = os.environ.get("SEAL_DATA")
    if data:
        roots.append(Path(data))
    for root in roots:
        try:
            path.resolve().relative_to(root.resolve())
            return True
        except (OSError, ValueError):
            continue
    return False


def discovery():
    """Locate the Abaqus launcher, returning ``(path, source, detail)``.

    ``source`` names how the path was found so diagnostics can state whether the
    user chose it or the application discovered it. An explicit override that
    fails validation raises with the path and the reason instead of silently
    falling back, because a deliberate choice must be corrected, not ignored.
    """
    name, value = launcher_setting()
    if value:
        try:
            return _checked(value), f"override {name}", "validated from the environment"
        except ValueError as error:
            raise ValueError(
                f"{name} is set to {value}, which is not a usable launcher: {error} "
                f"Clear {name} to let the application find the installation automatically."
            ) from error
    searched = []
    for candidate in DISCOVERY_NAMES:
        found = shutil.which(candidate)
        if found:
            searched.append(f"Path:{candidate}")
            path = Path(found)
            if not _excluded(path):
                try:
                    return _checked(path), f"Path ({candidate})", "found on the Windows Path"
                except ValueError:
                    pass
        for directory in DISCOVERY_DIRS:
            for suffix in LAUNCHER_SUFFIXES:
                probe = directory / (candidate + suffix)
                if probe.is_file() and not _excluded(probe):
                    try:
                        return _checked(probe), f"known location ({probe.parent})", "found in a standard installation directory"
                    except ValueError:
                        continue
    raise ValueError(
        "No Abaqus launcher found. Looked for "
        + ", ".join(f"{candidate}" for candidate in DISCOVERY_NAMES)
        + " on the Windows Path and in "
        + ", ".join(str(directory) for directory in DISCOVERY_DIRS)
        + ". Install Abaqus 2024, or set "
        + ENV_LAUNCHER
        + " to the launcher path."
    )


def resolve_launcher():
    """The single resolver used by capabilities, submission, extraction and tests."""
    path, source, detail = discovery()
    return {"path": str(path), "source": source, "detail": detail}


def configured_launcher():
    """Validated launcher path: explicit override first, then discovery."""
    return Path(resolve_launcher()["path"])


def _start(path, arguments, job_dir, log_stream):
    path = _launcher(path)
    kwargs = {
        "cwd": job_dir,
        "stdout": log_stream,
        "stderr": subprocess.STDOUT,
        "stdin": subprocess.DEVNULL,
    }
    if os.name == "nt":
        kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW
        if path.suffix.lower() in (".bat", ".cmd"):
            # Fixed ASCII arguments only. Use cmd's documented /s outer-quote rule.
            system_cmd = Path(os.environ["SystemRoot"]) / "System32" / "cmd.exe"
            kwargs["executable"] = str(system_cmd)
            command = f'"{system_cmd}" /d /v:off /s /c ""{path}" {" ".join(arguments)}"'
            return subprocess.Popen(command, **kwargs)
    else:
        kwargs["start_new_session"] = True
    return subprocess.Popen([str(path), *arguments], **kwargs)


def start_solver(launcher, job_dir, cpus, log_stream):
    if type(cpus) is not int or not 1 <= cpus <= 32:
        raise ValueError("Choose an integer CPU count from 1 to 32.")
    if not (Path(job_dir) / "analysis.inp").is_file():
        raise ValueError("Submitted analysis.inp is missing.")
    if any(
        (Path(job_dir) / name).exists() for name in ("analysis.odb", "analysis.sta", "analysis.lck")
    ):
        raise ValueError("Existing Abaqus job artifacts detected. Use a fresh run directory.")
    return _start(
        launcher,
        ["job=analysis", "input=analysis.inp", f"cpus={cpus}", "interactive"],
        job_dir,
        log_stream,
    )


def start_extraction(launcher, job_dir, log_stream):
    job_dir = Path(job_dir)
    if not (job_dir / "analysis.odb").is_file() or not (job_dir / "result-metadata.json").is_file():
        raise ValueError("Extraction requires analysis.odb and its submitted metadata.")
    # The extractor stages a new generation in a private directory and publishes
    # it only after validation. Existing results.json/frames are therefore left
    # untouched here: a failed attempt must retain the prior usable generation.
    # Importable pure stdlib helpers live next to the extractor under safe internal names.
    for filename in ("extract_odb.py", "interchange.py", "door_pressure.py"):
        shutil.copyfile(HERE / filename, job_dir / filename)
    return _start(launcher, ["python", "extract_odb.py"], job_dir, log_stream)


def start_preview(launcher, workspace, log_stream):
    # Only fixed internal filenames are passed through the Windows launcher.
    for filename in ("preview_odb.py", "extract_odb.py", "interchange.py", "door_pressure.py"):
        shutil.copyfile(HERE / filename, workspace / filename)
    return _start(launcher, ["python", "preview_odb.py"], workspace, log_stream)


def stop_process(process):
    """Terminate descendants of this worker's live Popen handle. Never rediscover by image name."""
    if process.poll() is not None:
        return
    if os.name == "nt":
        killer = Path(os.environ["SystemRoot"]) / "System32" / "taskkill.exe"
        result = subprocess.run(
            [str(killer), "/pid", str(process.pid), "/t", "/f"],
            capture_output=True,
            timeout=20,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
        if result.returncode and process.poll() is None:
            raise RuntimeError("Cancellation could not confirm termination of this process tree.")
    else:
        os.killpg(process.pid, signal.SIGTERM)
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
    process.wait(timeout=15)


def tail(path, limit=65536):
    try:
        with Path(path).open("rb") as stream:
            stream.seek(0, 2)
            stream.seek(max(0, stream.tell() - limit))
            return stream.read().decode("utf-8", errors="replace")
    except FileNotFoundError:
        return ""


def _status_lines(path, limit=65536):
    """Complete lines from the status file's tail.

    Abaqus writes the status file incrementally. A tail read can begin and end
    in the middle of a line, so the partial first line is dropped and a final
    line is only used when it already has the full status-row shape.
    """
    try:
        with Path(path).open("rb") as stream:
            stream.seek(0, 2)
            size = stream.tell()
            start = max(0, size - limit)
            stream.seek(start)
            text = stream.read().decode("utf-8", errors="replace")
    except FileNotFoundError:
        return [], False
    lines = text.splitlines()
    if start > 0 and lines:
        lines = lines[1:]
    if lines and not text.endswith(("\n", "\r")):
        columns = lines[-1].split()
        digits = len(columns) >= 3 and all(x.isdigit() for x in columns[:3])
        if not digits or len(columns) < 9:
            lines = lines[:-1]
    return lines, start == 0


def _status_number(value):
    try:
        number = float(str(value).replace("D", "E").replace("d", "e"))
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def progress(job_dir):
    """Last accepted Abaqus/Standard time-domain status row.

    Standard implicit status rows are::

        STEP INC ATT SEVERE EQUIL TOTAL TOTAL-TIME STEP-TIME DT

    The parser tolerates split writes, repeated headers, extra columns, Fortran
    ``D`` exponents and cutbacks (``ATT`` > 1). A row is only attributed when the
    file carries the supported time-domain header (or the tail starts
    mid-file). An unsupported procedure or an absent sample is reported as
    ``waiting`` instead of inventing a fraction from the increment count.
    """
    directory = Path(job_dir)
    lines, whole_file = _status_lines(directory / "analysis.sta")
    header_at = None
    supported_header = False
    for index, line in enumerate(lines):
        if re.match(r"^\s*STEP\b", line, re.I) and re.search(r"\bINC\b", line, re.I):
            header_at = index
            upper = re.sub(r"\s+", " ", line.upper())
            # Standard 2024 prints the column labels across three lines.
            # The first TOTAL is an iteration count. TOTAL TIME/FREQ and
            # STEP TIME/LPF occupy columns 7 and 8 in accepted numeric rows.
            subheading = next((v.upper().split() for v in lines[index + 1 : index + 4]
                               if v.strip()), [])
            supported_header = (
                "TOTAL TIME" in upper and "STEP TIME" in upper
            ) or (
                upper.split()[:9] == ["STEP", "INC", "ATT", "SEVERE", "EQUIL",
                                      "TOTAL", "TOTAL", "STEP", "INC"]
                and subheading[:6] == ["DISCON", "ITERS", "ITERS", "TIME/", "TIME/LPF", "TIME/LPF"]
            )
    if header_at is not None and not supported_header:
        return {
            "phase": "Running",
            "waiting": True,
            "waiting_reason": "unsupported-status-format",
        }
    for line in reversed(lines[header_at + 1 if header_at is not None else 0 :]):
        columns = line.split()
        if len(columns) < 9 or not all(x.isdigit() for x in columns[:3]):
            continue
        step_time = _status_number(columns[7])
        if step_time is None or step_time < 0:
            continue
        total_time = _status_number(columns[6])
        # Consistency check for a supported time-domain procedure: the cumulative
        # total time can never precede the current step time.
        if total_time is None or total_time < 0 or total_time + 1e-9 < step_time:
            continue
        return {
            "phase": "Running",
            "step": int(columns[0]),
            "increment": int(columns[1]),
            "step_time": step_time,
        }
    messages = tail(directory / "analysis.log") + tail(directory / "solver.log")
    if re.search(
        r"(?:waiting for|queued for).*licen[cs]e|licen[cs]e.*(?:queued|waiting)", messages, re.I
    ):
        return {"phase": "Waiting for license"}
    return {"phase": "Running", "waiting": True, "waiting_reason": "no-status-sample"}


def solver_evidence(job_dir, exit_code):
    directory = Path(job_dir)
    status = tail(directory / "analysis.sta")
    diagnostic = "\n".join(
        tail(directory / f) for f in ("analysis.msg", "analysis.dat", "analysis.log", "solver.log")
    )
    license_error = re.search(
        r"(?:licen[cs]e.*(?:denied|failed|error|unavailable)|"
        r"(?:unable|failed|cannot|could not).*?(?:checkout|check out|licen[cs]e))",
        diagnostic,
        re.I,
    )
    if license_error:
        return (
            False,
            "Abaqus license checkout failed. Check the configured license service and solver entitlements.",
        )
    if exit_code != 0:
        return False, f"Abaqus launcher exited with code {exit_code}. Inspect solver diagnostics."
    if re.search(
        r"\*{3}(?:ERROR|FATAL)|THE ANALYSIS HAS NOT BEEN COMPLETED", diagnostic + status, re.I
    ):
        return (
            False,
            "Abaqus reported an analysis error. Inspect the status, message and data files.",
        )
    if not re.search(r"THE ANALYSIS HAS COMPLETED SUCCESSFULLY", status, re.I):
        return False, "Missing Abaqus/Standard completion evidence in analysis.sta."
    odb_path = directory / "analysis.odb"
    if not odb_path.is_file() or not odb_path.stat().st_size:
        return False, "Analysis completion reported but analysis.odb is missing or empty."
    return True, "Abaqus/Standard reported successful completion and produced an ODB."
