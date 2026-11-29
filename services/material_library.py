"""Global, versioned material library.

Definitions live here as immutable versions. A model revision stores its own
material snapshot (plus an optional ``library_id``/``library_version`` pin), so
editing a library material never rewrites a saved revision and a historical run
never changes. Importing legacy model cards always creates an explicit library
entry; names are never used to merge distinct cards.
"""

from __future__ import annotations

import json
import time

from packages.engineering.model import Material, Project
from services import store

CARD_FIELDS = (
    "model",
    "color",
    "density",
    "young",
    "poisson",
    "c10",
    "d1",
    "test_data",
    "family",
    "hyperfoam",
    "hyperelastic",
    "viscoelastic",
    "plastic",
    "mullins",
    "thermal",
)

# A card is stored twice: the legacy scalar columns keep older readers and
# queries working, and ``properties`` holds the canonical card so a faithful CAE
# law round-trips without loss. Reads prefer ``properties``.
LEGACY_KEYS = (
    "model",
    "color",
    "density",
    "young",
    "poisson",
    "c10",
    "d1",
    "test_data",
    "family",
)


def canonical_card(card: dict) -> dict:
    return {field: card.get(field) for field in CARD_FIELDS}


def _same_card(left: dict, right: dict) -> bool:
    return canonical_card(left) == canonical_card(right)


def _legacy_card(row) -> dict:
    return {
        "model": row["model"],
        "color": row["color"],
        "density": row["density"],
        "young": row["young"],
        "poisson": row["poisson"],
        "c10": row["c10"],
        "d1": row["d1"],
        "test_data": json.loads(row["test_data"]),
        "family": row["family"] if "family" in row.keys() and row["family"] else "polymer",
        "hyperfoam": None,
        "hyperelastic": None,
        "viscoelastic": None,
        "plastic": None,
        "mullins": None,
        "thermal": None,
    }


def _stored_card(row) -> dict:
    stored = row["properties"] if "properties" in row.keys() else None
    if stored:
        try:
            card = json.loads(stored)
        except ValueError:
            card = None
        if isinstance(card, dict):
            return {**(_legacy_card(row)), **canonical_card(card)}
    return _legacy_card(row)


def _version_row(row) -> dict:
    return {
        "version": int(row["version"]),
        "card": _stored_card(row),
        "source": json.loads(row["source"]) if "source" in row.keys() and row["source"] else None,
        "created": row["created"],
        "note": row["note"],
    }


def _latest(db, library_id):
    return db.execute(
        "SELECT * FROM material_versions WHERE library_id=? ORDER BY version DESC LIMIT 1",
        (str(library_id),),
    ).fetchone()


def _summary(db, row, usage_count=0):
    latest = _latest(db, row["id"])
    count = db.execute(
        "SELECT COUNT(*) FROM material_versions WHERE library_id=?", (row["id"],)
    ).fetchone()[0]
    return {
        "id": row["id"],
        "name": row["name"],
        "archived": bool(row["archived"]),
        "created": row["created"],
        "updated": row["updated"],
        "current_version": row["current_version"],
        "version_count": count,
        "usage_count": usage_count,
        "card": _version_row(latest)["card"] if latest else None,
    }


def usage(library_id):
    """Every saved revision that pins this library material."""
    with store.connection() as db:
        rows = db.execute(
            """SELECT r.id AS revision, r.project, r.number,
                      json_extract(r.setup,'$.name') AS model_name,
                      json_extract(m.value,'$.id') AS material_id,
                      json_extract(m.value,'$.library_version') AS pinned_version
               FROM revisions r, json_each(r.setup,'$.materials') m
               WHERE json_extract(m.value,'$.library_id')=?""", (str(library_id),)
        )
        return [dict(row) for row in rows]


def list_materials(query="", include_archived=False):
    with store.connection() as db:
        rows = db.execute(
            "SELECT * FROM material_library ORDER BY name COLLATE NOCASE, created"
        ).fetchall()
        # Count pins for the whole library in one scan. CAD revisions can be
        # several MB each and the workspace opens this picker during editing.
        counts = dict(db.execute(
            """SELECT json_extract(m.value,'$.library_id') AS pin, COUNT(*)
               FROM revisions r, json_each(r.setup,'$.materials') m
               WHERE json_extract(m.value,'$.library_id') IS NOT NULL GROUP BY pin"""
        ))
        result = []
        for row in rows:
            if row["archived"] and not include_archived:
                continue
            if query and query.casefold() not in row["name"].casefold():
                continue
            result.append(_summary(db, row, counts.get(row["id"], 0)))
    return result


def get(library_id):
    with store.connection() as db:
        row = db.execute(
            "SELECT * FROM material_library WHERE id=?", (str(library_id),)
        ).fetchone()
        if row is None:
            raise KeyError("Material not found")
        versions = [
            _version_row(item)
            for item in db.execute(
                "SELECT * FROM material_versions WHERE library_id=? ORDER BY version",
                (str(library_id),),
            ).fetchall()
        ]
        pins = usage(library_id)
        summary = _summary(db, row, len(pins))
    return {**summary, "versions": versions, "usage": pins}


