# Historical agent handoffs

Archived on 11 December 2026. These entries preserve the original delivery notes and test evidence; their next-step instructions and production-state statements apply to their dates, not automatically to the current checkout. Read [agent.md](agent.md) for current work.

## Multipartition coverage across workflows · 11 December 2026

Confirmed the Materials region selector is shared by compression, holding force, Welt followability and OTR followability. The existing common material-region model, conforming planar mesher and 3D sweep/deck paths already preserve independently assigned sponge, solid rubber and enclosed metal. No further production-code or solver change was needed.

Added a parameterized browser regression for compression and both followability workflows. Each imports adjacent partitions plus an enclosed insert and a separate genuine cavity, assigns the three library cards through the UI, checks their identities, runs the normal API/worker mesh and deck pipeline, checks three solid sections and shared interface nodes, and reopens the assigned metal. Followability checks shared nodes at every longitudinal station and solid element types. Clearing the insert restores a void, changes mesh identity and removes its elements from the regenerated mesh while retaining the other cavity. Both language guides now describe the shared workflow.

Verification: 54 Python tests passed (geometry, Welt, OTR followability and multiple-component suites); all 3 new browser cases passed, including the strengthened station/material assertions; frontend typecheck passed. The production frontend remains f008de1a6634 because this slice only adds tests/documentation. No full suite, new licensed solve, numerical sensitivity or physical correlation study; production was not restarted. Proprietary files and workstation configuration remain local.

Next executable slice: choose actual sponge/solid grades and physical walls/fixture for the supplied holding model, then perform licensed verification. The shared multipartition workflow now has explicit compression and 3D followability preparation coverage.

## Multipartition holding material selection · 11 December 2026

The supplied NONAME_3 section imports as one seal with two adjacent rubber regions and one enclosed outline, plus a separate open insertion panel (3 faces, 84 edges). Existing nesting detection conservatively marks the insert as an unfilled cavity; existing material assignment already fills it and produces conforming interfaces. Added a visible Materials → Material region selector listing every seal face, including unfilled enclosed faces, assigned card names and assignment status. Choosing a row switches to individual face selection and turns off box selection. Bilingual guidance explains sponge/solid-rubber/metal assignment and cavity-versus-insert behavior. No automatic material-grade inference, topology rewrite or solver change.

Verification: 60 Python tests passed, 3 skipped (holding, geometry and DWG suites). All 3 holding browser tests passed, including separate three-card assignment, shared interface nodes, three deck sections, saved-state reopening and Japanese help. Typecheck, translation parity (1,370 keys), encoding and production compilation passed; release publication initially encountered a transient Windows rename error and succeeded on retry (f008de1a6634). Full regression suite not rerun.

The actual Downloads DWG was independently decoded and meshed locally at 0.5 mm with clearly synthetic verification cards and provisional walls/fixture: 1,393 nodes, 1,378 elements, 14 shared sponge/rubber interface nodes and 148 shared rubber/metal interface nodes. All nodes on every shared CAD edge belong to both adjacent regions. A holding deck contains three solid sections without tie constraints. These artifacts stay local. No new licensed solve or force-accuracy claim; the user’s actual sponge/solid grades and final walls/fixture remain to be specified. The existing saved model and submitted evidence were not changed. Production was not restarted.

Next executable slice: obtain the user’s sponge and solid-rubber library grades, apply the three materials to NONAME_3, confirm physical retaining walls and temporary fixture, then run licensed holding verification and force/energy sensitivity.

# Abaqus QOL release status

## Holding failure correction and mesh strategy · 10 December 2026

Diagnosed the latest supplied holding run: terminal contact convergence failure after earlier distortion warnings. Global 0.25 mm refinement failed earlier; original 0.5 mm topology with maximum increment 0.001 s completed both steps and extracted 102 frames at 2 s. New holding decks cap the maximum increment at duration/1000; original submitted decks stay immutable. The writer reproduces the successful experiment exactly.

Added per-element initial-angle audit metadata and bilingual pre-run review warnings, and corrected terminal error precedence. The [mesh robustness design](docs/holding-mesh-strategy.md) specifies feature sizing, contact refinement, quality gates and bounded sensitivity trials; adaptive remeshing/datacheck orchestration remain proposed, not implemented. No universal success or force-accuracy claim.

Verification: targeted Python suites passed 69 tests, 35 tests (one skip), and 39 tests respectively; these selections overlap. Both holding browser checks passed. Typecheck/build, translation parity (1,365 keys), encoding and diff checks passed. Frontend release dcab2ce798ef is built. The full suite was not rerun in this slice. Production was not restarted.

