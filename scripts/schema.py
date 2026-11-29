"""Regenerate the browser contract from the same models served by FastAPI."""

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from services.api.main import app  # noqa: E402 - run directly from the repository.

web = ROOT / "apps/web"
schema = app.openapi()
# TypeScript has no regex-constrained index signatures. Pydantic still checks CAD IDs.
for model in schema["components"]["schemas"].values():
    for prop in model.get("properties", {}).values():
        patterns = prop.get("patternProperties", {})
        if len(patterns) == 1 and "additionalProperties" not in prop:
            prop["additionalProperties"] = next(iter(patterns.values()))
with tempfile.TemporaryDirectory(prefix="abaqus-qol-schema-") as scratch_dir:
    scratch = Path(scratch_dir) / "openapi.json"
    output = Path(scratch_dir) / "generated.ts"
    scratch.write_text(json.dumps(schema), encoding="utf-8")
    # The generator writes its argument into the scratch directory; the final
    # file is replaced by this process so a restricted child process needs no
    # write access to the source tree.
    subprocess.run(
        [
            "node",
            str(web / "node_modules/openapi-typescript/bin/cli.js"),
            str(scratch),
            "--output",
            str(output),
            "--default-non-nullable",
            "true",
        ],
        check=True,
    )
    shutil.copyfile(output, web / "src/generated.ts")
