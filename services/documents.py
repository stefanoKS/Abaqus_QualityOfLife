"""Persistent index of portable ``.aqmodel`` and ``.aqresult`` documents.

A browser path or a ``localStorage`` entry is never proof that a file exists or
contains the submitted setup. This module is the server-side document index:

* Save, Save As and Open register the normalized absolute path, the exact file
  SHA-256, the bound revision and an input fingerprint (setup, mesh identity and
  reviewed fixture);
* worker publication registers the result file beside that model;
* the dashboard reads one paged list instead of recursively scanning user
  folders;
* submission resolves and re-verifies the binding before enqueueing a run.

Windows paths are deduplicated by their canonical spelling (case and separator
insensitive) while the display spelling the engineer typed is preserved.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import time
from hashlib import sha256

from packages.engineering import fixture as fixture_rules
from packages.engineering import portable
from packages.engineering.identity import mesh_compat
from packages.engineering.model import Project
from services import store

MODEL = "model"
RESULT = "result"
KINDS = (MODEL, RESULT)
DEFAULT_PAGE_SIZE = 10
MAX_PAGE_SIZE = 100


def canonical(path) -> str:
    return os.path.normcase(os.path.abspath(str(Path(str(path)).expanduser())))


def _display(path) -> str:
    return str(Path(str(path)).expanduser())


def _folder(path: str) -> str:
    return str(Path(path).parent) if path else ""


def digest(path) -> str:
    return sha256(Path(path).read_bytes()).hexdigest()


def _setup_payload(revision: dict) -> str:
    """Canonical semantic setup, independent of revision/project identity."""
    return json.dumps(
        Project.model_validate(revision["setup"]).model_dump(mode="json"),
        sort_keys=True,
        separators=(",", ":"),
    )


def _identifier(setup: dict, compat, mesh_digest, fixture_hash) -> str:
    """One digest over the setup and the exact mesh/fixture inputs it needs."""
    return sha256(
        json.dumps(
            {
                "setup": setup,
                "mesh_compat": compat,
                "mesh_digest": mesh_digest,
                "fixture_hash": fixture_hash,
            },
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
    ).hexdigest()


def live_identity(revision_id) -> dict:
    """The mesh and reviewed fixture a new submission must use for this head.

    Selection is project-scoped and keyed by the *active mesh job id*, exactly
    like deck preparation (:func:`store.active_mesh`). Mesh bytes alone are not
    an identity: two models can generate identical bytes while their fixed-node
    reviews differ, and an explicit remesh supersedes an older job with the same
    bytes.
    """
    revision = store.revision(str(revision_id))
    compat = mesh_compat(Project.model_validate(revision["setup"]))
    mesh_digest = None
    fixture_hash = None
    fixture_count = None
    with store.connection() as db:
        mesh = store.active_mesh(db, revision["project"], compat)
    if mesh is not None:
        mesh_digest = mesh["mesh_digest"]
        if mesh_digest:
            fixture = store.fixture(mesh["id"])
            if fixture and fixture["mesh_digest"] == mesh_digest:
                fixture_hash = fixture["hash"]
                fixture_count = fixture["count"]
    return {
        "mesh_compat": compat,
        "mesh_digest": mesh_digest,
        "fixture_hash": fixture_hash,
        "fixture_count": fixture_count,
    }


def input_fingerprint(revision_id) -> str:
    """Fingerprint of what a saved model file must contain for a new run.

    Inputs: canonical setup, mesh compatibility, the active completed mesh digest
    and that exact mesh job's reviewed fixture. A deck prepared afterwards is
    checked separately by submission, so saving before Prepare stays valid.
    """
    revision = store.revision(str(revision_id))
    identity = live_identity(revision["id"])
    return _identifier(
        json.loads(_setup_payload(revision)),
        identity["mesh_compat"],
        identity["mesh_digest"],
        identity["fixture_hash"],
    )


def model_evidence(data: bytes) -> dict:
    """Input evidence read from one validated snapshot of a model file.

    The caller hashes and validates the *same* bytes, so the reported SHA-256,
    setup, embedded mesh digest and fixture hash describe one immutable snapshot.
    Members that do not carry their own identity are reported as absent rather
    than trusted, which lets an old file still open for editing while a new
    submission can refuse to guess its inputs.
    """
    digest_value = sha256(data).hexdigest()
    try:
        container = portable.read_container_bytes(data, portable.MODEL_KIND)
    except portable.PortableError as exc:
        raise ValueError(f"The saved model file is not readable: {exc}") from exc
    members = container["members"]
    try:
        project = Project.model_validate(json.loads(members["model.json"].decode("utf-8")))
    except (KeyError, ValueError, UnicodeDecodeError) as exc:
        raise ValueError(f"The saved model file is not readable: {exc}") from exc
    setup = project.model_dump(mode="json")
    mesh_digest = None
    if "mesh.json" in members:
        candidate = sha256(members["mesh.json"]).hexdigest()
        try:
            identity = json.loads(members.get("mesh-identity.json", b"").decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            identity = None
        if isinstance(identity, dict) and identity.get("digest") == candidate:
            mesh_digest = candidate
    fixture_hash = None
    fixture_count = None
    if mesh_digest and "fixture.json" in members:
        try:
            packaged = json.loads(members["fixture.json"].decode("utf-8"))
            labels = packaged["labels"]
            recorded_hash = packaged["hash"]
            if not isinstance(labels, list) or not recorded_hash:
                raise ValueError("The fixed-node record is incomplete.")
            if packaged.get("mesh_digest") != mesh_digest:
                raise ValueError("The fixed nodes belong to different mesh bytes.")
            if fixture_rules.labels_hash(labels) != recorded_hash:
                raise ValueError("The fixed-node list does not match its recorded hash.")
        except (KeyError, TypeError, ValueError, UnicodeDecodeError):
            pass
        else:
            fixture_hash = recorded_hash
            fixture_count = len(labels)
    return {
        "sha256": digest_value,
        "setup": setup,
        "mesh_compat": mesh_compat(project),
        "mesh_digest": mesh_digest,
        "fixture_hash": fixture_hash,
        "fixture_count": fixture_count,
        "mesh_present": "mesh.json" in members,
        "fixture_present": "fixture.json" in members,
    }


def _fingerprint_of(evidence: dict) -> str:
    return _identifier(
        evidence["setup"],
        evidence["mesh_compat"],
        evidence["mesh_digest"],
        evidence["fixture_hash"],
    )



def _upsert(entry: dict) -> dict:
    canonical_path = canonical(entry["path"])
    now = time.time()
    display = _display(entry["path"])
    with store.connection(True) as db:
        existing = db.execute(
            "SELECT * FROM documents WHERE canonical=?", (canonical_path,)
        ).fetchone()
        if existing:
            db.execute(
                """UPDATE documents SET path=?,name=?,folder=?,sha256=?,size=?,
                   revision=COALESCE(?,revision),project=COALESCE(?,project),
                   input_fingerprint=COALESCE(?,input_fingerprint),
                   job=COALESCE(?,job),generation=COALESCE(?,generation),
                   last_used=?,source=? WHERE canonical=?""",
                (
                    display,
                    Path(display).name,
                    _folder(display),
                    entry.get("sha256") or "",
                    entry.get("size"),
                    entry.get("revision"),
                    entry.get("project"),
                    entry.get("input_fingerprint"),
                    entry.get("job"),
                    entry.get("generation"),
                    now,
                    entry.get("source") or "file",
                    canonical_path,
                ),
            )
            row = db.execute(
                "SELECT * FROM documents WHERE canonical=?", (canonical_path,)
            ).fetchone()
        else:
            identifier = store.new_id()
            db.execute(
                """INSERT INTO documents(id,kind,path,canonical,name,folder,sha256,size,
                   revision,project,input_fingerprint,job,generation,created,last_used,
                   archived,source)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    identifier,
                    entry["kind"],
                    display,
                    canonical_path,
                    Path(display).name,
                    _folder(display),
                    entry.get("sha256") or "",
                    entry.get("size"),
                    entry.get("revision"),
                    entry.get("project"),
                    entry.get("input_fingerprint"),
                    entry.get("job"),
                    entry.get("generation"),
                    now,
                    now,
                    1 if entry.get("archived") else 0,
                    entry.get("source") or "file",
                ),
            )
            row = db.execute(
                "SELECT * FROM documents WHERE canonical=?", (canonical_path,)
            ).fetchone()
    return _public(row)