Next executable slice: validate the conservative holding increment cap on further representative sections, compare force/energy sensitivity, then implement the bounded local feature-aware mesh candidate controller. The failed and recovered supplied runs are documented in engineering validation. Keep proprietary/native artifacts local.


## Retaining-wall drawing guide and main delivery · 10 December 2026

Components now explains retaining walls as four endpoint clicks followed by Apply, with a schematic matching the insertion-gap layout, live click-number/start-end prompts, Undo last point, and optional exact XY coordinates. The illustrated help collapses when drawing starts so the prompt remains near the actions. Cancel restores saved walls, including after starting a replacement; edits remain previews until Apply. Both languages and user guides explain vertical/horizontal coordinate alignment and fixed-wall behavior.

Verified 66 targeted Python tests (startup/updater, holding geometry and submission preflight), both holding browser acceptance cases, TypeScript, production build, translation parity (1,364 keys), encoding and diff checks. Browser coverage includes all four prompts, undo during and after drawing, cancel without creating a revision, saved state, Japanese guidance and native-result reopen. Release a09317aa6f48 is built; production was not restarted. No new solver run or engineering formulation change. The preceding full Python suite remains the 617-pass preflight baseline.

Client update review: Abaqus-Lite.exe passes --update and follows the checkout's configured upstream. The updater code already present on origin/main matches the current implementation. Main had remained at f3e2ef1 while the workflow commits were on codex/holding-force-workflow; clients tracking main could not receive those commits. The user explicitly requested publishing to main. README now explains upstream checks and offline/authentication/local-conflict/busy-session deferral. The remote client was not accessed; if it remains old after main publication, inspect its launcher console, git branch -vv and git remote -v.

Next executable slice: reopen Abaqus-Lite on the client after its active jobs finish and confirm it updates from the intended repository/main; use the four-click retaining-wall guide on a production-intent holding model. Keep supplied/native files local.


## Simulation preflight and actionable failures · 10 December 2026

Added holding wall intersection/path checks to readiness and deck preparation, prepared-artifact checks and shared engineering readiness before new submissions, and localized terminal failure guidance with raw evidence preserved. Saved-file/deck/fixture conflicts keep their established errors. No automatic solver retries or changes to physics/tolerances; original artifacts remain immutable. Both user guides and the validation/report records were updated.

Verification: final Python suite **617 passed, 32 skipped** (259.75 s). All 16 distinct selected holding/readiness/progress/dashboard browser checks passed: the combined run passed 15, and the five-test readiness rerun passed after two stale UI text assertions were aligned with the existing message. Typecheck, production build, translation parity (1,348 keys), encoding and git diff checks passed. Release `188ad1a53ba2` is built; the production workbench was not restarted.

Read-only replay classified four historical OTR increment-convergence failures and preserved two successful holding runs. Both archived holding setups pass the new preflight without warnings and reproduce their original deck text exactly. No new licensed solve or convergence/physical-correlation claim.

Next executable slice: load the production-intent holding drawing and measured materials/wall positions; use readiness to correct any intersections, review the temporary fixture and transverse freedom, then run and inspect the first failing increment if convergence stops. A specific current failed model/run is needed to identify and verify any further numerical correction. Keep supplied/native artifacts local.


## Holding force and OTR GitHub delivery · 10 December 2026

Implemented 2D holding force with DWG/DXF import, existing bonded rubber/metal material regions, two drawable/editable fixed retaining walls, insertion-only mesh-node restraint, continuous Insertion/Withdrawal steps, arbitrary in-plane insertion direction and free/guided transverse motion. Results open on Withdrawal and show the maximum recorded signed withdrawal reaction and its displacement, with unchanged raw components and explicit force normalization. Both language guides were updated. Wall changes create revisions and invalidate meshes; submitted evidence stays immutable.

Preserved the previously uncommitted OTR followability, CAD-import, result, and MCP delivery in separate commit 5c1ba06. Holding-force work is the following commit on codex/holding-force-workflow. The workstation-specific .codex configuration stays untracked; proprietary drawings, the supplied INP, local databases and native solver artifacts stay out of Git.

