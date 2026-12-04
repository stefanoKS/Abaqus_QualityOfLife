# Abaqus QOL release status

## Welt XY section and von Mises results · 2026-12-04

The result export now cuts the selected deformed frame on global XY at Z = 0 and retains profile cavities. Every freshly prepared Welt deck requests integration-point stress, including from older models. A displacement-only result can export its XY section immediately. To obtain a measured stress contour for that model, prepare a fresh deck and rerun it. The next engineering check is to compare local seal measurements against the solved profile when those measurements become available. [Licensed verification](docs/engineering-validation.md#deformed-xy-section-and-integration-point-stress--4-december-2026)

The full Python suite passed 566 tests with 32 skips. The production build, typecheck, translation parity and encoding checks passed. In the complete browser run 211 tests passed and 19 skipped. Two original OTR drawing checks encountered absent local fixtures. After adding the same missing-fixture handling used for APLR, both reported a skip on rerun. The licensed result also passed a separate Chromium open, stress selection, field switch and XY export check. NX 2306 reopened the downloaded DXF with both closed contours on Z = 0.

## Abaqus-Lite desktop launcher and artwork · 2026-12-04

Run `create-abaqus-lite-shortcut.cmd` from the checkout to compile the Windows executable and install the current user's desktop shortcut. This PC has both. The desktop entry checks the checked-out branch's upstream, fast-forwards compatible updates, and starts the existing checkout if the remote is unavailable. A busy workbench retains its running code. Pending dependency changes are installed by the normal bootstrap. The executable and browser both use the violet mark supplied by the user. The source is `apps/web/assets/Abaqus-Lite.svg`. Regenerate the multi-size Windows resource with `node scripts/windows/build-icon.cjs` after changing that artwork. The browser title and visible wordmark are Abaqus-Lite. The API keeps its existing product identifier.

All 40 targeted updater/startup tests passed, including a real Windows checkout advancing to a new commit and launching its updated code. All 20 focused brand, language, isolation, Welt and file-workflow browser checks passed. The production build, typecheck, translation and encoding checks passed. The installed executable fetched from GitHub and started the matching release on port 8765 after verifying the workbench was idle. The live header and tab used the source artwork and all nine icon sizes from 16 to 256 px were embedded in the executable. For a new PC, install from a clone that contains these launcher sources.

On the supplied profile at the new mesh defaults, all 1,938 BASE nodes were within 7 × 10⁻¹¹ mm of Y=0. The deck applies `BASE, 2, 2`. The 102 origin-line guide nodes also receive the X/Z path conditions, and the 556 original Z=0 section nodes have XY mirror symmetry.

## Welt defaults and Windows model saving · 2026-12-04

New Welt models start at a 40° final tangent, 50 mm bend radius, 1 mm XY profile mesh and 1 mm maximum lengthwise spacing. The creation route sets these values. Reopening a portable model uses its stored settings. The supplied two-material profile, checked at the new defaults over 100 mm, produced 102 stations, a maximum interval of 0.99167 mm, 56,712 nodes and 47,975 elements. Mesh and input-deck preparation completed.

First Save, Save As and first Save and Run use the native desktop Save As dialog. On Windows it combines folder navigation and the .aqmodel filename. Bound Save and Ctrl+S write to the current file. Cancelling drops the pending action. An existing destination confirmed in Explorer carries its SHA-256 into the write so a later edit still triggers the conflict check.

The native Windows check exercised Japanese paths, suffix completion, cancellation and overwrite confirmation. Chromium exercised workspace and Dashboard saving, model reopening, external-edit protection, Save and Run, and both Welt mesh controls. The full Python suite passed 556 tests with 32 skipped. The additional browser run passed 36 tests with one skipped. Schema generation, typecheck, production build, both translation dictionaries and encoding checks passed. The verified build started on port 8765 using the existing database after all 50 recorded jobs were terminal. Two additional browser cases require the original local `examples/OTR.dwg` and `examples/OTR_single.dwg`. Restore those drawings locally to rerun `otr-workflow.spec.ts`.

## Welt end-face symmetry and CAD export · 2026-12-04

Welt decks now apply `ZSYMM` to the original XY face (Z = 0). Existing meshes can be reused. Prepare a fresh deck when a saved model has a deck from before this change. Run results offer a solid STL and a DXF intersection with global Y = 0 at actual displacement scale for the displayed frame. Runs with documented XY symmetry can also export a joined mirrored shape. The setup draws the arc, radius and tangent direction on XZ. Height still follows the original XY material sections and measures their deformed Y span.

The supplied two-material seal completed a fresh local Abaqus/Standard 2026 solve and extraction. Chromium exported the final frame from the reopened result. NX 2306 independently imported all four downloads. The full Python suite passed 555 tests with 32 skipped. All 17 focused Chromium tests passed, along with schema regeneration, typecheck, translation, encoding and the production build. The model, result and CAD samples are in `.local/welt-symmetry-d918c6c/`. [Numerical checks and job identifiers](docs/engineering-validation.md#welt-xy-symmetry-and-geometry-export--4-december-2026)

The next engineering comparison is a measured installed seal using its production material law. The half-model symmetry condition assumes the installation on the opposite side is the reflection of the modeled guide.

## Welt mesh sizing, profile preparation and refresh · 2026-12-03

Welt component and material stages edit the original XY profile. The swept mesh shares nodes along partitions. Set the nominal cross-sectional size, edge overrides and the longitudinal maximum in mm, or reopen an older subdivision-count model. Run diagnostics opens in manual refresh mode. Users can enable an interval in whole minutes. The reader opens a running ODB read-only and final publication remains worker-owned.

NX 2306 opened the supplied reference part. Two native Abaqus/Standard 2026 runs on the partitioned drawing completed with the 1.0 mm section and 2.8 mm lengthwise settings. The verified model/result pair is in `.local/welt-supplied-profile-40f5d32/models/`. Next engineering check: assign the measured production compounds and compare the saved station heights against an installed seal at the same locations. [Measured frames and job IDs](docs/engineering-validation.md#partitioned-welt-profile-and-running-frame-verification)

Regression checks passed for 547 Python tests (32 skipped), schema regeneration, translation parity, encoding, TypeScript and the production build. The full Chromium run passed 210 tests, skipped 19 and failed at file selection for two missing proprietary fixtures, `examples/OTR.dwg` and `examples/OTR_single.dwg`. On the final build, the 22 focused browser checks passed, with one optional native fixture skipped. These cover the XY split, distinct material assignments, local and global section sizing, axial size/count switching, swept mesh generation, manual/three-minute refresh, layout and single/two-panel motion. The supplied Welt model and result reopened and the station CSV matched the archived bytes.

## 3D Welt W/S followability · 2026-12-03

The dashboard now creates either a 2D compression model or a 3D Welt followability model. Welt uses one XY section, a swept solid mesh, a Y-constrained base, a guide through the origin and a static Abaqus installation step. Open a saved result to inspect the deformed exterior, height versus developed length and the station CSV. [Engineer’s guide](docs/user-guide-en.md#3d-welt-ws-followability) · [Licensed runs and mesh sensitivity](docs/engineering-validation.md#3d-welt-ws-followability--3-december-2026)

The supplied section completed at 1.3 mm / 24 intervals and 1.0 mm / 36 intervals on Abaqus/Standard 2026. Both portable deliverables are under the isolated `.local/` data directories. All guide, base and section-height checks used the native ODBs. Next engineering slice: repeat the finer case with the actual compound and installed extrusion length, compare measured heights at identified stations, and repeat on Abaqus/Standard 2024 if that release is a delivery requirement. NX 2306 subsequently opened the supplied reference part and confirmed these dimensions.

The checked finer model and result are in `.local/welt-supplied-verified-b2e9175/models/` (job `33ff0213-965c-451d-b0d4-88f90809b065`).

The full Python suite passed 539 tests with 32 skipped. The schema regeneration, translation parity, encoding, TypeScript and production build checks passed. In Chromium, the full run passed 206 tests, skipped 19 and reported three failures. A short-window layout check took its initial measurement before readiness had settled. After synchronizing it with the existing viewport readiness hook, all 17 tests in the layout, solid-scene and Welt selector rerun passed. The two remaining OTR workflows require the absent proprietary `examples/OTR.dwg` and `examples/OTR_single.dwg`.

The client installs and updates from a private Git repository. See the [Windows startup and update instructions](README.md#internal-client-checkout). The maintained 手順書 has a [14-page Japanese PDF](docs/manual/internal/simulation-guide-ja.pdf), an [editable Word master](docs/manual/internal/simulation-guide-ja.docx) and 20 replacement figures.

## Single W/S and 20-plus compatibility · 2026-12-03

All six licensed synthetic cases completed on the local Abaqus/Standard 2026 installation. Coverage includes one W/S with and without a body, 20 W/S with one continuous door, 20 with separate doors with and without bodies, and 24 with 24 doors and 24 bodies. Each mount remained fixed. Native ODB comparison covered all exported force samples, step-end reference motions, final geometric-node displacements and recorded final nodal pressures. See the [case matrix and job IDs](docs/engineering-validation.md#single-set-compatibility-and-20-to-24-weatherstrips--3-december-2026). The largest verified result and all-component ZIP are under `.local/scale-24-1-b42767/`.

Single-set results with recorded per-step panel identity now support the same ZIP. Individual deformation images fit each component. A Chromium run reopened all six portable results and verified the downloaded component selection. Full Python regression passed 530 with 32 skipped. The subsequently added 24-set deck/fixture/metadata regression passed in the eight-test multi-component suite. Focused browser regressions passed eight with eight skipped. Translation parity, encoding, TypeScript and the release build passed.

Next verification slice is to repeat the 24-set fixture on the target 2024 solver, then compare selected closing-force and pressure samples on a finer mesh for a representative production section. Only the 2026 launcher was found in the local installation. A shared rigid door provides one force history across its strips.

## Shared-motion compression and batch export · 2026-12-03

The working tree supports several fixed weatherstrips, rigid doors and rigid bodies in one plane-stress assembly. Door profiles share their Closing motion. Body profiles share their seating motion and hold during Closing. Instance-qualified fixture nodes, contact profiles, panel histories and field-frame exports survive portable reopen. [Measured synthetic cases](docs/engineering-validation.md#multiple-weatherstrips-and-shared-panel-motions--3-december-2026) · [English guide](docs/user-guide-en.md) · [日本語ガイド](docs/user-guide-ja.md)

The local Abaqus/Standard 2026 oblique example is under `.local/multi-b02955455d/models/`. Open `Shared-compression.aqmodel` or its sibling result. The verified all-component export is `.local/shared-compression-oblique.zip`. Both groups move at −120°. The two door reactions total 751.392389 N at a represented width of 100 mm.

Verification covered the API/worker/solver/extractor path, native ODB values, model/result reopen, browser rectangle selection on both strips, individual panel graphs and a selected-component ZIP download. The full Python run passed 526 with 31 skipped, including a pass on the opt-in manufactured ODB check. Two additional no-body/held-body regression cases passed in the four-test multi-component suite. Translation parity, encoding, TypeScript and build passed. The Chromium browser run passed 206 and skipped 19. Two OTR workflow tests failed during file selection because `examples/OTR.dwg` and `examples/OTR_single.dwg` were absent. The focused browser rerun passed all 15.

Next verification slice: run the synthetic oblique model on the target Abaqus/Standard 2024 installation, then repeat at a finer mesh with a chosen force or pressure tolerance. For the proprietary browser regressions, supply the exact OTR drawings identified in the validation record. The licensed 2026 cases used separated strips with individual mounts. Production-section correlation and contacting strip-to-strip response still need evidence.

## Meshing review · 2026-11-30

The saved-model replay and inversion fallback were independently reproduced. Two additional regressions exposed false acceptance near an opposing wall and at a zero-thickness pinch. The checker now measures each edge in both directions against its CAD owner, uses the source interval on a simplified span, and checks the assembled FE material contours and included rigid profiles. The acceptance limit remains 0.02 mm.

Saved 0.5 mm job `e020c3e0-8df6-4c00-bcbd-93bf70499041` completed on its first attempt with 2,514 nodes and a maximum error of 0.011081 mm. The expanded measurement record changed the mesh file digest to `6c01c794…`. Original nodes, elements and ownership match the earlier job. The supplied model at 1.0 mm now recovers on attempt two. Both APLR and OTR portable fixtures reopened against their original digests. [Review evidence and remaining engineering work](docs/engineering-validation.md#independent-meshing-review--30-november-2026)

Final review gates passed with **549 Python tests passed, 5 skipped** and **12 focused Edge tests passed** across the mesh-failure and auto-save suites. Translation parity (1,183 keys), source encoding and production build with TypeScript passed. The previous full Edge log records 216 passed and 11 skipped.

The next engineering slice is a mesh-size sensitivity study for a specified thin wall or contact gap, using an agreed response quantity and tolerance. The current checks establish initial geometry. Solver response and convergence remain unmeasured.

## Earlier meshing implementation and verification · 2026-11-30

Corrected the confirmed STRtree defect. `fidelity._reverse_deviation` now uses
`tree.nearest(probe)` for every sample, and `simplify._deviation` uses the same exact nearest
segment in both directions. The synthetic ring tests fail 4/4 on the old lookup and pass 4/4 on the
correction; files changed are `packages/engineering/fidelity.py`, `packages/engineering/simplify.py`,
`packages/engineering/mesh.py`, `tests/test_fidelity.py`, `tests/test_mesh_simplify.py` and
`tests/test_geometry.py`.

The supplied `meshingTest.aqmodel` copy (SHA-256 `0b9e3054…`) was opened with
`POST /api/files/model/open`, meshed with a fresh token and processed by one worker in isolated
`SEAL_DATA`: job **`09db7f40-6084-4654-9fd0-b663b245645e`** completed on the **first attempt** at
0.5 mm + recombination. Mesh digest
`7c8475fdd93dfca18e4c5a4f230706e39b041141fa36f02167e448b88c48948f`: 2,514 nodes, 1,491 CPS4R,
517 CPS3, 555 R2D2, maximum deviation 0.011081 mm, 2 empty cavities, 2 rigid profiles, 417 exposed
seal CAD node pairs (219 outer + 198 cavity), area 136.88394 mm², minimum corner cross +0.00045385
mm². The original model was preserved; the copy is under `.local/meshing-fix/`.

Bounded recovery is implemented in `mesh.py`: first attempt unchanged; measured boundary excess
refines every offending CAD edge/ring locally on shared OCC curves (arc chord
`2*sqrt(t*(2r-t))`, never coarser than user sizing); an algorithm-6 inversion gets one algorithm-5
retry at the same size/curvature/recombination; a failed quad-preferred job returns
`mesh.triangle_review_required` instead of switching to triangles; total attempts are capped at 6
and accepted recovery meshes record `meshing.attempts`. The local forced 0.4 mm / 192-curvature
case reproduced the algorithm-6 inversion and accepted algorithm 5 at 15,880 CPS4R / 8 CPS3 /
1,694 R2D2 / 0.001505 mm; explicit triangle-only stayed triangles (27,224 CPS3).

Regression results: **543 passed, 5 skipped** (626.42 s); i18n, encoding, typecheck and build pass.
Final full Edge: **216 passed, 11 skipped, 0 failed** (20.4 min), including the auto-save action at
the recovered 1.4 mm size.

**At that revision:** a deliberately coarse 1.0 mm boundary stress exhausted the bounded local sequence
with its cavity edge and measurements recorded and published nothing; local recovery for that
corner case is not yet proven. The example model at 1.4 mm does recover on attempt 2 (0.019269 mm).
The forced case is a local proprietary stress test, not CI. No licensed solve, convergence or
physical correlation was performed. Historical APLR (261) and OTR (80) portable meshes/fixtures
still load with their original digests.

## Verification

The Mesh page now shows the latest failed attempt for the current mesh inputs. Inverted or collapsed elements get a Japanese or English size-adjustment hint alongside the worker diagnostic. Verification covered the original 0.5 mm spline failure, a 0.4 mm retry, 20 geometry tests, translation and encoding checks, a production build and the focused Edge warning/retry regression.

On a clean client clone, `git pull --ff-only` succeeded, the PDF, DOCX and all 19 figures matched the release files byte for byte, and the guide links resolved. The Windows launcher installed dependencies, built release `228ecc91d752` and served the dashboard, JavaScript and project list with a healthy API. The 52 focused startup and file-document tests, translation parity and encoding checks passed. The prior full regression pass recorded 541 Python passes and 215 Edge passes. [Implementation report](docs/implementation-report.md)

## Open items

- The GitHub origin configured on the release workstation was public at the delivery check. Confirm private client access before pushing the internal release. Earlier Git revisions also contain proprietary CAD backups.
- The supplied OTR fixture contains 80 verified labels. Mouse selection produced 78–81 labels during rehearsal. Use the saved set for exact replay. See the [engineering validation record](docs/engineering-validation.md).