def index_model(path, revision_id) -> dict:
    """Register a model file from its exact bytes, not from live state.

    ``index_model`` previously recomputed the fingerprint from whatever mesh and
    fixture happened to be live after the file was written. The saved bytes are
    the only durable evidence, so the fingerprint is derived from the same
    validated snapshot that supplies the SHA-256.
    """
    raw = Path(path).read_bytes()
    evidence = model_evidence(raw)
    revision = store.revision(str(revision_id))
    return _upsert(
        {
            "kind": MODEL,
            "path": path,
            "sha256": evidence["sha256"],
            "size": len(raw),
            "revision": revision["id"],
            "project": revision["project"],
            "input_fingerprint": _fingerprint_of(evidence),
            "source": "file",
        }
    )


def index_result(path, job_id, generation=0) -> dict:
    job = store.job(str(job_id))
    return _upsert(
        {
            "kind": RESULT,
            "path": path,
            "sha256": digest(path) if Path(path).is_file() else "",
            "size": Path(path).stat().st_size if Path(path).is_file() else None,
            "revision": job["revision"],
            "project": job["project"],
            "job": job["id"],
            "generation": int(generation or 0),
            "source": "file",
        }
    )


def touch(document_id, *, path=None, sha256_value=None, revision=None, fingerprint=None):
    """Refresh a binding after an explicit reopen or relocation."""
    with store.connection(True) as db:
        row = db.execute("SELECT * FROM documents WHERE id=?", (str(document_id),)).fetchone()
        if row is None:
            return None
        values = {"last_used": time.time()}
        if path:
            values.update(
                {
                    "path": _display(path),
                    "canonical": canonical(path),
                    "name": Path(str(path)).name,
                    "folder": _folder(_display(path)),
                    "sha256": sha256_value or row["sha256"],
                    "size": Path(path).stat().st_size if Path(path).is_file() else None,
                }
            )
        if revision:
            values["revision"] = str(revision)
        if fingerprint:
            values["input_fingerprint"] = fingerprint
        db.execute(
            "UPDATE documents SET " + ",".join(f"{key}=?" for key in values) + " WHERE id=?",
            (*values.values(), str(document_id)),
        )
    return document(document_id)