def _insert_version(db, library_id, card, note, source=None):
    version = (
        db.execute(
            "SELECT COALESCE(MAX(version),0)+1 FROM material_versions WHERE library_id=?",
            (str(library_id),),
        ).fetchone()[0]
    )
    canonical = canonical_card(card)
    db.execute(
        "INSERT INTO material_versions(library_id, version, model, color, density, young, "
        "poisson, c10, d1, test_data, created, note, family, source, properties) "
        "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (
            str(library_id),
            version,
            canonical["model"],
            canonical["color"],
            None if canonical.get("density") is None else float(canonical["density"]),
            None if canonical.get("young") is None else float(canonical["young"]),
            None if canonical.get("poisson") is None else float(canonical["poisson"]),
            None if canonical.get("c10") is None else float(canonical["c10"]),
            None if canonical.get("d1") is None else float(canonical["d1"]),
            json.dumps(canonical.get("test_data") or [], separators=(",", ":")),
            time.time(),
            note,
            canonical.get("family") or "polymer",
            json.dumps(source, sort_keys=True, ensure_ascii=False) if source else None,
            json.dumps(canonical, sort_keys=True, ensure_ascii=False),
        ),
    )
    db.execute(
        "UPDATE material_library SET current_version=?, updated=? WHERE id=?",
        (version, time.time(), str(library_id)),
    )
    return version


def create(name, card, note="", source=None):
    library_id = store.new_id()
    now = time.time()
    with store.connection(True) as db:
        db.execute(
            "INSERT INTO material_library VALUES (?,?,?,?,?,?)",
            (library_id, name, 0, now, now, 1),
        )
        _insert_version(db, library_id, card, note, source)
    return get(library_id)


def update(library_id, name=None, card=None, note="", source=None):
    with store.connection(True) as db:
        row = db.execute(
            "SELECT * FROM material_library WHERE id=?", (str(library_id),)
        ).fetchone()
        if row is None:
            raise KeyError("Material not found")
        if row["archived"]:
            raise store.Conflict("Restore this material before editing it.")
        latest = _latest(db, library_id)
        if name is not None:
            db.execute(
                "UPDATE material_library SET name=?, updated=? WHERE id=?",
                (name, time.time(), str(library_id)),
            )
        if card is not None and (
            not _same_card(_version_row(latest)["card"], card) or source is not None
        ):
            _insert_version(db, library_id, card, note, source)
    return get(library_id)


def duplicate(library_id, name=None):
    source = get(library_id)
    return create(name or source["name"][:150] + " · copy", source["card"], "Duplicated")


def set_archived(library_id, archived):
    with store.connection(True) as db:
        row = db.execute(
            "SELECT * FROM material_library WHERE id=?", (str(library_id),)
        ).fetchone()
        if row is None:
            raise KeyError("Material not found")
        db.execute(
            "UPDATE material_library SET archived=?, updated=? WHERE id=?",
            (1 if archived else 0, time.time(), str(library_id)),
        )
    return get(library_id)


def import_from_revision(revision_id, material_ids=()):
    """Create an explicit library entry for selected model-local cards.

    Existing pins are returned unchanged. Cards are never merged by name; each
    newly imported card becomes a separate library material.
    """
    revision = store.revision(revision_id)
    setup = Project.model_validate(revision["setup"])
    wanted = set(material_ids)
    result = []
    for card in setup.materials:
        if wanted and card.id not in wanted:
            continue
        if card.library_id:
            result.append(
                {
                    "material_id": card.id,
                    "library_id": card.library_id,
                    "version": card.library_version or 1,
                    "existing": True,
                }
            )
            continue
        payload = card_payload(card)
        created = create(
            card.name,
            payload,
            f"Imported from revision {revision_id} ({revision['number']})",
        )
        result.append(
            {
                "material_id": card.id,
                "library_id": created["id"],
                "version": created["current_version"],
                "existing": False,
            }
        )
    return result


def card_payload(material: Material) -> dict:
    """The library card payload of a model material, faithful to its law."""
    return {
        "model": material.model,
        "color": material.color,
        "density": material.density,
        "young": material.young,
        "poisson": material.poisson,
        "c10": material.c10,
        "d1": material.d1,
        "test_data": [list(row) for row in material.test_data],
        "family": getattr(material, "family", "polymer"),
        "hyperfoam": (
            material.hyperfoam.model_dump(mode="json") if material.hyperfoam else None
        ),
        "hyperelastic": (
            material.hyperelastic.model_dump(mode="json") if material.hyperelastic else None
        ),
        "viscoelastic": (
            material.viscoelastic.model_dump(mode="json") if material.viscoelastic else None
        ),
        "plastic": material.plastic.model_dump(mode="json") if material.plastic else None,
        "mullins": material.mullins.model_dump(mode="json") if material.mullins else None,
        "thermal": material.thermal.model_dump(mode="json") if material.thermal else None,
    }


def definition_for_material(material: Material) -> dict:
    """The library card payload of a model material snapshot."""
    return card_payload(material)


def cae_sources():
    """Distinct CAE source libraries referenced by registered versions."""
    with store.connection() as db:
        rows = db.execute(
            "SELECT library_id, source FROM material_versions WHERE source IS NOT NULL"
        ).fetchall()
    sources = {}
    for row in rows:
        try:
            source = json.loads(row["source"])
        except ValueError:
            continue
        digest = source.get("sha256")
        if not digest:
            continue
        entry = sources.setdefault(
            digest,
            {
                "sha256": digest,
                "file": source.get("file", ""),
                "materials": [],
            },
        )
        entry["materials"].append(row["library_id"])
    return list(sources.values())