Verification: final full Python suite **601 passed, 32 skipped**; ten focused holding tests include bonded metal interface, fixture release, force scaling, wall validation, revision ownership and stale-base rejection. Schema regeneration, frontend typecheck, translation parity (1,336 keys), encoding and production build passed. The Chromium OTR/fixture/autosave/holding selection passed 24 tests with four optional local-fixture tests skipped. The final build passed both holding browser checks, including native result reopen, initial Withdrawal selection, peak preservation on step change and Japanese labels. Release faedfe17e588 is built; this delivery did not restart the production workbench.

Two local Abaqus/Standard 2026 synthetic runs (one CPU) completed solver and extraction at 2 s with 102 frames each. Independent ODB readback matched every published RP history component exactly and confirmed fixed walls plus withdrawal fixture release. See [licensed evidence](docs/engineering-validation.md#holding-force-workflow--10-december-2026). These do not validate the supplied production section; mesh/rate/sampling sensitivity and physical correlation remain outstanding.

Next executable slice: import the user's holding-force DWG, assign the intended rubber and metal cards and bonded regions, draw the two walls at their measured locations, select the insertion-only restraint and review both strokes and panel transverse freedom. Then compare a licensed production-intent run against the reference setup and measured retention force; keep those source/native files local.


## Holding-force reference analysis · 10 December 2026

Read-only analysis of the local supplied METAL_34_04_030_07.inp and user sketch. No application implementation or solver execution in this pass. The existing working tree contains extensive uncommitted changes, including OTR, DWG and MCP work; retain those changes.

The reference is 2D plane stress: WS has 3,203 nodes and 2,975 elements (2,893 CPS4R / 82 CPS3). Its METAL region has 345 elements and shares 345 nodes with rubber regions: retain a conforming bonded material interface, not a separate rigid insert. METAL is elastic (E=206000, nu=0.3); E11 uses Marlow data and E13/E27H use hyperfoam test data. Section thickness fields are blank; explicitly record the intended unit system and solver/reporting width in a new workflow. The rigid imported PANEL has 76 R2D2 elements; the fixed JIG has 27 R2D2 elements in two disconnected vertical segments with one rigid-body reference point. General all-exterior hard contact assigns F07 (mu=0.7); F03 and F09 are unused.

Step-1 drives panel U1 to +12 over 1 s and holds UR3, with U2 released by OP=NEW. Twelve WS nodes around x=26.31–26.66, y=17.64–18.27 are temporarily held in translation. Step-2 returns panel U1 to zero over 1 s, holds UR3, leaves U2 free and removes that WS restraint. Both steps use nonlinear implicit dynamics, ramp amplitudes, initial increment 0.0001, minimum 1e-13, increment limit 100000 and unsymmetric solution. JIG remains encastre throughout. Output is PRESELECT at 0.02 s; no explicit panel RP force history request is present.

Next executable slice: add a distinct holding-force analysis mode through schema, readiness, deck, extraction and bilingual UI; reuse DWG import, partitions/materials and mesh tools. Provide an imported moving-panel role, two drawable fixed wall segments, insertion-only WS fixture selection, insertion/withdrawal strokes and durations, and an explicit transverse free/guided setting (reference is free). Preserve state between insertion and withdrawal and request panel RP displacement/reaction histories plus energy diagnostics. Show separate insertion and withdrawal curves and the maximum signed withdrawal resistance with its displacement; retain raw RF components and explicit thickness/reporting-width scaling. Do not substitute the final withdrawn force for peak holding force. Validate generated step restraints and bonded mesh, then synthetic UI/solver cases; numerical sensitivity and physical correlation remain separate.

Checks performed: parsed all keyword blocks, counted mesh elements, resolved assembly sets and material regions, verified shared metal/rubber node IDs, and inspected the current schema and release/validation records. No regression tests, licensed solve, ODB extraction or measured force in this analysis.


## Automatic DWG contour repairs · 7 December 2026

Native import now repairs a short line overrun to a unique existing endpoint and restores an isolated arc when its recorded coordinates match both ends of one open contour. It reruns the standard topology checks and records the accepted repairs in the revision and import report. Import and Components show the handles and endpoint movement in both languages. The original drawing remains downloadable.

NONAME_47 imported from the original DWG into one seal region with two cavities and zero open chains. See the [validation record](docs/engineering-validation.md#noname_47-automatic-dwg-repairs--7-december-2026). Five browser import tests passed, including the supplied drawing, repair notices after reopening and byte-identical source download. The focused Python suites passed 75 tests with three skips. Schema generation, translation parity, encoding, typecheck and build passed. Release `ac9c4cf49ba3` is built. The running workbench still serves `04117a74d7a6`.

Start the new local build when the workbench can be restarted, then retry the original DWG to create a revision with both repairs. For additional repair cases, verify a known endpoint or retained native geometry before relaxing a rejection.

## CAD crossing preview · 7 December 2026

For new DWG and DXF imports rejected on a crossing or overlap, Import displays the decoded linework and highlights the two reported curves in red. Problem curves fits the pair and Whole drawing fits the complete decoded section. The failure artifact is separate from the saved geometry. Both guides describe the controls.

The geometry and DWG suites passed 44 tests with 3 skips. Chromium headless shell passed the four import workflow cases using synthetic DXF and separately replayed the supplied R3 DWG in an isolated workbench. Both inputs rendered red highlights and kept the last successful drawing. Translation parity, encoding, typecheck and release build passed. Release `dafa7e79ff2c` is built. Port 8765 still serves `04117a74d7a6`. Activate the new build through the normal local launcher when the running workbench can be restarted, then retry a failed import to generate its preview.

## R3 repaired section closing load · 7 December 2026

The original R3 drawing failed import on crossing curves. A local DWG copy used repaired joins and the recorded arc `129` geometry to recover the outer contour and both cavities. The new run used E27H v1, the two R2 D1 panel strokes and 18 mapped fixed nodes. Licensed Abaqus/Standard and ODB extraction completed for run `2b4be3c5-c6c2-4b0e-8688-03a40a9fcbb8`. At the Closing endpoint, the published history and MCP agreed on 5.547804 N at 100 mm reporting width and 5.894542 N with 係数 1.0625. See the [validation record](docs/engineering-validation.md#r3-repaired-section-2d-compression--7-december-2026).

For a repeat solve from production CAD, reconcile the repaired joins and arc placement against the intended R3 contour, then rerun with the same setup and compare the final closing load.


## R2 single-section closing load · 7 December 2026

Imported the supplied drawing and completed a fresh licensed Abaqus/Standard solve and ODB extraction through the Abaqus QOL MCP server. The new run reused E27H v1 and the two 10 mm panel strokes from the geometrically matching R2 D1 section. Its 18 fixed points were transferred to the new mesh. Run `a46f91cc-e1ef-47da-8821-0ca18c68311d` reached the final Closing frame at 2 s. The MCP final-load result matched the published history, giving 4.256291 N at 100 mm reporting width and 4.522310 N with 係数 1.0625. See the [validation record](docs/engineering-validation.md#r2-single-section-2d-compression--7-december-2026).

For a repeatable sensitivity check, use the local saved R2 single-section model, keep the material, panel strokes and mounting footprint, and compare the final projected door load with a finer mesh. Physical correlation requires measured closing force for that section.


## Single W/S MCP results · 7 December 2026

The agent can pin a registered material by name, submit using one CPU by default or specify the count, open a run or portable result in the browser with a display multiplier, and read its archived and scaled final door load. The local synthetic licensed test and read-only portable replay are recorded in [engineering validation](docs/engineering-validation.md). Five MCP checks, nine Chromium result tests, frontend build/typecheck, translation parity and encoding passed. The default Edge test executable failed at launch on this workstation. Chromium exercised the browser flow.

Next user-model check: supply the intended material interface, registered cards, fixture and panel motions for SingleWS, then run the documented workflow on that model.

## Local MCP drawing setup · 7 December 2026

The optional stdio server, installation instructions and tool workflow are in [integrations/mcp](integrations/mcp/README.md). Codex project discovery identified `abaqus_qol`. A real stdio client launched the configured command against an isolated API and worker, imported the local SingleWS reference, assigned the upper door, filled seal and lower body, previewed and committed an illustrative cut, pinned a test card, resolved mounting edges to mesh nodes, prepared a deck and saved a portable model. The reference has two cavities and no separate crossing LINE. Synthetic inventory tests cover opt-in detection and strict import. The DWG and partition suites passed 63 tests with 5 optional skips. Schema generation, frontend typecheck, translation parity, encoding and production build passed. No licensed solve or physical assessment was performed.

Next MCP check: obtain a production-intent drawing with its crossing guide or the specified XY material interface and material/fixture specification. Repeat the setup and compare the child regions and assignments against the engineering reference.

## 3D OTR drawing export · 7 December 2026

Mesh exports the compatible undeformed weatherstrip surface as a 3D DXF. Results exports the displayed frame’s deformed 3D surface or section at global Z = 0 in millimetres at displacement scale 1. Both guides describe the controls. The isolated Chromium checks reopened a portable OTR model and result and exercised all three downloads. The focused export, OTR and Welt suites passed 32 tests. Schema generation, translation parity, encoding, typecheck and build passed. Release `04117a74d7a6` is active on port 8765.

To repeat the browser checks, set `SEAL_OTR_EXPORT_MODEL` and `SEAL_OTR_EXPORT_RESULT` to the local portable fixtures and run `otr-dxf.spec.ts`. Final-frame measurements for the retained synthetic result are in the [validation record](docs/engineering-validation.md#otr-weatherstrip-dxf-export--7-december-2026). The next engineering task remains the OTR mesh-sensitivity comparison below.

## Opt-in section boundary resampling · 7 December 2026

Mesh now offers **Resample section boundaries** for compression, Welt and OTR. The option uses geometry-limited curve spacing and suppresses propagation of small boundary sizes into the section interior. Older models keep their prior sizing and mesh compatibility digest. Local edge sizing and the independent 0.02 mm contour acceptance limit still apply.

At a 3 mm target, the saved OTR reference comparison reduced swept elements from 96,390 to 20,196. See the [mesh measurements](docs/engineering-validation.md#section-boundary-resampling--7-december-2026). The focused geometry, spline, Welt, OTR, simplification and fidelity suites passed 75 tests with two optional skips. Schema regeneration, typecheck, production build, translation parity, encoding and the OTR Chromium save/reload test passed. Release `75bb8b985527` is active on port 8765.

Next engineering check: compare the peak height-change curve and contact response using identical loads and lengthwise stations on the two section meshes. No solver response was measured for this comparison.

## OTR followability launch diagnosis · 7 December 2026

The 11:23 JST submission of `R2_TSUIJUU.aqmodel` (job `ca97a12b-91d7-4cea-885e-66b04d5400a0`) requested 9 CPUs. The Abaqus launcher reported 8 available and stopped before solving. Checked the submitted OTR input heading, solver.log, analysis.msg, worker.log and job directory. No ODB or status file was produced. The next submission can use 8 or fewer solver CPUs. This was a read-only job inspection with no rerun.

## Door-side surface pressure for multi-W/S runs · 2026-12-07

Multi-W/S decks now request the profile output on the door node set and extraction publishes only door profiles. Results, arrow scaling, and pressure CSVs use the recorded door roles when opening older multi-panel generations. Body and door reference forces remain available. Both guides and the bilingual output control describe the door side.

The multiple-component, door-pressure and two-step Python suites passed 59 tests. Three Chromium pressure tests passed, including reopening a real 24-door, 24-body result. The separate GENKOU fixture was skipped. TypeScript, build, translation parity and encoding passed. A new licensed two-door case completed both solve and extraction. Independent ODB readback matched all 18 final-frame door pressures, and batch exports of the new and older cases contained only door pressure CSVs. See the [validation record](docs/engineering-validation.md#multi-ws-door-side-pressure--7-december-2026). Release `cd89e4f36c32` is active on port 8765.

To replay the older-result check, set `SEAL_MULTI_PRESSURE_REFERENCE` to the archived 24-set portable result and run the door-pressure Playwright spec against an isolated workbench.

## Crossing by default and bulk material assignment · 2026-12-07

Components and Materials open with component box selection and Crossing enabled. In Materials, Ctrl-click toggles individual picks and Ctrl-drag adds another box. Region mode can target individual regions of a split part. A multi-part selection carries over from Components using **Assign material to selected parts**. Choosing a library card updates the selected filled regions in one revision and preserves empty cavities.

The focused Chromium suites passed 30 tests with two optional skips. They covered bulk assignment, library version, cavity and unselected-part preservation, mixed assignments, persistence after reload, region picking, partitioning, fixture selection, and the import-to-results DEMO workflow. TypeScript, production build, translation parity and encoding passed. Release `f4b63e092884` was published. The local workbench was still recovering saved Abaqus results at the final activation check. Once idle, activate the published release with the normal launcher and check its release ID at `/api/health`.

## Crossing and enclosed component selection · 2026-12-07

The component box tool offers Fully enclosed (default) and Crossing in either drag direction. Crossing tests the projected geometry, including filled faces and open profiles. Ctrl-click toggles individual components in the viewport or assembly tree. Ctrl-drag adds the box hits. The same modifiers work for fixed mesh nodes while preserving instance-qualified labels.

All 12 component-selection and fixture Chromium tests passed. A final crossing test also verified Ctrl-click with the box tool off, retaining the selection when turning it on, and switching the mode in Japanese. TypeScript, production build, translation parity and encoding passed. Local release `b7acefc46ffd` is active on port 8765. To replay the selection checks, run the component-selection and fixture Playwright specs against an isolated workbench.

## Automatic XY projection during CAD import · 2026-12-07

DWG and DXF section imports project points with |Z| ≤ 0.01 mm to world XY after unit conversion. The check uses the source Z before coordinate rounding. The projected spline points, tangents, arc centers and endpoints feed section assembly. An out-of-range point retains the bilingual CAD diagnostic and the limit used by its job.

Chromium imported the current Downloads copy of `NONAME_2.dwg` (SHA-256 prefix `c3995745347b`) through an isolated workspace. Four material regions and eight cavities were recovered. All 780 inspected vertex, center, spline-point and tangent entries had Z = 0. The native report also listed eight open chains and skipped BODY_PANEL elliptical arc `1E5`. To complete the body-panel profile, convert that arc to a supported planar spline in a CAD copy and compare the reimported boundary.

Verification covered both signs at the 0.01 mm boundary, rejection beyond it, inch conversion and agreement with a flat DWG section. The seven focused Python suites passed 82 tests with 12 skips. All three Chromium import tests, translation parity, encoding, typecheck and the production build passed. Local workbench release `e9a11fe6a136` is active on port 8765.

## Bilingual section-plane import errors · 2026-12-07

The Import panel and job diagnostics now show the CAD layer, entity type, handle, signed Z coordinate and allowed deviation in mm for out-of-plane spline points and line endpoints. The CAD correction appears in the selected language and switches with the UI. Earlier import jobs with the original plane error show the correction without invented measurements.

An isolated browser import of the supplied `NONAME_2.dwg` displayed `DOOR_PANEL`, `SPLINE 1F6`, Z = 0.000000048 mm and the 0.00000001 mm limit in Japanese and English. All three Chromium import workflow tests passed, including the new signed-Z and saved-job check. The focused Python suites passed 65 tests with seven skips, and the added inch-to-mm DWG regression passed separately. Translation parity, encoding, schema generation, TypeScript and the release build passed. The initial Edge run was interrupted after a launch failure. The idle local workbench on port 8765 was switched to release `d5a96bd62a0b`.

For the production drawing, the remaining CAD work is to flatten the door curves on a copy, convert body-panel elliptical arc `1E5` to a supported planar spline, and compare the reimported body-panel profile with the source.

## NONAME_2 drawing import diagnosis · 2026-12-07

Replayed the supplied DWG with the native reader and section importer. The first rejection occurs on the DOOR_PANEL fit-point spline `1F6` at Z = +0.000000048 mm. Other door spline points and line endpoints also carry residual Z coordinates. Zeroing the door spline points alone exposed the line validation error. Zeroing both in memory imported four regions, eight cavities and eight open chains. The importer skipped BODY_PANEL elliptical arc `1E5`. An independent WS-only import recovered all four regions and eight cavities. These were drawing import checks only.

For a complete panel import, flatten the door curves to world XY on a CAD copy, convert `1E5` to a supported planar spline, then reimport and verify the body-panel profile against the source.

## OTR starting XY face and zero-referenced OTR/Welt heights · 2026-12-04

Both OTR steps constrain U3 on every starting-section node. A previously prepared OTR deck requires preparation again before a new submission. Results and running previews show one peak-height-change curve for either formulation, referenced to each station’s undeformed section. OTR follows the moving floor frame and extends the tangent across the free overhang. The graph uses native unscaled nodal displacements, including when an older portable result is opened.

The full Python suite passed 571 tests with 32 skips. All 19 targeted Python tests, the bilingual/encoding checks, frontend typecheck and build passed. The focused Playwright run passed six tests with two optional compression DWG cases skipped. Both height regressions also passed against the final build. Chromium checked 352 new OTR values, 418 previous Welt values and an earlier OTR archive. Native Abaqus Python verified end-face U3 and both formulations’ preview payloads. The supplied OTR DWG prepared a mesh and deck. See the [solver and extraction evidence](docs/engineering-validation.md#otr-xy-restraint-and-otrwelt-height-change--4-december-2026).

Next engineering check: repeat the constrained synthetic OTR case with finer longitudinal and cross-section spacing, compare the station height changes and contact pressure, then compare to a measured installed section when one is available.

## OTR live dimensions, camera and illustrated properties · 2026-12-04

The Import and Mesh property controls update OTR geometry as the operator types. Enter or blur commits to the normal autosave. Escape restores the committed value. The camera is scoped to the drawing and view, and a stale solid mesh gives way to the CAD preview. Four illustrated guides cover the baseline, floor and wall, wall starting position and bonded edge. Both languages were inspected at the actual Properties width. New OTR models start with round values, while existing files retain their own settings.

The full Python regression passed 571 tests with 32 skips. The bilingual dictionary and encoding checks, frontend typecheck/build, 14 OTR/Welt/autosave browser tests and a final focused OTR Chromium run passed. Chromium checked that the field stayed focused and the camera stayed in place during a live edit and its cancellation after orbit, pan and zoom. An older measured OTR file and a native portable result reopened. The supplied DWG also built a mesh and deck using the new round defaults. [Preparation evidence](docs/engineering-validation.md#otr-starter-geometry-and-live-editing--4-december-2026)

The next engineering check remains mesh and increment sensitivity for the fixed-floor wall-only approach, followed by comparison with an installed section.

## OTR fixed floor, wall seating and manual preview · 2026-12-04

OTR now uses separate rigid floor and wall instances. The floor stays fixed while the wall returns from a signed angle and automatic or explicit starting distance. The straight bonded footprint is held during Seating and driven along the guide during Followability. An intersecting specified wall start or fixed floor blocks meshing. Existing OTR files receive the defaults on open. The submitted setups, native decks and results retain their original formulation. [Fixed-floor validation and job IDs](docs/engineering-validation.md#otr-wall-only-seating--4-december-2026)

In the 3D Import and Mesh editors, OTR geometry edits autosave and redraw together on **Update preview**. Both wall poses can be inspected with the current camera. Chromium imported a section, orbited and zoomed, changed seven dimensions, observed zero display requests while editing, refreshed once and verified the camera stayed in place. It also checked explicit Fit, the initial wall view and reopening. Local checks covered OTR overlap rejection, the deck and extracted native floor, wall and bonded-node motions, the real drawing through deck preparation, the bilingual UI, build, and OTR/Welt/autosave browser coverage.

The full Python run passed 571 tests with 32 skipped. All 14 focused browser tests passed, as did the final start-pose browser rerun, schema generation, typecheck/build, translation and encoding checks. The deployed preview was checked against the prescribed translation. A saved OTR model from the joined-channel release reopened with the new default angle and automatic distance.

The next engineering check is mesh and increment sensitivity for a tight wall with this distinct wall-only approach, followed by comparison to an installed OTR section with measured compound data.

## OTR W/S bonded followability delivered · 2026-12-04

The live dashboard on port 8765 offers OTR as the third model type in English and Japanese. Import or Mesh opens the OTR panel and baseline editor. The five editable wall and baseline dimensions share the geometry used for meshing and for the two-step nonlinear deck. The original OTR reference file imported as one seal with two cavities after review of the dangling retrace, then produced a solid mesh and a prepared deck. The source was retained. [Engineering validation and run identifiers](docs/engineering-validation.md#otr-bonded-installation--4-december-2026)

Licensed synthetic cases completed seating, installation, extraction and portable export with a clear curved guide, an interfering straight wall and an interfering wall on a curved guide. The next engineering slice is to quantify contact and free-tip sensitivity to mesh and increment refinement at tight wall settings, then compare the installed shape against a measured section with the actual compound and tape land. A production solve and physical correlation still need the production material and mounting assumptions.

The full Python regression run passed 570 tests with 32 skipped. The regenerated schema, frontend typecheck and build, and Japanese/English dictionary and encoding checks passed. Nine focused OTR/Welt/results Chromium checks passed. A final OTR rerun confirmed all five edited wall and baseline dimensions after reloading. A live browser selected the OTR option in both languages and an isolated browser reopened a supplied model and a licensed synthetic portable result.

## OTR reference files confirmed · 2026-12-04

The [OTR CAD measurements](docs/engineering-validation.md#otr-ws-native-geometry-confirmation--4-december-2026) establish a +13.3925° stress-free roll, 1.4290 mm initial wall clearance after alignment and a 79.9913 mm guide for a 100 mm seal. NX verified the clearance against the complete straight seal and fixed swept wall. The native DWG import needs overlap review at lip entities `11D` and `11E`. Suppressing the shorter retraced line in memory recovered one region with both cavities. The local Abaqus solver was not run.

First executable slice: use a synthetic retraced-line fixture to exercise import review, then preview this section with the measured floor/wall, distinct seal/guide lengths and selectable finite-width bond with stand-off. The tape footprint and any support beyond the supplied guide remain modeling decisions. The [design](docs/engineering.md#supplied-otr-reference) records the proposed free overhang.

## OTR W/S followability design · 2026-12-04

The real mounting uses discrete clips. The requested first model represents it as a continuous bonded footprint. The [engineering design](docs/engineering.md#3d-otr-ws-followability) defines the virtual drawing origin, selected mounting lands, transverse roll, YZ baseline, adjustable wall and two-step contact and laydown sequence. The first implementation slice is an OTR-only model type and a section/side preview backed by the same path and clearance geometry intended for the deck.

Local design checks exercised three bend directions, three tilts, four positions of the advancing installation front, datum recovery from two separated lands, and neutral-line length. Chromium exercised the illustrative section controls, wall interference and clearance, and drawing bounds at 736 px and 320 px. The application and solver have not yet been extended for OTR followability. Licensed verification needs the synthetic two-step case. Production comparison needs the CAD section, mounting lands, physical panel dimensions, compound and installed measurements.

## Readiness timing on the pressure-off model · 2026-12-04

Matched the unchecked pressure output and component labels in the Results screenshot to the working model subsequently saved as `BASE.aqmodel`. A read-only Chromium check against the live workbench reached “Ready to prepare” with a ready deck in 9.26 s. The following 16 s of observation contained zero further readiness requests. An independent server timing spent 8.25 of 8.37 s on assembly geometry. The submitted analysis was running at the time of inspection. If readiness latency is optimized, benchmark the repeated assembly assessment separately from the changing fixture and deck states.

## Geometry selection and current-model mesh status · 2026-12-04

The viewport selects fully enclosed visible components for one engineering-role change. The Properties name field edits the same CAD component alias as the assembly tree. Editable workspaces use a stable model URL. Older workspace bookmarks resolve to the current setup, and submitted-run links retain their original inputs. The store still records immutable save snapshots internally.

Mesh readiness now matches the current setup and compatible mesh job before the workspace displays its findings. A read-only check of the pictured `NONAME_5.dwg` setup found two successful meshes with matching inputs. Its Mesh stage was complete and the next action was to select fixed nodes in Mounting.

Verification covered 29 Python tests and 76 distinct Chromium cases across the targeted suites, including reruns. One optional native drawing case skipped because `SEAL_NATIVE_DWG` was unset. Schema generation, TypeScript, production build, Japanese/English translation parity and encoding checks passed. The local workbench serves frontend release `cfc036561fad`. To continue the pictured setup, review and select its fixed nodes in Mounting.

## Optional 2D pressure output and saved model names · 2026-12-04

**Results → Include contact pressure in results** controls both the global contact stress request and the panel pressure profiles for the next prepared deck. The workspace uses the bound filename. Diagnostics and results use the filename captured for the run. Portable results carry the filename, and earlier packages can resolve it from their originating job in the local database.

Two licensed Abaqus/Standard 2026 runs of the synthetic 20-strip assembly used the same mesh. The pressure-off run reduced local extraction and file saving from 19.79 s to 16.16 s and produced a byte-identical reaction history. Both yielded 42 frames. The next performance check, if a production estimate is needed, is to repeat the paired timing on a representative model at its usual save destination. [Job identifiers and measurements](docs/engineering-validation.md#optional-2d-contact-pressure-output--4-december-2026)

37 targeted Python tests and 14 targeted Chromium tests passed. The five file workflow and submit browser cases also passed after adding name recovery for older local results. TypeScript, the production build, translation parity and encoding passed. An Edge run stalled at browser startup. The idle workbench was restarted with frontend release `417d0c16a0db`. The live diagnostics API returned the bound filename and 100% publication for the revision-25 run.

## Welt peak Y along the seal · 2026-12-04

The graph now measures the maximum global Y + U2 across every node of each original XY material section in the selected frame. Both the running preview and completed results use this definition. Newly extracted station CSVs retain the section span and add `peak_y_mm`. Retained results derive their peaks from stored displacements when opened or exported. Physical comparison can use `peak_y_mm` at matching developed-length stations when measurements are available.

Checks passed for 567 Python tests (32 skipped), schema generation, both translation dictionaries, encoding, production build/typecheck, and eight targeted Chromium cases. A separate Chromium check verified every charted peak and both CSV downloads against an independent native ODB read for the original and newly extracted versions of the supplied result. The idle local workbench restarted on frontend release `26ecccad88a8`. [Engineering validation](docs/engineering-validation.md#welt-peak-y-over-the-full-xy-profile--4-december-2026)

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