def _row_by_id(document_id):
    with store.connection() as db:
        return db.execute("SELECT * FROM documents WHERE id=?", (str(document_id),)).fetchone()


def _public(row) -> dict:
    path = row["path"] or ""
    exists = bool(path) and Path(path).is_file()
    # Listing stays bounded: a page never hashes every result container. The
    # exact SHA is verified at Save/Open/submit, where it matters; here a size
    # change is enough to flag that the bytes moved.
    changed = False
    if exists and row["size"] is not None:
        try:
            changed = Path(path).stat().st_size != int(row["size"])
        except OSError:
            exists = False
    writable = True
    if exists:
        try:
            writable = os.access(path, os.W_OK)
        except OSError:
            writable = False
    return {
        "id": row["id"],
        "kind": row["kind"],
        "name": row["name"],
        "path": path,
        "folder": row["folder"] or "",
        "sha256": row["sha256"] or "",
        "current_sha256": None,
        "source": row["source"] or "file",
        "archived": bool(row["archived"]),
        "missing": bool(path) and not exists,
        "changed": changed,
        "read_only": row["kind"] == RESULT or not writable,
        "last_used": row["last_used"],
        "created": row["created"],
        "revision": row["revision"],
        "project": row["project"],
        "job": row["job"],
        "generation": row["generation"],
        "input_fingerprint": row["input_fingerprint"],
    }


