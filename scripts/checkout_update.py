"""Fast-forward an installed workbench from the checked-out branch's configured upstream."""

import os
from pathlib import Path
import shutil
import subprocess


def update(root: Path, ready):
    """Return the changed filenames, or an empty list when launching the local version."""
    git = shutil.which("git")
    if not git or not (root / ".git").exists():
        print("Abaqus-Lite: starting the local installation (Git checkout unavailable).", flush=True)
        return []

    def run(*args, timeout=None):
        result = subprocess.run(
            [git, *args], cwd=root, capture_output=True, text=True,
            encoding="utf-8", errors="replace", check=True, timeout=timeout,
            env={**os.environ, "GIT_TERMINAL_PROMPT": "0", "GCM_INTERACTIVE": "never"},
        )
        return result.stdout.strip()

    try:
        branch = run("symbolic-ref", "--quiet", "--short", "HEAD")
        remote = run("config", "--get", f"branch.{branch}.remote")
        print(f"Abaqus-Lite: checking {remote} for updates to {branch}…", flush=True)
        run("fetch", "--quiet", "--no-recurse-submodules", remote, timeout=25)
        target = run("rev-parse", "--verify", "@{upstream}^{commit}")
        head = run("rev-parse", "HEAD")
        if head == target:
            print("Abaqus-Lite: no new upstream commits.", flush=True)
            return []
        run("merge-base", "--is-ancestor", head, target)
        files = run("diff", "--name-only", head, target).splitlines()
        # Check for local edits that would block checkout before closing an idle workbench.
        run("read-tree", "--dry-run", "-u", "-m", head, target)
        if not ready():
            print("Abaqus-Lite: update downloaded. The current session is still in use.", flush=True)
            return []
        if run("symbolic-ref", "--short", "HEAD") != branch or run("rev-parse", "HEAD") != head:
            print("Abaqus-Lite: the checkout changed during the update. Keeping the current branch.")
            return []
        run("merge", "--ff-only", "--no-autostash", "--no-overwrite-ignore", target)
        print(f"Abaqus-Lite: updated {branch} to {target[:12]}.", flush=True)
        return files
    except (OSError, subprocess.SubprocessError) as exc:
        detail = (getattr(exc, "stderr", "") or "").strip()
        print("Abaqus-Lite: starting the local checkout. The update could not be applied."
              + ("\n" + detail if detail else ""), flush=True)
        return []
