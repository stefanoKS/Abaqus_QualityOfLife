# Abaqus QOL release status

The client installs and updates from a private Git repository. See the [Windows startup and update instructions](README.md#internal-client-checkout). The maintained 手順書 has a [12-page Japanese PDF](docs/manual/internal/simulation-guide-ja.pdf), an [editable Word master](docs/manual/internal/simulation-guide-ja.docx) and 19 replacement figures.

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
