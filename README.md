# Abaqus QOL

[Documentation index](docs/README.md) · [Current agent handoff](agent.md)

## Available simulation workflows

| Model | Setup and result |
|---|---|
| 2D compression | Single or multiple W/S, shared panel motions, signed closing load and optional door pressure |
| 2D holding force | Insertion and Withdrawal between two fixed retaining walls; maximum recorded signed withdrawal reaction |
| 3D Welt W/S followability | Swept partitioned section on a prescribed base guide; deformation and change in peak section height |
| 3D OTR W/S followability | Bonded footprint, fixed floor and moving seating wall; installed shape and change in peak height |

All four reuse the material-region selector. Assign sponge, solid rubber and metal independently; leave genuine cavities unassigned. A filled enclosed insert shares interface nodes with its neighbors. Review actual grades and physical constraints before running. [English workflows](docs/user-guide-en.md) · [日本語の操作手順](docs/user-guide-ja.md)

The illustrated OTR drawing example is 2D compression; it is distinct from 3D OTR followability. Historical extrusion previews remain preview-only. See the dated validation record for the cases actually exercised with Abaqus/Standard 2024 and 2026.

A local engineering workbench for automotive weatherstrip sections. Open a section, select CAD
regions and boundaries, assign materials and mounting, generate a conforming mesh and Abaqus input,
then inspect a run's saved setup, diagnostics and frame-by-frame results.

画面の既定言語は日本語です。英語にも切り替えられます。Abaqus QOL is a local, single-user workbench; the
interface defaults to Japanese and can be switched to English at any time.