def document(document_id) -> dict:
    row = _row_by_id(document_id)
    if row is None:
        raise KeyError("Document not found")
    return _public(row)


def by_path(path, kind=None) -> dict | None:
    with store.connection() as db:
        sql = "SELECT * FROM documents WHERE canonical=?"
        params = [canonical(path)]
        if kind:
            sql += " AND kind=?"
            params.append(kind)
        row = db.execute(sql, tuple(params)).fetchone()
    return _public(row) if row else None


def _relocate_error(code: str, message: str) -> ValueError:
    """Prefix a relocation failure with a stable code the UI can localize."""
    return ValueError(f"documents.relocate.{code}: {message}")


def relocate(document_id, path) -> dict:
    """Point a missing binding at the file's actual new location.

    The selected file is verified as the expected container kind and its exact
    bytes are compared with the digest recorded for *this* binding before any
    row is updated. A different file can never retire the binding or absorb
    another document's path. Nothing is copied or rewritten on disk.
    """
    row = _row_by_id(document_id)
    if row is None:
        raise KeyError("Document not found")
    target = Path(path)
    if not target.is_file():
        raise _relocate_error("missing", "The selected file does not exist.")
    try:
        raw = target.read_bytes()
    except OSError as exc:
        raise _relocate_error("unreadable", f"The selected file cannot be read: {exc}") from exc
    suffix = portable.MODEL_KIND if row["kind"] == MODEL else portable.RESULT_KIND
    try:
        portable.read_container_bytes(raw, suffix)
    except portable.PortableError as exc:
        raise _relocate_error(
            "wrong_kind",
            f"The selected file does not open as the expected document kind: {exc}",
        ) from exc
    actual = sha256(raw).hexdigest()
    recorded = row["sha256"] or ""
    if not recorded:
        raise _relocate_error(
            "no_digest",
            "This entry was saved without a verified file digest. Use Open model… "
            "or Open result… to open the file as a separate document instead of Locating it.",
        )
    if actual != recorded:
        raise _relocate_error(
            "different_file",
            "The selected file contains different contents from this entry. Use Open "
            "model… or Open result… to open it as a separate document; the original "
            "entry is unchanged.",
        )
    canonical_path = canonical(target)
    display = _display(target)
    now = time.time()
    with store.connection(True) as db:
        # Re-read inside the write transaction: a stale tab must never retire a
        # row that changed while the file picker was open.
        current = db.execute("SELECT * FROM documents WHERE id=?", (str(document_id),)).fetchone()
        if current is None:
            raise KeyError("Document not found")
        if current["sha256"] and current["sha256"] != actual:
            raise _relocate_error(
                "changed_binding",
                "This entry changed while the location was being selected. Reload the "
                "dashboard and try again.",
            )
        occupant = db.execute(
            "SELECT * FROM documents WHERE canonical=? AND id<>?",
            (canonical_path, str(document_id)),
        ).fetchone()
        if occupant is not None:
            if occupant["kind"] != current["kind"]:
                raise _relocate_error(
                    "occupied",
                    "That path is registered to a different document kind. Choose the "
                    "matching file, or use Open model… / Open result… for a separate document.",
                )
            # An exact copy may merge only when the occupant has a trustworthy
            # digest and it matches the selected bytes. A stale or different file
            # at the same path must not retire the occupant or absorb its jobs.
            if not occupant["sha256"] or occupant["sha256"] != actual:
                raise _relocate_error(
                    "occupied",
                    "That path is registered to a different file. Choose the matching "
                    "file, or use Open model… / Open result… for a separate document; "
                    "the existing entry and its runs are unchanged.",
                )
            # An exact copy of this binding already owns the path. Keep the row the
            # engineer explicitly located, retire the duplicate, and repoint the
            # duplicate's accepted jobs so nothing becomes undiscoverable.
            db.execute("UPDATE jobs SET document=? WHERE document=?", (str(document_id), occupant["id"]))
            db.execute("DELETE FROM documents WHERE id=?", (occupant["id"],))
        db.execute(
            """UPDATE documents SET path=?,canonical=?,name=?,folder=?,sha256=?,size=?,
               last_used=? WHERE id=?""",
            (
                display,
                canonical_path,
                target.name,
                _folder(display),
                actual,
                len(raw),
                now,
                str(document_id),
            ),
        )
    return document(document_id)


