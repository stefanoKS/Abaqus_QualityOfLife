"""Exercise the desktop updater against a real upstream without network access."""

import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys

import pytest

from scripts.checkout_update import update


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args], text=True).strip()


@pytest.fixture
def checkouts(tmp_path):
    remote = tmp_path / "upstream.git"
    author, desktop = tmp_path / "author", tmp_path / "Abaqus Lite"
    subprocess.run(["git", "init", "--bare", "--initial-branch=main", str(remote)], check=True)
    git(tmp_path, "clone", str(remote), str(author))
    git(author, "config", "user.name", "Updater test")
    git(author, "config", "user.email", "test@example.invalid")
    (author / "version").write_text("one")
    git(author, "add", "version")
    git(author, "commit", "-m", "First release")
    git(author, "push", "-u", "origin", "main")
    git(tmp_path, "clone", str(remote), str(desktop))
    (author / "version").write_text("two")
    git(author, "commit", "-am", "Second release")
    git(author, "push")
    return author, desktop


def test_fast_forward_after_busy_session_keeps_local_files(checkouts):
    author, desktop = checkouts
    local = desktop / "my setup.aqmodel"
    local.write_bytes(b"local file")
    assert update(desktop, lambda: False) == []
    assert (desktop / "version").read_text() == "one"
    assert git(desktop, "rev-parse", "@{upstream}") == git(author, "rev-parse", "HEAD")
    assert update(desktop, lambda: True) == ["version"]
    assert (desktop / "version").read_text() == "two"
    assert local.read_bytes() == b"local file"
    assert update(desktop, lambda: pytest.fail("already current")) == []


def test_conflicts_and_diverged_commits_stay_local(checkouts):
    _, desktop = checkouts
    original = git(desktop, "rev-parse", "HEAD")
    (desktop / "version").write_text("local edit")
    assert update(desktop, lambda: pytest.fail("would overwrite local edits")) == []
    assert git(desktop, "rev-parse", "HEAD") == original
    assert (desktop / "version").read_text() == "local edit"
    git(desktop, "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
        "commit", "-am", "Local branch commit")
    assert update(desktop, lambda: pytest.fail("diverged history")) == []
    assert (desktop / "version").read_text() == "local edit"


def test_unavailable_remote_keeps_local_version(checkouts, tmp_path):
    _, desktop = checkouts
    git(desktop, "remote", "set-url", "origin", str(tmp_path / "absent.git"))
    assert update(desktop, lambda: pytest.fail("offline")) == []
    assert (desktop / "version").read_text() == "one"


@pytest.mark.skipif(os.name != "nt", reason="Windows launcher entry point")
def test_windows_launcher_executes_the_fetched_version(checkouts, tmp_path):
    author, desktop = checkouts
    root = Path(__file__).resolve().parents[1]
    sources = [
        "start-abaqus-qol.cmd", "scripts/serve.py", "scripts/checkout_update.py",
        "services/store.py", "services/activity.py", "services/ownership.py",
    ]
    for name in sources:
        destination = author / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(root / name, destination)
    git(author, "add", ".")
    git(author, "commit", "-m", "Install the desktop launcher")
    git(author, "push")
    git(desktop, "pull", "--ff-only")
    subprocess.run([sys.executable, "-m", "venv", "--without-pip", str(desktop / ".venv")], check=True)

    # The next upstream version records its invocation instead of starting a test API.
    (author / "scripts/serve.py").write_text(
        'import json,sys\nfrom pathlib import Path\n'
        'Path("started.json").write_text(json.dumps(sys.argv[1:]))\n'
    )
    (author / "apps/web").mkdir(parents=True)
    (author / "apps/web/package-lock.json").write_text("{}")
    (author / "requirements.lock.txt").touch()
    git(author, "add", ".")
    git(author, "commit", "-m", "Upgrade the application")
    git(author, "push")
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = str(probe.getsockname()[1])
    args = ["--no-browser", "--port", port]
    result = subprocess.run(
        [os.environ["COMSPEC"], "/d", "/c", "start-abaqus-qol.cmd", "--update", *args],
        cwd=desktop, env={**os.environ, "SEAL_DATA": str(tmp_path / "userdata"), "PYTHONUTF8": "1"},
        capture_output=True, timeout=30,
    )
    assert result.returncode == 0, (result.stdout, result.stderr)
    assert git(desktop, "rev-parse", "HEAD") == git(author, "rev-parse", "HEAD")
    assert json.loads((desktop / "started.json").read_text()) == [*args, "--rebuild"]
    assert (desktop / ".local/refresh-python-dependencies").exists()
    assert (desktop / ".local/refresh-web-dependencies").exists()