Choose the simulation type beside **New model**. **2D compression** supports single and multiple W/S with shared panel motions. **3D Welt W/S followability** extrudes one seal section, bends its base along an arc and tangent, and reports the deformed shape and section height along its length. Partition the XY profile and assign its materials before sweeping. Set profile and lengthwise mesh sizes independently in mm. In run diagnostics, refresh the latest saved frame manually or enable an interval in minutes. The reference part was inspected with NX 2306 and the 3D runs used Abaqus/Standard 2026. [Welt operating instructions](docs/user-guide-en.md#3d-welt-ws-followability) · [日本語手順](docs/user-guide-ja.md#3d-ウェルト-ws-追従性)

> Abaqus QOL is an independent internal tool. It is not affiliated with, endorsed by or supported by
> Dassault Systèmes. "Abaqus" is a trademark of its owner and is used here only to describe the
> solver format this tool reads and writes.

## Internal client checkout

Clone the client’s private release repository on first installation. For updates, let active jobs finish, close the workbench from its launcher window, and run the following commands in the checkout. The first installation prerequisites are listed below.

~~~powershell
git pull --ff-only
.\start-abaqus-qol.cmd
~~~

If the update changes Python requirements or the npm lockfile, refresh the affected dependencies before starting: `.\.venv\Scripts\python.exe -m pip install -r requirements.txt` and `npm --prefix apps/web ci`, respectively. Use `.\start-abaqus-qol.cmd --rebuild` to force a fresh frontend build.

## Start on Windows

Double-click `create-abaqus-lite-shortcut.cmd` once to build `Abaqus-Lite.exe` and add **Abaqus-Lite** to your Windows desktop. The shortcut starts the workbench and checks the current branch’s configured GitHub upstream. It applies fast-forward updates, preserves local edits, and uses the local checkout when offline. If an analysis is active, the launcher keeps that session open. Open the shortcut again after the analysis finishes to apply the update. `Abaqus-Lite.exe --no-update` starts directly from disk.

The shortcut follows the configured upstream; it does not switch branches or repositories. A client tracking `origin/main` only receives commits published to that repository’s `main`. A shortcut to the batch file needs `--update`, and a browser bookmark never updates the checkout. If the EXE still opens an older version, let jobs finish and inspect the launcher console for a deferred update or fetch/merge error. In the client checkout, `git branch -vv` shows the tracked branch and `git remote -v` shows the repository. Missing Git, offline/authentication failures, conflicting local edits, or a diverged branch leave the local version in place; the updater never force-resets client changes. Recreate an old shortcut with `create-abaqus-lite-shortcut.cmd` after updating the checkout.

You can also double-click **`start-abaqus-qol.cmd`**. With Python 3.11+ and Node.js
installed, the first launch creates the repository environment, installs the pinned dependencies,
builds the browser bundle, starts the workbench and its worker, waits until `/api/health` reports
ready, and opens the default browser. A second double-click reuses the running instance. If a
prerequisite is missing, or the port belongs to another application, the launcher prints exactly what
to do. No execution-policy change and no login are required.

To set it up manually instead:

~~~powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
npm --prefix apps/web ci
npm --prefix apps/web run build
.\.venv\Scripts\python scripts/serve.py
~~~

Useful launcher flags: `--port 8766` (different port), `--no-browser`, `--rebuild` (force a browser
rebuild), `--prepare` (prepare the environment and exit).

### Matched browser and API releases

`npm --prefix apps/web run build` now publishes a content-addressed release into
`apps/web/releases/<id>/` and records `apps/web/dist/release.json`. The API resolves that manifest
once at startup and serves only that directory, so building a newer release never replaces the files a
running instance is using. `/api/health` reports the pinned release, its entry asset, the API
generation (`api`) and the data-directory identity (`data`).

A tab compares the release it actually loaded with `/api/health`. If the pair is incompatible it shows
one recovery message: **Reload** for a stale tab, or close the workbench and start it again from
`start-abaqus-qol.cmd` when the API generation differs. Model creation, import, deck preparation and
submission stay disabled until the pair matches. The API also rejects a *write* that identifies itself
from a different release or API generation (HTTP 409), and an unidentified script keeps the older
contract.

One data directory has one owner. A second API/worker pair on another port pointing at the same
`SEAL_DATA` is refused before it can claim a job, with the owning PID and port in the message; use a
separate `SEAL_DATA` for an independent test instance. `--takeover` stops the old instance only when
no job is active **and** the running job list was readable.

Open [the local workbench](http://127.0.0.1:8765). The command starts FastAPI, serves the built UI
and starts an independent worker. Close the browser freely. Press **Ctrl+C** in the serving terminal
to stop the API and let the worker finish its current operation. Queued work resumes at the next
start. The database and artifacts stay in `%LOCALAPPDATA%\SimplifyAbaqus` — the directory keeps its
original name so existing installations keep their projects.

## First run

Open **Dashboard → New model** (ダッシュボード → 新規モデル). The model opens at **Import** with an empty drawing. For an import exercise, select the [public example DXF](examples/hollow-section.dxf).

1. **Import** the section DXF or DWG. Geometry uses millimetres. The reader converts other recognised units once, including inches at 25.4 mm/in. A missing or unitless header uses mm and the import records which assumption it made. Review the source, dimensions and closed regions.
2. In **Components**, assign the seal and door roles and the participating body panel if applicable. In **Materials**, assign a registered library material to each filled region. Create or edit definitions on the top-level Materials page. Assignments pin the version used by the model.
3. **Mesh → Generate mesh**, inspect element quality and counts, then select fixed weatherstrip nodes in **Mounting**. Wait for the saved node count. Regenerating the mesh requires a fresh fixture review.
4. Set pair friction in **Contact**. In **Motion**, check each panel's stroke, angle and duration, preview its path and check reporting width and requested outputs. A body participating alongside the door produces Body seating followed by Closing. Valid changes save automatically to the local revision.
5. Open **Results → Prepare input deck**. Inspect the prepared INP, set run name and CPU count, and check the destination. **Save model and run…** requests the first `.aqmodel` name and folder. For an already saved model use the Run button. Submission uses the reviewed deck and the result file is published beside the submitted model.
6. Open the run from **Results** or the Dashboard. Inspect solver, extraction and file-publication status. After extraction, choose a step and frame, read units and field location, probe by instance and label, and inspect the force and pressure curves. Reopen a portable `.aqresult` with **Open result…**. Historical DEMO and partial results carry their own labels.

The Dashboard pages **File documents** and **Simulation runs** independently, ten entries per page. **Open model…** opens a portable file. The run's **Setup** action opens its submitted revision read-only. Use **Duplicate setup** for an independent editable model. **Show archived** includes archived entries. Archive and permanent deletion remain available through the management API.

### Operator workflows

**Change travel and rerun with the same mounting.** Edit the stroke or direction in Motion and wait for autosave. In Results, prepare a new deck from the compatible mesh and reviewed fixed nodes, then submit. The earlier run keeps its own setup and artifacts.

**Intentionally regenerate the mesh and review the fixed nodes again.** Open Mesh and choose
Generate mesh. When a reviewed fixture exists, the app names how many fixed nodes are affected and
requires **Regenerate** or **Cancel**. Cancel leaves everything untouched; a successful regeneration
starts with zero reviewed nodes, so Mounting must be reviewed before a deck is prepared.

**Paste laboratory data safely.** In Materials, open a hyperfoam card's test data and choose **Paste
table data**. The paste is parsed into a review, not applied directly: a documented header row and
blank lines are accepted, every data row must have exactly three finite values (stress, axial strain,
lateral strain), and any malformed non-blank row is listed with its source row number. **Apply** stays
disabled while a rejection exists, **Cancel** leaves the saved card untouched, and the accepted rows
are shown on a preview curve before they are committed.

**Correct an invalid number.** Type the value and leave the field; the invalid text stays visible with
a field-specific message, and Save, Generate mesh, Prepare and Submit stay disabled. A **cleared
required field is invalid** — it is never treated as “unchanged” and never saves the previous value.
Press **Escape** to restore the saved value deliberately, or correct the value. Leaving the step with
an invalid draft is refused so the edit is not silently discarded.

## Abaqus only, with identifiable history

New submissions run Abaqus/Standard. The execution-mode and synthetic-scenario selectors are gone.
An explicit `DEMO` submission returns an actionable validation error and queues nothing; a queued
legacy DEMO job is retired with a written diagnostic instead of being converted or relaunched.
Historical DEMO rows, result views, exports and their `DEMO — synthetic results, not an Abaqus
analysis.` label remain readable. DEMO output must never be used as engineering evidence.

## Configuration

Optional variables are read from the process environment at startup. Submissions are Abaqus-only;
a missing launcher is reported in Diagnostics and in the Results submission controls before anything is queued.

~~~powershell
# Data directory. SEAL_DATA wins when both are set (documented precedence).
$env:SEAL_DATA = 'C:\SealWorkbench\data'          # legacy name, still supported
$env:ABAQUS_QOL_DATA = 'C:\SealWorkbench\data'    # newer alias

# Abaqus launcher. SIMPLIFY_ABAQUS_LAUNCHER wins when both are set.
$env:SIMPLIFY_ABAQUS_LAUNCHER = 'C:\SIMULIA\Commands\abq2024.bat'
$env:ABAQUS_QOL_LAUNCHER = 'C:\SIMULIA\Commands\abq2024.bat'

# Optional ODA converter, needed only for the optional DXF round-trip tooling.
$env:SEAL_ODA = 'C:\path-to-installed-ODA\ODAFileConverter.exe'
$env:ABAQUS_QOL_ODA = 'C:\path-to-installed-ODA\ODAFileConverter.exe'
~~~

Set only the options you use. The data path must be on a local disk. Native DXF and DWG import needs
no ODA installation; the DWG reader reports exactly which packaged component is missing if the
helper is incomplete. The Results submission controls request real solver execution. The worker checks the explicit launcher override first, then searches known launcher names on PATH and in local SIMULIA directories. Direct solver runs use the installation's solver license.
[Abaqus adapter and troubleshooting](integrations/abaqus/README.md) ·
[configuration and recovery](docs/migration-and-recovery.md)

For frontend development, use a disposable local `SEAL_DATA` folder in both Python terminals. The example uses port 8765, so check that the operator instance is stopped before using that port. Run the API, worker and Vite in three repository-root terminals. Vite proxies API requests through loopback.

~~~powershell
.\.venv\Scripts\python -m uvicorn services.api.main:app --host 127.0.0.1 --port 8765
.\.venv\Scripts\python -m services.worker
npm --prefix apps/web run dev
~~~

## Verify

~~~powershell
.\.venv\Scripts\python -m pytest -q
npm --prefix apps/web run test:i18n
npm --prefix apps/web run test:encoding
npm --prefix apps/web run typecheck
npm --prefix apps/web run build
npm --prefix apps/web run test:browser
~~~

The Playwright suite starts its own API and worker on port 8876 with disposable local data and a
license-free launcher double at the solver/extractor boundary. It uses installed Edge, an executable
specified with `SEAL_BROWSER`, or Playwright Chromium. If neither browser is installed, run
`npx playwright install chromium` from `apps/web`. Regenerate the checked-in TypeScript API contract
after schema changes with `.\.venv\Scripts\python scripts/schema.py`.

For the optional installed-runtime test, set `SIMPLIFY_ABAQUS_TEST_LAUNCHER` to the Abaqus 2024
launcher and run pytest. It creates and reads a manufactured ODB using `abaqus python` and submits no
solver job.

## Documentation

- [Local MCP server for drawing setup, meshing and analysis](integrations/mcp/README.md)

| Document | Contents |
|---|---|
| [AGENTS.md](AGENTS.md) | Repository conventions, entry points and regression commands for contributors |
| [agent.md](agent.md) | Release verification and open items |
| [社内用・解析操作手順書（PDF）](docs/manual/internal/simulation-guide-ja.pdf) · [編集用 Word 原本](docs/manual/internal/simulation-guide-ja.docx) | OTR の材料分割、固定節点、解析実行と結果確認。付録に APLR の例を収録 |
| [docs/user-guide-ja.md](docs/user-guide-ja.md) | 日本語ユーザーガイド |
| [docs/user-guide-en.md](docs/user-guide-en.md) | English user guide |
| [docs/architecture.md](docs/architecture.md) | Components, data flow, state ownership |
| [docs/engineering-validation.md](docs/engineering-validation.md) | Executed cases, numerical measurements, solver provenance and validation limits |
| [docs/migration-and-recovery.md](docs/migration-and-recovery.md) | Data location, backup, restore, unknown-job recovery, rollback |
| [docs/release-checklist.md](docs/release-checklist.md) | Release gates and CI checks |
| [docs/implementation-report.md](docs/implementation-report.md) | Latest 2D delivery report and reported verification results |
| [docs/engineering.md](docs/engineering.md) | Detailed engineering and operations notes |

## Milestone status

Real paths include clean-DXF import, analytic CAD reconstruction, Gmsh/OCC meshing, INP generation,
immutable revisions, durable jobs, project grouping, read-only ODB extraction, a projected
door-response export, and a mesh-first fixture workflow: generate the mesh, box-select the fixed
weatherstrip nodes on the actual mesh, prepare the deck from that mesh, and submit. Mesh identity is
separate from the analysis revision, so a motion or friction edit reuses the mesh while a geometry or
mesh-control change forces fixture review.

The validation record includes licensed Abaqus/Standard 2024 synthetic door-only, oblique two-panel and bonded-partition cases. It records solver/extraction status, warnings, mesh and deck hashes, force basis and saved measurements for each case. The supported 2D workflow includes region partitioning, in-plane panel motion and independent friction coefficients. Physical correlation and mesh/time sensitivity require separate evidence for the setup of interest. [Engineering validation record](docs/engineering-validation.md)

New submissions use Abaqus. The Welt workflow generates and solves a 3D solid mesh. Older extrusion-preview models retain their original behavior. The illustrated manual is for the internal client audience. Earlier Git revisions contain proprietary CAD backups.