def _document_select(kind, include_archived, before, search):
    clause = []
    params = []
    if kind in (MODEL, RESULT):
        clause.append("kind=?")
        params.append(kind)
    if not include_archived:
        clause.append("archived=0")
    if before is not None:
        clause.append("last_used<=?")
        params.append(float(before))
    if search:
        clause.append("(name LIKE ? OR folder LIKE ? OR path LIKE ?)")
        needle = "%" + search + "%"
        params.extend([needle, needle, needle])
    where = (" WHERE " + " AND ".join(clause)) if clause else ""
    sql = (
        """SELECT id,kind,name,path,folder,sha256,size,source,archived,revision,project,
                  job,generation,input_fingerprint,created,last_used
           FROM documents"""
        + where
    )
    return sql, params


def _draft_select(include_archived, before, search):
    """Unsaved model histories projected to the same columns as file documents.

    The projection lives in SQLite so a page never materializes every draft setup
    in Python and the count does not depend on loading JSON.
    """
    display_name = "COALESCE(json_extract(r.setup,'$.name'),'Untitled model')"
    conditions = [
        "NOT EXISTS (SELECT 1 FROM documents d WHERE d.project=p.id "
        "AND d.kind='model' AND d.path<>'')"
    ]
    params = []
    if not include_archived:
        conditions.extend(["g.archived=0", "p.archived=0"])
    if before is not None:
        conditions.append("r.created<=?")
        params.append(float(before))
    if search:
        conditions.append(display_name + " LIKE ?")
        params.append("%" + search + "%")
    sql = f"""SELECT 'draft-'||p.id AS id,'model' AS kind,{display_name} AS name,
                     '' AS path,'' AS folder,'' AS sha256,NULL AS size,
                     CASE WHEN g.internal=1 THEN 'draft' ELSE 'legacy' END AS source,
                     CASE WHEN g.archived=1 OR p.archived=1 THEN 1 ELSE 0 END AS archived,
                     p.head AS revision,p.id AS project,NULL AS job,NULL AS generation,
                     NULL AS input_fingerprint,r.created AS created,r.created AS last_used
              FROM projects p JOIN revisions r ON r.id=p.head
              JOIN groups g ON g.id=p.group_id
              WHERE """ + " AND ".join(conditions)
    return sql, params


