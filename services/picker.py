"""Explorer-style file and folder pickers for the local desktop session.

The API is loopback-only; a picker therefore runs in a short-lived child process
that owns its own Tk interpreter. It never blocks the API event loop and it never
touches the network. A caller that already knows the path (for example an
automated test or a scripted import) passes it directly and skips the dialog.
"""

from __future__ import annotations

from hashlib import file_digest
import json
from pathlib import Path
import subprocess
import sys
import textwrap

TIMEOUT = 300

SCRIPT = textwrap.dedent(
    """
    import json, os, sys, tkinter as tk
    from tkinter import filedialog
    mode, title, initial, suffix = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    if mode == "folder":
        value = filedialog.askdirectory(title=title, initialdir=initial or None, mustexist=False)
    elif mode == "save":
        directory, filename = os.path.split(initial)
        value = filedialog.asksaveasfilename(
            parent=root, title=title, initialdir=directory or None, initialfile=filename,
            defaultextension=suffix, filetypes=[("Abaqus QOL", "*" + suffix)],
            confirmoverwrite=True,
        )
    else:
        patterns = suffix or ""
        types = [("Supported files", "*" + patterns)] if patterns else [("All files", "*.*")]
        value = filedialog.askopenfilename(
            title=title, initialdir=initial or None, filetypes=types
        )
    root.destroy()
    print(json.dumps({"path": value or ""}))
    """
)


def choose(
    mode: str = "folder", title: str = "Choose a folder", initial: str = "", suffix: str = ""
) -> dict:
    """Return the path and, for an existing Save As target, its SHA-256."""
    if mode not in {"file", "folder", "save"}:
        raise ValueError("Pick mode must be file, folder or save.")
    try:
        completed = subprocess.run(
            [sys.executable, "-c", SCRIPT, mode, title, initial or "", suffix or ""],
            capture_output=True,
            text=True,
            timeout=TIMEOUT,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise ValueError(f"The desktop picker could not open: {exc}") from exc
    if completed.returncode:
        detail = (completed.stderr or "").strip().splitlines()
        raise ValueError(
            "The desktop picker is unavailable in this session"
            + (": " + detail[-1] if detail else ".")
        )
    try:
        picked = json.loads(completed.stdout.strip())
    except ValueError as exc:
        raise ValueError("The desktop picker returned no usable path.") from exc
    # Bind the native overwrite confirmation to the selected version of the file.
    if mode == "save" and picked["path"]:
        try:
            with Path(picked["path"]).open("rb") as stream:
                picked["sha256"] = file_digest(stream, "sha256").hexdigest()
        except FileNotFoundError:
            pass  # New destination. A subsequent file creation must trigger a conflict.
        except OSError as exc:
            raise ValueError(f"The selected file could not be checked: {exc}") from exc
    return picked