def page(
    *,
    page=1,
    page_size=DEFAULT_PAGE_SIZE,
    kind="all",
    search="",
    include_archived=False,
    before=None,
):
    """One bounded page across file documents and unsaved draft models.

    Filters, ordering and the total are one SQL projection, so only the rows on
    the requested page are materialized, stat'ed and returned. Draft rows are
    counted in SQLite rather than by parsing every setup in Python.
    """
    page = max(1, int(page))
    page_size = max(1, min(MAX_PAGE_SIZE, int(page_size)))
    if kind not in ("all", MODEL, RESULT):
        kind = "all"
    offset = (page - 1) * page_size
    parts = []
    params = []
    if kind in ("all", MODEL, RESULT):
        sql, values = _document_select(kind, include_archived, before, search)
        parts.append(sql)
        params.extend(values)
    if kind in ("all", MODEL):
        sql, values = _draft_select(include_archived, before, search)
        parts.append(sql)
        params.extend(values)
    merged = " UNION ALL ".join(parts)
    with store.connection() as db:
        total, anchor = db.execute(
            "SELECT COUNT(*),MAX(last_used) FROM (" + merged + ")", tuple(params)
        ).fetchone()
        rows = db.execute(
            "SELECT * FROM (" + merged + ") ORDER BY last_used DESC,id ASC LIMIT ? OFFSET ?",
            (*params, page_size, offset),
        ).fetchall()
    total = int(total or 0)
    return {
        "items": [_public(dict(row)) for row in rows],
        "total": total,
        "page": page,
        "page_size": page_size,
        "pages": max(1, (total + page_size - 1) // page_size),
        "kind": kind,
        "anchor": anchor,
    }



def resolve_for_submit(
    revision_id,
    *,
    document_id=None,
    model_path=None,
    model_sha=None,
    output_dir=None,
) -> dict:
    """Verify a saved-model binding and derive the result folder server-side.

    Raises ``ValueError`` with an actionable message for a missing, stale,
    mismatched or unwritable binding. Never trusts a caller-supplied folder.
    """
    book = None
    if document_id:
        book = document(document_id)
        if book["kind"] != MODEL:
            raise ValueError("The selected document is not an .aqmodel model file.")
    elif model_path:
        book = by_path(model_path, MODEL)
        if book is None:
            raise ValueError(
                "This model file is not registered in this installation. "
                "Open it with Open model…, then run the analysis again."
            )
    if book is None:
        raise ValueError(
            "Save the model as an .aqmodel file before running the analysis. "
            "Use Save model and run…."
        )
    path = Path(book["path"])
    if not path.is_file():
        raise ValueError(
            "The saved model file is missing. Locate or reopen it, then run the analysis again."
        )
    try:
        raw = path.read_bytes()
    except OSError as exc:
        raise ValueError(f"The saved model file cannot be read: {exc}") from exc
    current = sha256(raw).hexdigest()
    recorded = book["sha256"]
    if model_sha and model_sha != current:
        raise ValueError(
            "The model file changed after it was opened. Reopen the saved model before running."
        )
    if recorded and current != recorded:
        raise ValueError(
            "The model file changed on disk after it was saved. Reopen or Save As, then run again."
        )
    try:
        evidence = model_evidence(raw)
    except ValueError as exc:
        raise ValueError(f"The saved model file is not readable: {exc}") from exc
    revision = store.revision(str(revision_id))
    saved_setup = Project.model_validate(evidence["setup"]).model_dump(mode="json")
    current_setup = Project.model_validate(revision["setup"]).model_dump(mode="json")
    if saved_setup != current_setup:
        raise ValueError(
            "The saved model file does not contain the current setup. "
            "Save the model, then run the analysis."
        )
    identity = live_identity(revision["id"])
    if identity["mesh_digest"]:
        if not evidence["mesh_digest"]:
            detail = (
                "The saved model file does not include this model's mesh."
                if not evidence["mesh_present"]
                else "The saved model file's mesh has no trusted identity record."
            )
            raise ValueError(
                f"{detail} Save the model again before running so the file matches the "
                "prepared analysis."
            )
        if evidence["mesh_digest"] != identity["mesh_digest"]:
            raise ValueError(
                "The saved model file contains a different mesh than the current model. "
                "Generate and review the current mesh, then save the model again."
            )
    elif evidence["mesh_digest"]:
        raise ValueError(
            "The saved model file contains a mesh that is no longer current. Generate the "
            "mesh, then save the model again."
        )
    if identity["fixture_hash"]:
        if not evidence["fixture_hash"]:
            raise ValueError(
                "The saved model file does not include the reviewed fixed-node selection "
                "that the prepared analysis uses. Save the model again before running."
            )
        if evidence["fixture_hash"] != identity["fixture_hash"]:
            saved_count = evidence["fixture_count"]
            current_count = identity["fixture_count"]
            if saved_count is not None and current_count is not None:
                detail = (
                    f"The saved model file has {saved_count} fixed nodes, but the current "
                    f"review has {current_count}."
                )
            else:
                detail = "The saved model file has an older fixed-node selection."
            raise ValueError(
                f"{detail} Save the model again before running, or reopen Mounting and "
                "review the current selection."
            )
    elif evidence["fixture_hash"]:
        raise ValueError(
            "The saved model file contains a fixed-node selection that is no longer "
            "current. Review Mounting, save the model, then run the analysis."
        )
    fingerprint = _fingerprint_of(evidence)
    if _fingerprint_of(
        {
            "setup": current_setup,
            "mesh_compat": identity["mesh_compat"],
            "mesh_digest": identity["mesh_digest"],
            "fixture_hash": identity["fixture_hash"],
        }
    ) != fingerprint:
        # The evidence checks above already name the concrete mismatch; this is the
        # canonical guard for any remaining difference.
        raise ValueError(
            "The saved model file does not match the current mesh and fixed nodes. "
            "Save the model again before running."
        )
    if book["input_fingerprint"] != fingerprint:
        # Legacy or stale bookkeeping: recompute it from the verified bytes. The
        # saved artifact itself is never rewritten.
        set_fingerprint(book["id"], fingerprint)
    folder = path.parent
    if not folder.is_dir():
        raise ValueError("The model's folder is not available. Locate the model file and retry.")
    if output_dir:
        if canonical(output_dir) != canonical(folder):
            raise ValueError(
                "Results are saved beside the submitted .aqmodel file; a different "
                "output folder is not permitted."
            )
    # Prove the destination is writable now, before the solver consumes time.
    probe = folder / (".aqresult-write-check-" + store.new_id()[:8])
    try:
        probe.write_bytes(b"")
    except OSError as exc:
        raise ValueError(f"The model's folder is not writable: {exc}") from exc
    finally:
        try:
            probe.unlink()
        except OSError:
            pass
    return {
        "id": book["id"],
        "path": str(path),
        "folder": str(folder),
        "sha256": current,
        "fingerprint": fingerprint,
        "revision": revision["id"],
        # The exact file-side evidence the enqueue transaction re-checks against
        # the deck's immutable snapshot.
        "file": {
            "mesh_digest": evidence["mesh_digest"],
            "fixture_hash": evidence["fixture_hash"],
            "fixture_count": evidence["fixture_count"],
        },
    }


def set_fingerprint(document_id, fingerprint):
    """Refresh cached file-side bookkeeping without touching bytes or ordering."""
    with store.connection(True) as db:
        db.execute(
            "UPDATE documents SET input_fingerprint=? WHERE id=?",
            (str(fingerprint), str(document_id)),
        )


def rebind_after_submit(binding, revision_id):
    """Point the document at the exact submitted head without changing bytes."""
    with store.connection(True) as db:
        db.execute(
            "UPDATE documents SET revision=?,project=?,last_used=?,input_fingerprint=? "
            "WHERE id=?",
            (
                str(revision_id),
                store.revision(str(revision_id))["project"],
                time.time(),
                binding.get("fingerprint") or input_fingerprint(revision_id),
                binding["id"],
            ),
        )


def active_run_count() -> int:
    with store.connection() as db:
        return int(
            db.execute(
                """SELECT COUNT(*) FROM jobs WHERE
                   solver IN ('Queued','Preparing','Running','Waiting for license')
                   OR extraction IN ('Queued','Running')"""
            ).fetchone()[0]
        )
