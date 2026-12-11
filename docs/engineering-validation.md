# Engineering validation

## Reading this record after the documentation refresh

Documentation review: 11 December 2026, source baseline 193b653. This refresh adds no solver runs, extraction measurements, numerical sensitivity or physical correlation evidence. Dated cases below retain their original scope and artifact identities. Historical .local evidence paths are workstation-local locators, not repository downloads; some are unavailable in this checkout.

The latest multipartition entries establish workflow/mesh/deck preparation, including shared nodes; they do not establish a solved three-material NONAME_3 model. The supplied holding recovery establishes completion and extraction for one unchanged-mesh time-resolution correction. Earlier 2024 and later 2026 cases are separate installed-runtime evidence, not a blanket certification of every solver version or formulation. Consult the [current handoff](../agent.md) for outstanding work and the [documentation index](README.md) for operating guides.

## Multipartition preparation in compression and followability · 11 December 2026

Three synthetic browser cases exercise the shared Materials region selector in compression, Welt followability and OTR followability. The imported profile has adjacent sponge/rubber regions, an enclosed metal insert and a distinct empty cavity. Each case verifies the exact material assignments, a successful API/worker mesh and deck, three material sections, shared interface nodes and persisted assignments after reload. Both swept cases verify shared nodes at every longitudinal station and C3D elements. Clearing the metal assignment changes mesh identity; regeneration excludes both the cleared insert and the original cavity. No production geometry or original simulation artifact is changed.

All 3 browser cases and 54 Python tests (geometry, Welt, OTR followability, multiple components) passed. This is license-free workflow, mesh and deck evidence. No new solver/extraction run, force/energy sensitivity study or physical correlation was performed. The supplied NONAME_3 verification in the following entry remains limited to holding preparation with provisional inputs; it was not repurposed as a physical followability model.



## Multipartition supplied section preparation · 11 December 2026

Read-only inspection of saved revision a8c66c6d-c0da-4df8-9cc0-859016e97a5a found two material regions and one unfilled enclosed face in one seal, plus one insertion panel, with no material cards or retaining walls yet and no submitted run for this revision. The current Downloads NONAME_3.dwg has a different file digest from that saved import; fresh decoding independently found the same region/edge counts and three-region layout. No historical artifact was overwritten.

Local fresh-DWG topology verification used synthetic sponge, solid-rubber and elastic-metal cards, 0.5 mm target mesh, provisional vertical walls at x=-13 mm (y=2.7..6 and -8..0.8 mm) and a provisional edge-derived fixture. It generated 1,393 nodes / 1,378 elements; all shared-edge nodes were present in both neighboring material regions: 14 at sponge/rubber and 148 at rubber/metal. The holding deck emitted three solid sections within one seal part and no tie constraints. Local evidence is under .local/noname3-verification (check.py, mesh.json, verification-setup.json, summary.json, analysis.inp). No solver execution or extraction was performed. Provisional inputs must not be represented as the user's final physical setup; actual rubber grades, walls and fixture remain outstanding.

The synthetic browser regression imports adjacent partitions plus an enclosed insert, assigns three independent library cards through the region selector, prepares a mesh and holding deck through the normal API/worker, checks shared nodes and all three solid sections, then reopens the saved assignments. All three holding browser cases passed; 60 targeted Python tests passed with 3 skips. These establish workflow/topology behavior, not numerical sensitivity or physical correlation.



## Holding contact failure and recovery · 10 December 2026

Latest supplied-model run 12fb06da-0320-47de-a518-449a3160dd53 failed at Withdrawal local 0.4 s, total 1.4 s. The terminal error was the increment-attempt limit; earlier trials showed excessive distortion. The final iterations oscillated contact near WS-1:199–200 at the rubber lip/rigid corner. Five elements were initially flagged distorted by Abaqus. The new initial-angle heuristic flags 22 elements, including those five; it is not an Abaqus CHECK replacement or a proven causal diagnosis.

A normal isolated API → worker → Abaqus/Standard 2026 → extractor comparison at 0.25 mm (mesh 13071663-23ec-4f26-888a-c373713c7d4e, deck 3289da46-0212-4738-8b55-970290a065bd, run b279e570-ccc6-4e32-81b2-9b967055ccc1) failed earlier, at Insertion 0.8 s. Its nine fixture nodes were mapped to distinct nodes, max displacement 0.048347 mm, so this was not perfectly isolated from fixture discretization.

The unchanged 0.5 mm mesh with maximum increment 0.001 s completed both one-second steps (mesh 4ec95ea1-cbd6-4d17-8be8-4e967246425f, deck e34aac39-1187-40d8-934f-3780fc72e769, run f429676e-e123-4ce0-ab43-eae297e3f5db). Native status reports success; extraction succeeded with 102 frames ending at Withdrawal local 1 s / total 2 s. Nodes and element connectivity match the original exactly, and fixture mapping displacement is zero for all nine points. Materials, friction, 12 mm strokes, durations, free transverse motion and wall geometry are unchanged. The current writer reproduces the successful archived deck text exactly. It now caps new holding steps at duration/1000 (initial increment no larger than that), retaining automatic cutbacks and the original minimum increment.

These runs used the user's supplied setup, not a manufactured geometry; the local harness retained its older synthetic filename/job-name prefix. The recovered portable file is saved locally as Holding-force-recovered-f429676e.aqresult. All source/native evidence remains local, with the original failed run intact. This establishes execution/extraction success for this case, not force convergence, quasi-static adequacy, energy balance, physical correlation or an almost-always success rate.


## Preflight and archived failure replay · 10 December 2026

Read-only inspection found terminal increment-convergence errors in archived synthetic OTR jobs fbd8a4c8-bcdc-4230-bc5a-eefbacf4903a, d1341611-0fb4-4aef-a569-bdc4d2451fbe, b91d5c1e-1ddf-4b6c-8841-b46c9e55ba06 and 987d8478-eb72-40a3-8c88-870062d72f9d. The new failure classifier identifies all four as convergence failures even with a nonzero launcher exit. The tails show repeated cutbacks and displacement-correction/convergence failures; they do not uniquely determine the physical cause. The older Welt e97c65f8-18ca-48d0-a0f5-5f15c3e4c8e6 data file reported contact outside model data; current writers already place it in model data.

Both previously verified holding runs e52d5ce4-370b-4a2d-bda5-231e65c028f4 and 3a278913-f2c1-418d-973e-d12ef8454dac retain successful solver evidence under the new classifier. Both archived setups also pass the new geometry checks without warnings, and generating their decks in memory reproduces the archived input text exactly. Existing outputs were read only. No new Abaqus solve, extraction, force measurement, convergence study or physical correlation was performed in this preflight delivery.

Synthetic software regressions exercise continuous guided wall collision during insertion and over-withdrawal at -90° and 30°, free-transverse warnings, saved-model initial intersections, damaged prepared artifacts rejected before queueing, and failure evidence/localization. These are prevention and diagnostic checks, not solver-success guarantees.


## Holding-force workflow · 10 December 2026

The supplied METAL_34_04_030_07.inp was inspected locally, not solved or uploaded. New holding models use 2D plane stress, a bonded internal metal material region when supplied, a moving rigid insertion panel and two fixed straight retaining walls. They preserve the deformed state from Insertion into Withdrawal and release only the insertion-only weatherstrip fixture. Free transverse panel motion matches the reference; guided motion is an explicit alternative. Global RP history components are requested explicitly even for an oblique insertion axis ([Abaqus NODE OUTPUT](https://docs.software.vt.edu/abaqusv2026/English/SIMACAEKEYRefMap/simakey-r-nodeoutput.htm)). Named panel/seal, wall/seal and self-contact pairs use independently editable coefficients; all default to 0.7.

Two licensed **synthetic** channel runs used the normal API → worker → Abaqus/Standard 2026 → extractor path, one CPU, N–mm–s–tonne, 1 mm plane-stress thickness, 100 mm reporting width, elastic synthetic rubber (E=5 MPa, nu=0.45, density=1e-9 tonne/mm³), 0.5 mm target mesh and 4 mm insertion/withdrawal over 1 s each. These synthetic cases did not contain the supplied metal section.

| Case | Run | Mesh | Deck | Maximum recorded withdrawal reaction |
|---|---|---|---|---|
| Global +X insertion, transverse free | e52d5ce4-370b-4a2d-bda5-231e65c028f4 | 2557349d-bb6b-46a6-a8dd-619abd057da9 | fade413a-276f-4f36-8654-c02608add7dd | 1.367728785 N at 0.160000086 mm withdrawal |
| 30° insertion, transverse free, separately remeshed | 3a278913-f2c1-418d-973e-d12ef8454dac | 0486e418-891a-47cf-9f5b-61123541a463 | b53a112b-9392-4311-80e2-5c4e36fee338 | 1.327431687 N at 0.159999954 mm withdrawal |

Both solves and extractions succeeded, each publishing 102 frames and 102 history rows (51 per step), ending at 2 s. Independent read-only ODB inspection matched all published U1/U2/RF1/RF2 history samples exactly (maximum difference 0). Wall displacement stayed below 1e-12 mm. The temporary fixture remained fixed in Insertion, then moved up to 0.209168449 mm / 0.212601262 mm in Withdrawal, confirming release. At the +X peak, PANEL-1 RP RF1 was -0.01367728785 N, projected along -X and multiplied by 100/1; final withdrawn force was zero. At 30°, peak global RP reactions were RF1=-0.01149589568 N and RF2=-0.006637158338 N, projected along (-cos30°, -sin30°). Native energy histories are requested in the ODB. Artifacts remain under local ignored holding-native directories; none are committed.

The final Chromium build reopened the native +X result, selected Withdrawal initially and displayed the measured peak and displacement. Switching curves preserved that withdrawal peak, and Japanese labels rendered correctly.

These are solver execution and extraction checks. The separately remeshed rotated case differs in peak by about 2.95%; it is not a mesh-invariance or numerical-convergence claim. Mesh/rate/output-sampling sensitivity and physical correlation remain unassessed. The license-free bonded-region regression checks shared rubber/metal interface nodes and distinct solid sections.


## NONAME_47 automatic DWG repairs · 7 December 2026

The supplied DWG (SHA-256 prefix `47ae434fa43a`) originally failed at handles `F9` and `FF`. Native import shortened line `F9` by 0.021249953 mm to meet the existing endpoint of arc `FF`. Arc `110` was isolated in its decoded placement. Its recorded OCS center and angles matched the two free endpoints of the same outline at lines `F9` and `10D`. The restored arc moved its endpoints by at most 1.702380944 mm without changing radius or sweep. Import with guide detection both off and on recovered 38 curves, one filled region, two cavities, zero open chains and 120.5361303 mm² of material. The source contains no rigid panel profiles.

In an isolated workbench, Chromium imported the original file, showed both repairs in the workspace, reopened the saved revision and downloaded byte-identical DWG bytes. The synthetic checks also rejected a 0.06 mm overrun, competing arc placements and an interior crossing. This was import verification.

## R3 repaired section 2D compression · 7 December 2026

Native import `39feec41-211a-48fc-9d19-885b8fd2b56c` of `R3.dwg` (SHA-256 prefix `2ffc3c7cd2f3`) rejected the crossing at handles `112` and `118`. The local repaired drawing snaps the 0.02125 mm overrun on line `112` to the endpoint of arc `118`, drops the last overlapping fit point of spline `12A` and joins line `113` at the preceding fit point. Arc `129` was reconstructed from its recorded OCS center and angles. Those endpoints coincide with lines `112` and `126`. The DWG round trip retained two rigid profiles, one solid region and two cavities. The supplied DWG stayed intact. Repaired DWG import `16be14b3-69dc-4fae-b975-fdf2083a0132` used SHA-256 prefix `4531a194aebd`.

Rigid profile vertices matched the archived R2 D1 setup after XY translation (+30.778502156, +15.676256771) mm. E27H v1 and the two 10 mm panel strokes carried over. The 0.5 mm target mesh `03317a41-83c6-4e84-b526-3b752539062b` contained 1,589 CPS4R and 211 R2D2 elements. Eighteen mounting points were mapped to unique nodes using the D1 footprint. Boundary points moved by at most 0.00791 mm and interior points by at most 0.20720 mm. The deck was `b6ba12ad-72fc-42d8-9a6c-6f5fd1388886`.

Licensed Abaqus/Standard solve `2b4be3c5-c6c2-4b0e-8688-03a40a9fcbb8` and ODB extraction completed on one CPU. Generation 1 had 102 frames. The plane-stress simulation used N–mm–s–tonne, 1 mm solver thickness and 100 mm reporting width. The body seated in +Y over 1 s and the door closed in −Y over 1 s. At 2 s total, global RF2 was -0.055478040128946304 N at PANEL-1 reference node 291. The signed load along −Y was 5.54780401289463 N at the reporting width, or 5.894541763700545 N with display 係数 1.0625. The published history matched the MCP result. Mesh sensitivity and physical correlation were not assessed.


## R2 single-section 2D compression · 7 December 2026

The licensed Abaqus/Standard run `a46f91cc-e1ef-47da-8821-0ca18c68311d` completed on one CPU. ODB extraction published generation 1 with 102 frames and saved the local portable result. Import `c49650ec-ffad-4c5b-a613-e14a978c9728`, mesh `c2288835-370e-4afb-96a8-c8d9f20f02d4`, and deck `f57e44ea-ef7e-4385-9475-4415102edc21` completed through the Abaqus QOL MCP server.

The door, body and seal vertices matched D1 of the archived R2 assembly after an XY translation of (+28.172467, +14.077526302) mm. The new run used the same E27H v1 material and panel motions. The 0.5 mm target mesh had 431 CPS3, 1,273 CPS4R and 211 R2D2 elements. The fixture used 18 unique nodes transferred from that D1 section. Seven boundary points matched to numerical precision, and the remaining points moved by at most 0.06921 mm onto interior mesh nodes.

The 2D plane-stress model used N–mm–s–tonne, 1 mm solver thickness and 100 mm reporting width. The body seated 10 mm in +Y over 1 s, then the door closed 10 mm in −Y over 1 s. At the Closing endpoint (total time 2 s), reference node 340 in PANEL-1 gave -0.04256291314959526 N in global RF2. Projecting onto −Y and reporting at 100 mm width gave 4.256291314959526 N, or 4.522309522144496 N with display 係数 1.0625. The MCP result matched the published history. Mesh sensitivity and physical correlation were not assessed.


## Single W/S MCP submission and final load · 7 December 2026

A local stdio client selected a registered material by name, resolved the synthetic rectangle's bottom edge to fixed mesh nodes, prepared its deck, saved its model and submitted with the CPU argument omitted. The worker recorded one CPU. Abaqus/Standard and extraction succeeded for run `6e51b163-56b3-4e7e-8101-bf360f5c41d7` (generation 1). At total time 0.200000003 s, Closing travel was 0.800000 mm. The signed reaction of PANEL-1 reference node 30 projected onto (-0.5, -0.8660254) was 464.568629 N for 100 mm reporting width and 1 mm plane-stress thickness. The MCP returned 929.137257 N at display multiplier 2. The portable result reopened with the same load. The browser regression used a separate manufactured result to verify the multiplier link and reopening at ×1.

An initial synthetic submission `4b195572-519c-40b4-9755-4b7edd7d7003` selected the model's first material card (hyperfoam) and returned 75.018858 N. Inspection of the decks identified the different assigned material. The repeat above selected the original region's linear-elastic card and reproduced the archived 1 W/S, 1 door reference value. These are solver, extraction and reporting checks for the synthetic section. Numerical sensitivity and physical correlation were outside this check.

## OTR weatherstrip DXF export · 7 December 2026

Chromium downloaded the undeformed surface from the saved synthetic OTR model and both deformed drawings from its reopened Abaqus/Standard 2026 result, run `05b52756-278a-489a-951a-8fd6f3d6e955`. At Followability frame index 21, a DXF readback found 476 surface triangles with 240 distinct vertices. Every vertex matched an original WS-1 assembly coordinate plus its archived nodal displacement. The closed XY outline on global Z = 0 enclosed 7.9414817172 mm², matching the sum of the displaced end-face element areas within 1e−8 mm². These checks reused the archived solve. Manufactured geometry independently exercised cavity walls, internal-face removal and missing displacement.

## Section boundary resampling · 7 December 2026

Generated two meshes from the local saved OTR reference section with 36 arcs and 13 lines. Both used a 3 mm profile target, the same lengthwise stations, quad recombination, and no local size overrides. Unique section edge lengths were calculated from the starting faces of the swept elements.

| Measurement | Original sizing | Resampled boundaries |
|---|---:|---:|
| Swept solid elements | 96,390 | 20,196 |
| Median section edge length, mm | 0.277 | 0.867 |
| Section edges shorter than 0.15 mm | 238 of 1,890 | 0 of 477 |
| Maximum measured contour deviation, mm | 0.015392 | 0.015667 |
| Bonded nodes | 574 | 574 |

Both meshes passed the section shape and contour checks. The local comparison used `.local/otr-supplied-a33d130/models/OTR-supplied.aqmodel` and exercised mesh generation only. Followability response sensitivity at these two discretizations remains unmeasured.

## Multi-W/S door-side pressure · 7 December 2026

The local Abaqus/Standard 2026 run `90f98f08-c7ec-46c4-b38e-7fb5c801219d` completed Body seating and Closing with two synthetic W/S, two doors and two bodies. Solver and extraction both succeeded. The result contained 42 frames. The model used N-mm-s-tonne and 1 mm plane-stress thickness. The 100 mm reporting width applies to total force. Contact pressure is nodal CPRESS in MPa, displayed in kPa.

A separate read-only Abaqus Python check found only PANEL-1 and PANEL-2 in the submitted DOOR_PROFILE_NODES set. At the final Closing frame, all nine recorded pressures on each door agreed with the ODB at the same instance and node label after conversion to kPa. Peak pressures were 2236.717 kPa on PANEL-1 and 2257.093 kPa on PANEL-2. Each door had a nonzero normal contact-force vector. The all-component ZIP contained two door pressure CSVs. This check exercised panel attribution and extraction on one mesh. Mesh sensitivity and physical correlation were outside its scope.

Chromium also reopened the older 24-W/S result `630f5f79-fbe9-4195-9b8e-f3ba8ac72b97`, which recorded pressure on 24 doors and 24 bodies. The selector offered the 24 doors, and selecting the last door displayed its measured pressure and arrows. Exporting all components from this generation produced 24 door pressure CSVs.

## OTR XY restraint and OTR/Welt height change · 4 December 2026

Licensed Abaqus/Standard 2026 completed the 14 mm synthetic lipped OTR case with 12 mm of supported length, R8 and a 60° final tangent. Mesh `b69a0f3c-722a-42a9-a05b-079b094f10d0`, deck `13702a82-ded9-4944-88f6-87bb933c2ffa`, run `05b52756-278a-489a-951a-8fd6f3d6e955`. Extraction published 22 frames across Seating and Followability. Native ODB inspection found exactly 22 seal nodes on the starting face. Their maximum |U3| across both steps was 5.52 × 10⁻³⁶ mm. Unbonded nodes on that face moved up to 0.1891 mm in plane. The free tip reached |U3| = 1.7361 mm. The largest final bonded-node target error was 5.76 × 10⁻⁷ mm.

An independent ODB calculation recovered the moving floor normal and datum from separated bonded nodes at each supported station and extended the last measured tangent across the free tip. All 352 browser values matched these measurements within 1.71 × 10⁻⁶ mm. Final peak height changes ranged from −0.03091 to +0.01780 mm. For the retained licensed Welt result `dc88692d-6971-4e3c-93cc-d595d875b61f`, all 418 plotted values agreed with max(Y + U2) − max(Y) from the original coordinates and nodal displacements. An OTR result predating the constraint also reopened with the new graph.

The supplied `WS_OTR.dwg` passed import, mesh and new deck preparation with 902 bonded nodes, mesh `e4910384-3165-4158-a10d-6d2dc761bd48`, deck `ba039369-dc52-47fb-8924-5399e8fd3a94`. The solver measurements above belong to the synthetic OTR case. Mesh/increment sensitivity and correlation against an installed production seal remain outstanding.

## OTR starter geometry and live editing · 4 December 2026

A new OTR model imported the supplied `WS_OTR.dwg` with the round starter settings. These were 100 mm of seal, 80 mm of supported guide, a 30 mm bend radius, a 40° final tangent, a 30 mm floor at 10° tilt, and a 20 mm wall at a +10 mm toe offset and 110° inside angle. Mesh `e2082eca-b0a7-49c6-90de-eaa7f565809b` included 902 bonded nodes. Deck `522164c0-643d-4c8e-ba8d-1c14ad6a6667` prepared with illustrative rubber. This check covered import, meshing and preparation. The licensed fixed-floor case below used the dimensions recorded for that case.

## OTR wall-only seating · 4 December 2026

Abaqus/Standard 2026 completed the two-step fixed-floor installation through the local API, worker and native extractor. The synthetic lipped section had initial wall interference, a 14 mm seal, a 12 mm supported guide, R8 and a 60° final tangent. The floor tilt was 13.3925°, the wall angle 109.3925° and the wall toe +2.15 mm. The specified 1.25 mm starting translation at +48° placed the rigid wall at (+0.928931, −0.836413, 0) mm relative to its seated position. Mesh `98d5945c-7f65-4682-83dd-f0bbc7810c85`, deck `a41a25cb-66b9-40be-8553-760122b5a566`, solve `bcfb0c0e-d706-4026-a65c-c921a89372c0`.

An independent Abaqus Python read checked every retained frame of both steps. The maximum displacement of any floor node was 2.81e−45 mm. The 70 bonded nodes moved by at most 2.27e−38 mm during Seating. The wall's maximum deviation from its commanded translation was 3.51e−8 mm, and its maximum drift after Seating was 6.86e−35 mm. The final bond position error against the analytic guide was 5.76e−7 mm. Peak retained contact pressure at the end of Seating and Followability was 1.09532 and 1.01731 MPa, respectively. End-of-step ALLSD/ALLIE was 1.62e−5 and 5.69e−5. Extraction yielded 22 frames and 352 station rows. The portable result reopened with separate floor, wall and rubber instances.

The supplied `WS_OTR.dwg` also prepared a new fixed-floor mesh `be20d1bd-479c-4860-9398-85505f614ff8` (902 bonded nodes) and deck `b86d7602-eeb6-49f6-a9aa-3e73865d9375` with illustrative material and automatic start distance. This is a preparation check. The licensed figures above are from the synthetic geometry. A mesh/increment refinement study and production comparison remain outstanding. The following December 4 checks record the earlier joined-channel implementation.

## OTR bonded installation · 4 December 2026

The supplied `WS_OTR.dwg` imported through the OTR workflow as one seal with both cavities. Mesh job `12579b35-c364-495e-a516-a0409cff1b67` produced 120,922 seal nodes, 89,964 C3D8RH bricks, 30,294 C3D6H wedges and 902 prescribed footprint nodes on the supported length. The selected central land retained its 0.6981 mm stand-off. The reference floor tilt aligned the section with no required tool retraction. Deck job `0e2fa5a1-565d-49b9-9fcd-47d46f078435` succeeded with an illustrative neo-Hookean material. The supplied section was verified through deck preparation only. The native CAD measurements below are independent of the mesh.

Three locally licensed synthetic checks used the ordinary API, worker, Abaqus/Standard 2026 and ODB extractor. The synthetic section is a lipped solid with a flat mounting land. All three have a 14 mm seal, 12 mm supported length, 5 mm wall and 70 bonded nodes. The curved guides have R = 8 mm and a 60° final tangent from −Y toward +Z. The comparison independently calculated final targets from the input dimensions, checked all bonded-node displacements and verified that the overhang has no prescribed footprint. The station-zero section peak measured from native ODB coordinates matched the extracted CSV to within 0.000001 mm at the end of both steps.

| Synthetic geometry | Mesh / deck / solve IDs | Maximum final bond position error, mm | Peak retained CPRESS at end of Seating / Followability, MPa | Extracted frames / station rows |
|---|---|---:|---:|---:|
| Curved, initially clear. Floor tilt 6°, wall 90°, toe +3.5 mm | `4ff953ac-4513-4a28-9801-bb57849a6ec6` / `a14c6302-3a45-4c13-a117-c8a066ca8070` / `2bdedb08-ceec-4270-944f-ff90f029c744` | 5.72e−7 | 0 / 0.04227 | 22 / 352 |
| Straight, interfering lip. Floor tilt 6°, wall 90°, toe +2.3 mm | `59b348c6-3078-4994-9a75-3127ea2535a3` / `ca339e8f-3e7f-4374-b05f-17e28d37ca07` / `a4422f3a-385d-4acd-a8cb-6de227e254c2` | 1.96e−37 | 11.34095 / 11.38336 | 22 / 286 |
| Curved, interfering lip. Floor tilt 13.3925°, wall 109.3925°, toe +2.15 mm | `d50adc07-7830-4593-934a-02e8c5b1fcc7` / `116d64d0-7133-405f-8821-604238aaf22c` / `48ce24b0-cb18-4e01-98ae-7ede2648bde5` | 5.75e−7 | 1.09699 / 1.01731 | 22 / 352 |

CPRESS is the maximum available native contact-pressure sample in the end frame, including all retained contact output. For the straight and curved interfering cases the respective end-of-step ALLSD/ALLIE ratios were 5.35e−6 / 2.40e−5 and 4.22e−6 / 5.55e−5. The product export records the section peak along the local target-floor normal and the projected nominal wall gap in mm. A portable result reopened in the browser with a 3D viewport and the expected station CSV. Mesh and increment sensitivity and correlation against an installed production strip remain open. Discrete clip behavior is outside the continuous-bond approximation.

An additional curved trial with a 90° wall and toe at +2.3 mm combined the tighter straight-case interference with the R8 bend. Earlier seating attempts exhausted solver cutbacks. Trial `8fefe903-8309-43ce-927b-6667d6f4c46e` used the single-sided tool and lateral approach. It was stopped during seating after the solution had remained near 92.8% of the step for more than 50 increments. This tighter curved configuration has no completed result. The measured-angle curved trial above achieved both steps and nonzero native contact pressure.

## OTR W/S native geometry confirmation · 4 December 2026

NX 2306 opened a local copy of `3D_Seal_Followability_OTR.prt` (SHA-256 `1c5fd94d44dd04d501b82c417c814addc382ebcce80dfa1ccecf8306df7c4e92`) with zero unloaded parts. The part contains a straight weatherstrip solid extruded from Z = 0 to +100 mm and a swept, two-face panel sheet. The application DWG reader decoded `WS_OTR.dwg` (SHA-256 `ae1c1e6dca2485312d710e06ec8922a5c717adf908c3e54ceca94ea08ea1a7b3`) in declared millimetres. Both source files retained their original checksums. The following measurements describe the reference geometry before loading.

| Feature | Native reference measurement |
|---|---|
| Floor at Z = 0 | Passes through (0, 0). Transverse tilt +13.392498° from +X toward +Y. Full width 27.957394 mm. |
| Floor/wall junction | (X, Y) = (10.500000, 2.500000) mm. Signed distance along the floor from the origin +10.793517 mm. |
| Wall at Z = 0 | Length 22.500000 mm, inside angle 109.392498° from the floor ray pointing into the usable panel. Absolute direction 84° from +X. |
| Baseline | Starts at (0, 0, 0) along +Z. YZ arc R = 30 mm turns 47.789895° toward −Y. Final tangent angle 42.210105° from −Y toward +Z. |
| Developed guide length | 25.022731 mm arc + 54.968614 mm tangent = 79.991345 mm. The end is (0, −50.558952, 59.151315) mm. A root-aligned 100 mm seal has 20.008655 mm beyond the defined guide. |
| Underside at the origin | Two rounded feet near X = −6.002 and +5.995 mm reach the floor. The central flat, DWG handle `126`, spans X = −4.040907 to +4.034810 mm at Y = +0.698076 mm. The tape footprint remains a setup assumption. |

The end-section comparison evaluated the extrema of the DWG exterior lines and bounded circular arcs along each panel-face normal. Each closest-point projection fell inside its finite panel segment. In the as-drawn pose the largest overlaps at Z = 0 were 1.405015 mm into the floor and 0.954693 mm into the wall. Rotating the seal alone by +13.392498° about +Z through the datum left a floor overlap of 0.000033 mm and a wall clearance of 1.428993 mm.

An independent NX minimum-distance check used detached copies of the native solid and both panel faces. The panel face bounds were identical before and after the rotation. The as-drawn solid intersected both faces. For the rotated 100 mm solid, NX returned zero minimum distance to the floor and 1.428993 mm to the complete wall, attained at Z = 0. The wall contact can start open. Later contact and the installed shape require a solve.

The raw DWG importer retained the two inner contours as filled regions and reported the exterior as open. Line `11D` retraces part of `11E` on the underside of the lip. Removing `11D` from an in-memory inventory produced one material region with two cavities and no excluded exterior curves. The resulting analytic section area was 126.4181 mm². The independent NX solid volume divided by its length gave 126.4198 mm². No drawing was overwritten.

This check covers geometry, import topology and initial placement. No Abaqus job was submitted. Reproduction journals, local geometry and the section and guide comparison (local evidence: ../.local/otr-reference-check/otr-cad-confirmation.png) are on the verification workstation.

## Optional 2D contact pressure output · 4 December 2026

The synthetic 20-strip, 20-door and 20-body assembly ran twice on one CPU with Abaqus/Standard 2026 through the API, worker and ODB extractor. Both runs used mesh digest `b48604dc9e728ad59154bc768cfcef218520c9c1a7b22395e9be4f48cefec612`, the same reviewed fixture, contact laws and oblique Body seating and Closing steps. Each step lasted 0.2 s. The second deck omitted the global contact stress and panel contact force output requests.

| Pressure output | Run ID | Solver stage | Extraction and local save | File packaging within that time | ODB bytes | .aqresult bytes |
|---|---|---:|---:|---:|---:|---:|
| On | `8b44ca82-bf55-4bb4-9ce6-a9990d636264` | 42.31 s | 19.79 s | 0.33 s | 15,129,976 | 1,760,155 |
| Off | `8fac38f4-a296-464c-86f6-4910a3daf704` | 37.89 s | 16.16 s | 0.26 s | 11,311,484 | 1,304,231 |

Both solves, extractions and file publications succeeded. The 42 frames in each run cover both steps. The final frame contained CPRESS and aligned panel pressure only in the enabled case. The full force–displacement history CSVs were byte-identical (SHA-256 `9c200fcd20f19808ab427f4b57ee54736b8ac8c175698e8f274dc780d12bc87b`). Each timing is one wall-clock observation including worker and launcher overhead on local storage. Production model timing, network save latency, mesh sensitivity and correlation with physical measurements were outside this comparison.

## Welt peak Y over the full XY profile · 4 December 2026

The existing Abaqus/Standard 2026 ODB for run `2ad04c90-11ac-4f7e-a68f-7cc15fc1dc63` was read again without resubmitting the solve. An independent Abaqus Python comparison grouped native WS-1 nodes by their original Z coordinate and computed the largest global Y + U2 in each group at each frame. All 418 values (38 stations × 11 frames) matched the new extraction, the plotted samples in Chromium and the downloaded CSV for both the original and newly extracted portable results. The native running-preview reader also matched the final 38 values.

For this seal the vertical span and peak agreed at every sampled station and frame. The final station peaks ranged from 14.916162 to 15.913875 mm and the final peak at 100 mm developed length was 15.400184 mm. At each station the highest node at the final frame was also the highest at the initial frame. A separate synthetic regression exercised a switch of the highest node, a negative peak, a translating section and a missing displacement. Original result bytes were unchanged. Local verification files are in `.local/welt-peak-y-check`.

## Deformed XY section and integration-point stress · 4 December 2026

The supplied two-material Welt profile ran through the normal mesh, deck, Abaqus/Standard 2026 solve, ODB extraction and portable result workflow. This case retained its saved 1.0 mm profile and 2.8 mm longitudinal mesh settings. Mesh `fc278341-faeb-4339-9f64-b8bb38880ebe`, deck `b6eafc83-ed75-4a31-a456-a56260280cc0`, run `2ad04c90-11ac-4f7e-a68f-7cc15fc1dc63`.

An independent Abaqus Python read recovered the native MISES invariant. All 207,570 published integration-point values across 11 frames matched the native invariant at the same instance, element and integration point. The maximum absolute difference was 0 MPa. The final frame contained 18,870 integration-point samples and peaked at 2.4661355 MPa in element WS-1:445, integration point 2. Chromium reopened the portable result, selected von Mises, displayed the MPa legend and switched back to displacement.

The final-frame DXF downloaded from that viewer contained two closed polylines on global Z = 0, an exterior and one cavity. Their net area was 84.5424954 mm². An independent union of the 475 deformed ODB end faces had zero boundary distance and zero symmetric-difference area against the DXF at the precision of the comparison. NX 2306 imported the DXF as 197 line segments forming two closed loops. Every NX endpoint was at Z = 0 and the XY bounds matched the ODB within 10⁻⁶ mm. The supplied geometry, result and native comparison files are stored locally under `.local/welt-xy-stress-4941a10`. These checks establish output agreement with the ODB. Physical correlation still requires a measured seal.

## Welt XY symmetry and geometry export · 4 December 2026

A repeat of the supplied two-material case used the saved model, the 1.0 mm profile mesh and the 2.8 mm longitudinal maximum. A fresh two-CPU Abaqus/Standard 2026 solve applied `ZSYMM` to the 556 nodes on the Z = 0 end face. The Y-constrained base and XZ guide kept their previous definitions, with the origin guide’s U3 supplied once by symmetry. Mesh `f2730a36-9636-4f1b-8c2e-a668c58f1bb1`, deck `09509fd8-e6ef-448a-a21d-31e27ce30b66`, run `dc88692d-6971-4e3c-93cc-d595d875b61f`.

An independent Abaqus Python read verified that the ODB symmetry set exactly matched the original Z = 0 nodes. Across 11 frames their maximum absolute U3 was 6.98 × 10⁻³⁶ mm or less. Maximum absolute in-plane U1 and U2 were 7.70739 and 2.19386 mm. For each station the check tracked its original XY-section nodes and recomputed max(Y + U2) − min(Y + U2). All 418 plotted heights agreed within 10⁻⁷ mm.

Chromium reopened the published portable result and downloaded the final-frame simulated and mirrored shapes at actual displacement scale. Independent binary STL reads matched the deformed native coordinates to STL precision. Each edge belonged to two facets and the mirror contained no facets on the join plane. The global Y = 0 DXFs each contained one closed outline, with no internal mesh seams. Their areas agreed with the corresponding coplanar STL footprints within 0.00025 mm².

| Final-frame export | STL facets | Signed material volume (mm³) | DXF footprint area (mm²) |
|---|---:|---:|---:|
| Simulated seal | 16,408 | 9,095.204 | 1,725.973 |
| Mirrored assembly | 30,986 | 18,190.408 | 3,451.947 |

NX 2306 imported both STLs as faceted bodies with these facet counts. It imported the DXFs as 110 and 184 line segments, respectively, with all endpoint Y coordinates equal to zero. The mirrored DXF spanned Z = −80.598978 to +80.598978 mm. The XZ setup diagram for L = 100 mm, R = 40 mm and α = 37.409141° agreed with the solver target endpoint (65.968019, 0, −70.218299) mm. The original material cards are illustrative. The local package and four exported files are under `.local/welt-symmetry-d918c6c/`.

## Partitioned Welt profile and running-frame verification

On 3 December 2026, NX 2306 opened the supplied reference part and reported L = 100 mm, R = 40 mm and α = 37.409141°. The supplied `WS.dwg` was split in the XY plane at Y = 1.5 mm before sweeping. Two illustrative neo-Hookean materials used C10 = 1.5 MPa in the base and 1.0 MPa above it, both with D1 = 0.05 MPa⁻¹ and density 1.1 × 10⁻⁹ tonne/mm³. The original hollow space remained open.

Abaqus/Standard 2026 completed the two-CPU solve, extraction and portable publication. Mesh `078521f5-b857-48a7-a3d7-7641a930c102` used a nominal 1.0 mm section size and 2.8 mm longitudinal maximum. It contained 21,128 nodes, 16,280 C3D8RH bricks, 1,295 C3D6H wedges and 722 Y-constrained base nodes. The 37 intervals spanned 100 mm with a maximum of 2.75151 mm. No initial element-distortion warning appeared. Deck `f171ab3a-35de-4dcc-89b9-c5b6ed9d17e7` produced job `8e7fcafc-85b4-4d05-8f4d-0293f8858839`. An independent native ODB read reconstructed all 418 CSV rows across 11 frames. Maximum absolute base U2 was 1.58 × 10⁻³⁶ mm or less. The final guide error was at most 0.000003963 mm and the final section heights ranged from 14.84903 to 16.00594 mm. The straight guide chords summed to 99.993424 mm. Chromium reopened the model and result and downloaded a byte-identical station CSV (SHA-256 `cbb8751ceec6fd8a4887cd4e7b8e353199faaf59591a7b6a38b13534fa454882`).

During the active solve, native preview requests first reported waiting, then returned increment 0 and increment 4 (0.1 s, maximum displacement 7.60385 mm). Both snapshots matched the published instance topology, every nodal displacement and all 38 heights at the same frame. A second licensed run, `604e3a2e-3f4a-4b6b-8678-c930ab44360f`, exercised manual refresh directly in Chromium on increment 4 at 0.1 s. Enabling a three-minute interval and advancing the browser clock requested a second native frame at increment 6 and 0.2 s. That run also completed final extraction and publication. A separate read on the completed two-door native ODB `cc9c99e3-6241-485c-8ca7-cf9f063f3b5c` matched the closing frame and 51 samples on each panel’s force–displacement curve. This checks the reader on both formulations. Physical correlation and a run on the target Abaqus 2024 release remain outstanding. The checked two-material model and result are stored locally under `.local/welt-supplied-profile-40f5d32/models/`.

## 3D Welt W/S followability · 3 December 2026

The supplied `WS.dwg` was imported locally as one hollow seal section. Its straight base crosses the drawing origin between CAD vertices. NX 1953 reported that the supplied reference part had been saved by a newer NX release. The DWG and the angle dimension in the supplied illustration provided the geometry and angle convention for these runs. L = 100 mm was selected for verification. R = 40 mm and α = 37.4° give a 52.6° turn and a 36.722 mm circular segment. The rest of the 100 mm is straight.

All runs below used local Abaqus/Standard 2026 on two CPUs through the API, mesh worker, deck writer, solver, ODB extractor and portable result publisher. The material was illustrative neo-Hookean rubber with C10 = 1 MPa, D1 = 0.05 MPa⁻¹ and density 1.1 × 10⁻⁹ tonne/mm³. Each result contains the initial state and ten subsequent native frames.

| Case and job | Nominal section size / longitudinal intervals | Nodes / solids / Y-constrained nodes | Maximum final guide error | Final section height range |
|---|---|---|---|---|
| Rectangular synthetic, L = 20 mm, R = 8 mm, `946411cd-f513-4e56-bb1b-d4fc74878daa` | 1.3 mm / 12 | 325 / 204 / 91 | 0.000000345 mm | 2.03997–2.14329 mm |
| Supplied hollow section, `4e9d2c46-924c-4e2c-879c-38682cdfe232` | 1.3 mm / 24 | 14,350 / 11,520 / 425 | 0.000004681 mm | 14.84927–15.94612 mm |
| Supplied hollow section, finer mesh, `1e015d3b-62a2-4732-ac7b-8b7e29d6f9e9` | 1.0 mm / 36 | 23,902 / 23,040 / 703 | 0.000004523 mm | 14.83008–15.78082 mm |

**ODB comparison.** An independent Abaqus Python read reconstructed each guide position and each section height from native coordinates and `U` and compared all station/frame rows with the CSV. The final target was independently calculated from L, R and α. On the supplied section the maximum absolute base U2 at any saved frame was below 1.4 × 10⁻³⁶ mm. The nominal run’s target tip was (65.974151, 0, −70.210279) mm. The undeformed nominal mesh height was 14.89428 mm.

The final finer-mesh repeat, `33ff0213-965c-451d-b0d4-88f90809b065`, used the explicit static Welt template. It reproduced the 37-station result and all 407 CSV rows agreed with the independent native ODB read. Chromium reopened its portable model and result, confirmed deck readiness, displayed the final 3D field and U3 selector, and downloaded a byte-identical station CSV. The model and sibling result are under `.local/welt-supplied-verified-b2e9175/models/`. The input-deck SHA-256 is `086ef1010fcc17e7cc9ccab8c5be7501b4e15f740c59b800ca16679ec6613867`. The station CSV SHA-256 is `8a94306e0b521574c0c577de73a95240aea89517fad942c7bd44b4bf6f26b3b8`.

**Discretization.** The target developed length is 100 mm. Summing the guide’s straight chords gives 99.98934 mm on the nominal mesh and 99.99342 mm on the finer mesh. The nominal deck used 11,520 C3D8RH bricks. Abaqus flagged 48 initially distorted elements. The finer mesh used 16,452 C3D8RH bricks and 6,588 C3D6H wedges and had no element-distortion warning in the input report. Refining both mesh directions reduced peak final height by 0.16529 mm (1.04%) and minimum final height by 0.01918 mm. This is a two-mesh sensitivity comparison. Production acceptance needs the measured material law, installation dimensions, an agreed distortion metric and physical correlation.

The first development deck (`e97c65f8-18ca-48d0-a0f5-5f15c3e4c8e6`) failed input processing because the Standard general-contact definition was placed inside the step. The successful decks define contact in model data. The native part, drawing, ODBs, databases and portable packages remain local. The target 2024 solver release has yet to be exercised for this formulation.

The 29 November UI and documentation pass added no licensed case or physical measurement. Browser layout and file-binding reproductions are recorded in the [implementation report](implementation-report.md). The separate APLR partition case below is a licensed native run. For other engineering decisions, use the case-specific model, mesh, output and limitations recorded below.

## Single-set compatibility and 20 to 24 weatherstrips · 3 December 2026

Six synthetic 2D plane-stress cases ran through portable model open, mesh preparation, mesh-node mounting, deck preparation, one-CPU Abaqus/Standard 2026, native ODB extraction and portable result publication. Every solver and extractor completed. Each W/S was a 4 × 3 mm rectangle with its bottom edge fixed. Adjacent strips were 12 mm apart by origin. Each door closed 0.8 mm at −120° from +X. Where fitted, each body first seated 0.36 mm at the same angle and held during Closing. Each step lasted 0.2 s. The nominal mesh size was 0.8 mm. The force column is the final signed door reaction along the closing direction for a 100 mm reporting width and 1 mm solver thickness.

| W/S | Doors | Bodies | Solver job | Frames | Final door reaction (N) | ZIP members |
|---:|---:|---:|---|---:|---:|---:|
| 1 | 1 | 0 | `14abff4e-0aea-49fb-adaa-23bf844599b7` | 21 | 464.568629 | 13 |
| 1 | 1 | 1 | `4d661773-d777-40d2-bd26-dad3582b71c2` | 42 | 476.405510 | 19 |
| 20 | 1 continuous | 0 | `32f37f14-f420-4810-ab3f-a4ab0888bf84` | 21 | 9291.449994 | 70 |
| 20 | 20 | 0 | `60c40977-d033-4ea0-b202-ffd516e66305` | 21 | 9291.601906 | 184 |
| 20 | 20 | 20 | `91213525-f65c-493c-81ae-efa924b9cfe4` | 42 | 9529.503252 | 306 |
| 24 | 24 | 24 | `630f5f79-fbe9-4195-9b8e-f3ba8ac72b97` | 42 | 11435.104110 | 366 |

A separate read-only Abaqus Python pass checked every exported panel force sample, each selected total, each rigid reference's step-end displacement, and final-frame nodal U and CPRESS against the ODB. Numerical tolerance was 10⁻⁶ × max(1, |reference|), with native MPa converted to kPa. All strips had nodes in the fixed set in every frame. The largest displacement at a fixed node was below 1.3 × 10⁻³⁶ mm. The 24-set case had 1,008 individual force samples, 1,296 exported geometric nodes and 288 recorded final pressure samples across 48 profiles. The single-set deck requests profile pressure on the door. Each single-set step still has its own measured active-panel reaction. The continuous door had one reaction curve, and all 20 independently mounted strips displaced by more than 0.45 mm in the closing Y direction at one or more nodes.

The largest relative difference between a multi-strip final force and the corresponding single-strip force multiplied by the strip count was 0.0147% (rounded up). This is a repeated-section comparison at one mesh size and time setting. Mesh sensitivity, real-section correlation and target-version Abaqus 2024 verification remain open. The project schema permits 512 components in total. Mesh and CAD complexity limits also apply. The largest case exercised here used 72 components.

Chromium reopened all six portable results in an isolated data root and downloaded their final-frame ZIPs. The three repeated-panel runs selected the last panel for a force or pressure graph and excluded the first door from their downloads. Their browser ZIPs contained 39, 59 and 71 selected components respectively. The individual deformation images fit their own sections and the assembly image preserves their spacing. All-component ZIPs and the six native ODBs remain in the ignored local verification directories.

## Multiple weatherstrips and shared panel motions · 3 December 2026

Two synthetic 2D plane-stress assemblies ran locally through the API, worker, Abaqus/Standard 2026 and read-only ODB extraction on one CPU. Each had two rectangular strips, two rigid door profiles and two rigid body profiles. Seven mounting nodes on each strip were fixed in space. Both steps lasted 1.0 s. Coordinates are in mm, forces in N, time in s and mass in tonne. Angle is counterclockwise from +X. The solver section thickness was 1 mm. Displayed forces below use a 100 mm reporting width and the signed projection of the active reference reactions onto the prescribed direction.

| Case | Job and evidence | Measured results |
|---|---|---|
| Different initial door gaps | `c96709c5-8e6f-45d7-8d39-633214073553`, INP SHA-256 `71e50658…`, ODB `c2062415…` | Both bodies went +0.2 mm in Y without contacting. Both doors went −0.6 mm in Y. The first saved samples above 1 µN raw projected reaction occurred at strokes 0.204 and 0.408 mm for initial gaps of 0.2 and 0.4 mm. Final door RF2 values were −4.025207 and −1.806601 N. The combined reported closing load was 583.180845 N. Solver and extraction succeeded, 102 frames. |
| Both groups at −120° with contacting bodies | `cc9c99e3-6241-485c-8ca7-cf9f063f3b5c`, INP SHA-256 `d482d6fd9a9a4b03964e19d6cffdfba00584fda77805088dcbb21e61c0027b6d`, ODB `966cde31591dbf73921c210b416166adf3fbe0bd355a72351f182390f47639cd` | Both bodies attained (−0.180000, −0.311769) mm and held during Closing. Both doors attained (−0.400000, −0.692820) mm. At the end of seating, body loads were 52.343386 and 52.464528 N. At the end of Closing, door loads were 485.069558 and 266.322832 N, totaling 751.392389 N. Maximum fixed-node displacement across both steps was 9.47 × 10⁻³⁷ mm (rounded up). Solver and extraction succeeded, 102 frames. |

An earlier oblique execution (`fbf61d54-cb34-499f-a33d-e65d3e7a4f4f`) completed with pressure requested on the two doors. The final oblique result recorded nodal CPRESS on all four rigid profiles. Run-wide peaks for PANEL-1, PANEL-2, BODY-1 and BODY-2 were 2259.191, 1148.828, 487.794 and 441.070 kPa. At the final frame, every available pressure CSV entry agreed with the ODB general-contact nodal field after the MPa-to-kPa conversion. All 108 exported geometric-node U1/U2 pairs and all synchronized force CSV samples agreed with independently read ODB values within a tolerance of 10⁻⁶ × max(1, |reference|). Both step-end motions were checked for all four references. Each selected DXF reopened with millimetre units and polyline geometry. A new local data root reopened the saved model and result. Browser verification covered fixed-node selection on both instances, switching panel histories, selecting a body pressure profile and downloading a subset ZIP.

The two-step oblique run reported four data-file warnings concerning double-sided general contact, out-of-plane thickness and exact output times, plus two message-file warnings about six initially unconnected regions. The vertical case also completed with four data-file and two message-file warnings. These cases exercise solver execution, extraction and file interchange. Mesh/time sensitivity, contact between two touching weatherstrips, correlation to physical measurements and an Abaqus 2024 run remain separate checks.

## Independent meshing review · 30 November 2026

The original saved-file fingerprint `0b9e3054…` and the agent's retained mesh digest `7c8475fd…` matched the reported values. A fresh API portable-open and worker run on the pre-review implementation reproduced that mesh byte for byte. The forced 0.4 mm / 192-elements-per-turn inversion, both algorithm choices, the example 1.4 mm retry, and the APLR 261-label and OTR 80-label portable restores also reproduced.

Two synthetic checks failed on that implementation. On a 0.035 mm strip, an FE vertex was 0.030 mm from its own wall and 0.005 mm from the opposite wall. The maximum over the ring samples was only 0.015 mm. A separate 0.010 mm strip with a point pinched to zero thickness also passed the old boundary check. The revised checker measures the first case at 0.030 mm and rejects the second for an invalid material contour. A straight, intact 0.010 mm strip meshed at 0.1 and 0.02 mm nominal size with zero measured boundary deviation. These synthetic strips use mm and plane stress.

| Reviewed mesh job or case | Result |
|---|---|
| Supplied model, saved 0.5 mm with recombination | First-attempt job `e020c3e0-8df6-4c00-bcbd-93bf70499041`. Mesh SHA-256 `6c01c79446463ea3f3c600dec711cdf527fa0f1b2fd62674f996f9a530f7f81b`. Only the boundary evidence differs from the earlier mesh file. |
| Saved topology | 2,514 nodes, 1,491 CPS4R, 517 CPS3 and 555 R2D2. Both cavity interiors have zero area covered by material elements. All 417 exposed seal sides match their CAD node pairs. Material area 136.883943 mm² and minimum signed corner cross product +0.00045385 mm². |
| Supplied model with 1.0 mm global size | Worker job `7100f6c3-4201-41d3-992d-65a17de2c4d1`. Attempt 1 exceeded tolerance on arc 99 at 0.023229 mm. Attempt 2 passed at 0.017547 mm with 331 CPS3, 1,038 CPS4R and 404 R2D2. |
| Built-in example at 1.4 mm | Pass on attempt 2 at 0.019269 mm. Corrected arc node counts give 105 CPS4R and 18 R2D2. |
| Forced inversion | Algorithm 6 failed on element 3235. Algorithm 5 at the same size and curvature passed at 0.001505 mm with 15,880 CPS4R, 8 CPS3 and 1,694 R2D2. Explicit triangle-only mode passed at 0.001589 mm with 27,224 CPS3 and 1,694 R2D2. |

Two separate failure-injection worker jobs exhausted recovery for a persistent inversion and for a persistent pinched contour. Each returned a failure diagnostic and published zero mesh artifacts. Historical portable meshes retain their original measurement records.

These checks establish sampled CAD boundary fidelity and material contour topology at zero displacement. Contact onset, through-thickness resolution for a specified response, solver convergence and physical correlation require separate engineering evidence. No solver or extractor was launched for these mesh replays.

## Meshing fidelity and bounded recovery · 2026-11-30

The reverse fidelity check now measures the true nearest source segment. On the disposable
`meshingTest.aqmodel` copy at 0.5 mm with recombination, one normal API → worker mesh job
`09db7f40-6084-4654-9fd0-b663b245645e` completed on the first attempt with mesh digest
`7c8475fdd93dfca18e4c5a4f230706e39b041141fa36f02167e448b88c48948f`: **2,514 nodes**, **1,491
CPS4R**, **517 CPS3**, **555 R2D2**, maximum boundary deviation **0.011081 mm**, two empty
cavities, two rigid profiles, **417** exposed seal CAD node pairs (219 outer + 198 cavity),
material area 136.88394 mm² and minimum corner cross product +0.00045385 mm². This is an initial
mesh-geometry assessment; no solver response, convergence or physical correlation was evaluated.

A bounded recovery path is implemented for genuine failures: local refinement of the measured
offending CAD edges/rings, one algorithm-6 → algorithm-5 retry for an inverted element, a
triangle-review refusal for a failed quad-preferred job, and a six-attempt cap with per-attempt
diagnostics. A local forced 0.4 mm / 192-curvature stress reproduced the algorithm-6 inversion and
accepted the algorithm-5 result (15,880 CPS4R, 8 CPS3, 1,694 R2D2, 0.001505 mm). Explicit
triangle-only mode remained triangles (27,224 CPS3). The example model at 1.4 mm first measured
0.03274 mm and was accepted on recovery attempt 2 at 0.019269 mm (102 CPS4R, 4 CPS3, 18 R2D2). A
deliberately coarse 1.0 mm stress exhausted the bounded sequence with its offending cavity edge
recorded and published no mesh. The simplification distance defect was corrected separately with forward/backward ring tests
and historical APLR (261) / OTR (80) portable fixtures still load against their original mesh
digests. The saved 0.5 mm replay is the acceptance case for this change.

## OTR v2 partitioned bulb wall and 80-node fixture · supplied result · 2026-11-29

This case reuses the supplied `tejunsho_v2` pair; **no new solver was run**. The manual is internal
and is maintained under `docs/manual/internal/`. Working evidence is kept in ignored local storage.

| Item | Value |
|---|---|
| Drawing | OTR.dwg, 16,547 bytes, SHA-256 `39543a3cadf385da1eefa4192e3837138d448a10157986a41e73383f6f065f4e` |
| Partition | Two guides: (7.405723, 21.879437)→(7.845560, 20.579708) and (13.065748, 10.642080)→(14.667380, 8.919837) mm |
| Preview | 2 regions 86.432 / 34.629 mm², 4 split edges; mesh areas 86.479 / 34.647 mm² |
| Materials | Region 1 A E17 (grey, 1.2e-9 tonne/mm³); Region 1 B E27H (red, 5.5e-10); CAE hyperfoam N=1 LONG_TERM |
| Mesh | 2,160 nodes, 2,151 elements (CPS3 425, CPS4R 1,560, R2D2 166), 0.5 mm; digest `5db3ff0b…` |
| Fixture | 80 labels, hash `d9f040e6…`; saved extents x 2.706766–3.497977, y 10.413122–13.032119 mm |
| Deck | WSFIX 80, ENCASTRE; INP SHA-256 `6519608dd369c2dbb18a69e6d3abc94d4210e4633b08060c2571999945af0d32` = supplied job input_hash |
| Run | `85c6855d-346d-4a59-986d-29044c74c677`; solver/extraction Succeeded; 102 frames, 2.000 s |

### Setup

Body 14.14 mm at 45°, 1.0 s (Δ = 9.99849, 9.99849 mm; initial clearance 7.80929 mm; contact at
80.8% of travel); door 10 mm at −90°, 1.0 s. Solver thickness t = 1 mm; reporting width W = 100 mm;
total force normalization; door-pressure output enabled. Both cavities remain unassigned.

### Measured values (frame 102/102, 2.000 s)

- Probe `WS-1` node 385: **U2 = −4.732 mm** (×1).
- Door pressure peak `Section 2` node 536: station **13.2066 mm**, **28.3643 kPa**
  (0.0283643 MPa), CNORMF (0.0102348, 0.00968571) N.
- Closing force **6.0377 N** at W = 100 mm; **0.060377 N/mm**; RF2 = −0.060377 N.
- Reopening the same `.aqresult` reproduced node 385 / U2 −4.732 mm.

### Limitations

The result is supplied, not produced in this pass. The UI fixture clear/re-drag at printed precision
produced 78–81 boundary labels in rehearsal; the saved 80-label set and its exact INPUT hash were
verified, and the guide documents add/except recovery. Exact UI reproduction of the 80-label set
remains an open tooling/precision item.

## APLR partitioned seal · licensed native run · 2026-11-29

This is a **licensed Abaqus/Standard 2024 execution**, not a manufactured result. It supports the
APLR partition manual handoff. All APLR artifacts are local
under `.local/manual-aplr/` and must not be uploaded.

### Model and identities

| Item | Value |
|---|---|
| Drawing | `examples/APLR.dwg`, 52,493 bytes, SHA-256 `d4f4d58e7ef8982b7ff35830dfae8fb6e07c922aa8921373f8af4c0307f20169` |
| Partition | Region 1, guide (31.10, 36.00) → (31.10, 44.00) mm; seam x = 31.10, y = 38.147–39.973 mm |
| Children | `Region 1 A` body 114.714119 mm²; `Region 1 B` lip 4.885552 mm²; parent 119.599670 mm² |
| Cavities | Cavity 1 and Cavity 2 retained, empty |
| Mesh | 5,001 nodes, 5,272 elements (CPS3 1,209, CPS4R 3,883, R2D2 180); digest `5af492bffe552ca9…` |
| Mesh quality | 418 mesh-only spans; FE boundary deviation 0.004988 mm (limit 0.02 mm) |
| Fixture | 261 reviewed nodes, hash `e1f0c12f…`; INP WSFIX 261 labels with an identical label set |
| INP | SHA-256 `4aac2be6612f1b282adf2e7884b378a100fd683e399d84c323a2c9c0940dd2ad`; 2 solid sections REGION_1/2 |
| Run | `1983be30-5115-4aa7-b358-889b2f897146`; solver Succeeded, extraction Succeeded, publication Saved |
| ODB | 35,284,320 bytes, SHA-256 `d36c6b39e7baa48067ffd85f49fe0ef8784fafc232cd069783b6d23c1093e90b` |
| Result | 17,502,446 bytes, SHA-256 `472036c8a526be323ab583e84f3a69c2639b08a65f28eca48ec3709f00841efa` |

### Units and analysis setup

2D plane stress, N–mm–s–tonne. Solver thickness **t = 1 mm**; reporting width **W = 100 mm**;
force normalization total. Step 1 `Body seating`: body panel 10 mm at +90° (up), 1.0 s. Step 2
`Closing`: door panel 10 mm at −90° (down), 1.0 s. Angle convention: +X = 0°, +Y = 90°, positive
counter-clockwise. Contact is hard with friction 0.7 for the door↔seal and seal↔seal pairs;
door-pressure output (CPRESS/CNORMF on door nodes) was enabled. Both child materials are
demonstration linear-elastic cards E = 6.2 MPa, ν = 0.44, ρ = 1.15 × 10⁻⁹ tonne/mm³ (version 1);
the lip card differs only in colour.

### Execution and warnings

Abaqus checked out the Standard license and completed 63 body increments and 78 accepted closing
increments (83 attempts, 5 retries) to total time 2.000 s. The `.msg` file contains three unconnected-region warnings (the seal and the
two rigid panels) and contact-penetration warnings during Closing (maximum reported penetration
0.1215 mm at node WS-1.696); there were no solver errors. The submitted job's pre-solve geometric
prediction from the partitioned FE mesh gives a body clearance of **5.64148 mm initially** and
**0.00879 mm at full 10 mm travel** (path minimum); all **51** saved body-seating history samples
record zero RF1/RF2, so the body does not contact. The door contacts during Closing. These values
are geometric predictions and a single measured response, not physical validation.

### Measured values

At frame 102/102 (2.000 s, Closing), field `U2`:

- Probe `WS-1` node 641: **U2 = −0.9034 mm** (deformation scale ×1).
- Door pressure peak: `PANEL-1` node 7, station **13.7453 mm**, **87.5239 kPa**
  (native 0.0875239 MPa); CNORMF (−0.00110405, 0.0402165) N.
- Original-profile-node CSV: station 13.745331457 mm, CPRESS 87.523907423 kPa — equal to the
  displayed values within display rounding.
- Force curve at the closing endpoint: 15.431220829 N at W = 100 mm, 0.154312208 N/mm, reference
  RF2 = −0.154312208 N.

The sibling `.aqresult` was reopened through Dashboard as job
`203ce309-e442-4ebd-b3ba-dc88c0a8753d` and reproduced `WS-1` node 641, U2 = −0.9034 mm.

### Limitations

This case demonstrates import → partition → new mesh/fixture → licensed solve → extraction →
measured readout → reopen for the partitioned APLR model. It does **not** establish mesh or time
convergence, a physically validated force/pressure magnitude, or contact onset beyond the measured
single run. The 10 mm door travel produces overclosure warnings; a smaller-stroke or refined-mesh
sensitivity case is required before correlating with test data.

## Results, material assignment and mounting verification · 2026-11-29

A fresh isolated import and Prepare of the edited APLR drawing (SHA-256 prefix
`d4f4d58e7ef8`) produced the same 10 mm input deck, SHA-256
`7f06d80d45d0e96a67d31dd46a1b20389de46cab78a48a386f6bbf436d26476e`.
An independent traversal of that mesh found 828 cells below 0.10 mm, a 95th
percentile neighbour size ratio of 1.2881 and a maximum of 1.9816. The
continuum retained two cavities and the selected fixture contained 41 nodes.
This verifies the reported distribution on this fixture. It does not establish
a theoretical minimum cell count or a converged force response.

The retained native two-step Standard 2024 status file
(job `c4c31b04-809d-4f25-9ee5-27660e16e8d9`) has the same three-line table
heading as the engineer's example. The repaired parser returned step 2,
increment 38, step time 0.500 s. For the supplied 1 s + 1 s plan, a CRLF
replay reached 49% at the end of step 1, 80% at step 2 time 0.620 s, and
99% at step 2 time 1.00 s. The unsuccessful `1U` attempt retained the prior
accepted increment. The publication tests cover the 99% to 100% transition.

The DWG round-trip used a manufactured mesh with an outer boundary, a hole
and two moving rigid profiles. At display scale 2, the native reader measured
the lowest ordinates of the seal rings at 0.5 and 1.5 mm and the two panel
ordinates at 0 and 4 mm. The drawing header reported AC1027 and millimetres.
The retained `9efc065a` portable result reopened at 100%. Its original extraction
snapshot recorded Running. The validated package contains complete measurements.
Exporting frame 25 of 26 (Closing, 0.500 s, deformation scale 1) and reopening
the native DWG (local evidence: ../.local/evidence/a22-results/Closing-9efc065a-frame25-x1.dwg)
found one 49-vertex door polyline and two closed seal polylines of 112 and 48
vertices. These are software geometry measurements. This delivery used no new
licensed solve.

On `57bd8b27f672` in Edge, the 31-frame playback fixture completed 62
transitions with a 222.2 ms median interval against the 220 ms target.
The 95th-percentile absolute error fell from 78.6 ms to 18.6 ms, within
the existing 50 ms limit. The camera stayed fixed through both loops.
The final browser package `3ef2bda76852` measured a 222.2 ms median and
25.6 ms 95th-percentile absolute error across 62 transitions. All 13 focused
Edge cases passed, including the slow-frame recovery, both previous failures,
native DWG download, the engineer's status format and APLR Prepare/reopen.

## Mesh quality, accepted-STA progress and file-based runs · 2026-11-27

Execution command: mesh-quality and file-workflow handoff
on the working tree after `aeaa650` plus the uncommitted A19/A20 work. Disposable `SEAL_DATA` roots,
isolated loopback servers and temporary model folders only; the operator instance was not contacted.
**No licensed solver was launched and no Abaqus tokens were consumed.** Browser release
`68a17ea7f1cf` (entry `index-CvAyCvnW.js`, API 3).

### Fixtures

The same SHA-256 fixtures as A20: edited APLR `d4f4d58e…`, archived APLR `18ef6c7a…`, OTR
`39543a3c…`, OTR_single `52c9e554…`, native splines `b874fa51…` / `5a4b114f…`.

### Mesh measurements (exact edited fixture, 0.5 mm, Gmsh 4.14.1)

Metric: `h = sqrt(A)` for quads, `sqrt(4A/sqrt 3)` for triangles; neighbour ratio
`max(h1,h2)/min(h1,h2)` across shared-edge pairs; shape quality is the minimum sine of oriented corner
angles, normalised for triangles.

| Quantity | Baseline A20 | Final |
|---|---|---|
| CPS3 / CPS4R / R2D2 | 1 535 / 4 425 / 180 | **1 203 / 4 002 / 180** |
| Nodes | 6 026 | **5 117** |
| `h < 0.10 mm` | **2 059** (6.957 % area) | **828** (−59.8 %) |
| `h` min / p05 / p50 / p95 / max (mm) | 0.001075 / 0.03153 / 0.1226 / 0.2730 / 0.4393 | 0.02699 / 0.05449 / 0.1456 / 0.2643 / 0.4484 |
| Neighbour p95 / max | 1.90217 / 67.1461 | **1.28811 / 1.98159** |
| Neighbour pairs > 2 | 448 / 10 500 | **0 / 9 476** |
| CPS3 min / p05 / median | 0.018694 / 0.21595 / 0.86677 | **0.468680 / 0.77349 / 0.91001** |
| CPS4R min / p05 / median | 0.016614 / 0.66091 / 0.93508 | **0.458831 / 0.79168 / 0.94801** |
| Quality < 0.2 / non-positive Jacobian | 117 / 0 | **0 / 0** |
| Seal area / cavities (mm²) | 119.61580 / 108.55584, 20.71207 | 119.61968 / 108.53675, 20.71359 |
| Filled area vs source 119.599670 | +0.0135 % | **+0.0167 %** |
| Boundary / simplification deviation (mm) | 0.0049090 | **0.0049878** (≤0.005 / 0.02) |
| Spans / covered source edges / absorbed doglegs | 392 / 1 959 / 0 | **417 / 2 807 / 91** |
| Worker mesh seconds | 12.964 median (A20) | **3.83** |

Guard trace: 417 candidates; 190 accepted as `same_ring_only` continuations, **0 `real_wall`**, 362
continuation hits, 1 124 shared-vertex skips, 3 rings. The 1 µm chord `ed4f4d58e7e_814` is absorbed into
span `s159` with 0.000536 mm deviation and recorded. The reviewed mounting band is re-meshed at
0.064 mm with a 0.50/mm growth; 0.065 mm yields 39 fixtures and 0.064 mm yields the required 41, audited
with Gmsh 6/1 (the only tested setting that produces 41).

### Protected engineering outcomes

| Case | Deck SHA-256 | Fixture | Contact |
|---|---|---|---|
| Edited APLR 10 mm | `7f06d80d45d0e96a67d31dd46a1b20389de46cab78a48a386f6bbf436d26476e` | **41 WSFIX**, 58/122 R2D2 | closest gap **0.007868807 mm** (source reference 0.007620322; Δ0.25 µm), body SPOS dot **+1.000000** |
| Edited APLR 10.1 mm | `38d5ec3319a4961d4bd1d0e4a7d866ef80b4b1464a3fc83df0a02cf90440caf1` | 41 WSFIX | first contact **10.008852 mm** (source reference 10.008575) |
| Archived APLR 10 mm | `3e76f71e…` (unchanged) | 14 WSFIX | 0.003302762 mm miss |
| OTR / OTR_single | `c8cc96d3…` / `5a7119cf…` (unchanged) | 10 / 10 | 9.0551 / 8.1912 mm predicted contacts |

One filled section, both cavities, signed two-step motions and one section per region hold in every
case. FE area error is +0.0167 % vs source; cavity errors −0.036 % / −0.017 %.

### Accepted-STA progress replay

Anonymised native rows, written incrementally, replayed through `launcher.progress` →
`store.record_progress` → API → built Edge browser:

| Write | STA row | API percent |
|---|---|---|
| first increment | `1 1 1 0 2 1 0.020 0.020 0.020` | 1 |
| body step complete | `1 12 1 0 2 2 0.500 0.500 0.020` | 49 |
| closing at 0.260 | `2 26 1 1 0 1 0.760 0.260 0.02000` | **75** |
| partial tail `2 27 … 0.8` (no newline) | ignored | 75 (increment 26 retained) |
| solver complete, awaiting extraction | — | 99 |
| extraction complete, publication failed | — | 99 + retry |
| publication saved | — | 100 |

A 2 s body step + 8 s door step at local time 3 s gives elapsed 5 s and **49%**. Dashboard rows and
Diagnostics show the same values; a browser reload keeps 75%. Unsupported status formats, absent files
and unknown steps return a “waiting for solver progress” state instead of a fabricated fraction.

### File and pagination evidence

`.local/evidence/mesh-file-progress-2026-11-27/evidence.json`: 25 seeded model and 25 seeded result
documents each page 10/10/5; two runs of one saved model produced distinct files beside it
(`APLR-closure-20261127-071202-0a8d9452.aqresult` and `…-071205-46e16d53.aqresult`, SHA-256
`7796b271…` / `feff1ad8…`); a missing binding and a mismatched `output_dir` both returned 422; a real
saved-model run published its result beside the model with `publication=Saved`.

### Solver status

No solver was launched. Contact onset, convergence, pressure/force magnitude and physical correlation
are not established by this record.

### Release regression

Python on the final tree: **527 passed, 1 skipped**. i18n 1,175 keys, encoding 48 files, typecheck and
build pass, schema additive. Full isolated browser suite on release `68a17ea7f1cf`: **186 passed,
23 failed, 11 skipped** (220 tests, 31.0 min). The 23 failures are preparation/readiness and camera
timing under the single long-lived 220-test server, not assertion regressions: every failing file was
rerun in five isolated groups on the same build and gave **63 passed, 2 skipped, 0 failed**. The
full-suite failures and the reruns are preserved in
`.local/evidence/mesh-file-progress-2026-11-27/`; they are not hidden by the reruns.

## Dense APLR meshing and separated-path contact · 2026-11-26

Supports the combined mesh and Prepare handoff on the working tree
after `aeaa650`. This is **generated-deck and geometric evidence**, not solver physics. No licensed
solver was launched. All runs used disposable `SEAL_DATA` roots; the operator instance and its artifacts
were not contacted. Build `9b0a3673c918`.

### Fixtures (SHA-256)

| Fixture | SHA-256 | Role |
|---|---|---|
| `examples/APLR.dwg` | `d4f4d58e7ef8982b7ff35830dfae8fb6e07c922aa8921373f8af4c0307f20169` | edited dense seal; 2,820 straight seal edges; zero SPLINE |
| `examples/APLR.bak` | `18ef6c7a12f558dd882ddeba21f2e0e25a1ddea03465ce2ca50d43f1e97434fa` | archived reference; copied to a temporary `.dwg` |
| `examples/spline_test.dwg` | `b874fa5168a219ef2779de1b957844b256147390ad274e19ebeab06718794fa9` | 2 control-point splines, 1 closed face |
| `examples/spline_test.bak` | `5a4b114f420bf0a81fe9362412b91f2a2bd5e9792306185e039b3d0970b404de` | 1 fit-point + 1 control-point spline |
| `examples/OTR.dwg` | `39543a3cadf385da1efa4192e3837138d448a10157986a41e73383f6f065f4e` | positive two-panel control |
| `examples/OTR_single.dwg` | `52c9e554a722a137bfcde999e608a2e6a2535bd70e78072cfa48d43ca9a88a35` | positive single-cavity control |

### Edited APLR mesh (0.5 mm global size, recombination)

| Quantity | Baseline (unsimplified) | Final (mesh-only spans) |
|---|---|---|
| Seal spans / covered edges | 2,820 chords, no span | **392 spans / 1,959 edges** (862 chords retained by the near-wall guard) |
| Continuum elements | 50 CPS3 + 78,151 CPS4R | **1,535 CPS3 + 4,425 CPS4R** (5,960 deformable) |
| R2D2 | 180 | 180 |
| Nodes | 79,767 | **6,026** |
| Filled area | 119.59967 source | **119.61580 FE** (+0.0135 %) |
| Cavity areas | 108.57542 / 20.71712 source | **108.55584 / 20.71207 FE** (−0.018 % / −0.024 %) |
| Holes / filled components | 2 / 1 | **2 / 1** |
| Minimum ring separation | 1.18540 (prototype) | **1.18746** |
| FE boundary error, CAD→FE | 0.004777 (door only, unsimplified) | **0.004909 outer, 0.004551 cavity, 0.004777 door** |
| FE boundary error, FE→CAD | not measured before | **0.004598 outer, 0.004319 cavity, 0.0 door** |
| Simplification deviation | — | **0.004909 mm** (0.005 budget) |
| CPS3 quality (scaled) | — | min **0.0155**, p05 0.1796, median 0.8108 |
| CPS4R quality (scaled) | — | min **0.0166**, p05 0.6609, median 0.9351 |

The 0.02 mm FE criterion holds in both directions. The 1 µm CAD hairline on the dense drawing produces
the single worst triangle; it is a drawing feature, not a span artifact.

Fresh MESH worker timings on this machine: baseline (clean `aeaa650` worktree, unsimplified) 194.196 /
193.552 / 193.164 s, median **193.552 s**; final (same tree) 13.142 / 12.964 / 12.924 s, median
**12.964 s**. The speedup is **14.9×**, above the proposed 5× target. The absolute times vary with
machine load; the compared pairs were run back-to-back in the same conditions.

### 10 mm and 10.1 mm Prepare cases

| Input | Body stroke | Closest body gap (FE) | Source-geometry gap | Prepare | DECK job | INP SHA-256 |
|---|---:|---:|---:|---|---|---|
| Edited APLR | 10 mm | **0.007620322 mm** | 0.007620322 mm | HTTP 200, warning only | `a1de1a93-71ef-4f1d-97e5-980cbcf3c99b` | `e930ab0e118ede02b6dc5687399b45d5d2dbecaf2e3fb35f4d2094be8a0b1666` |
| Edited APLR | 10.1 mm | 0 mm at fraction **0.99094775** | 0.990948 | HTTP 200 | `06903179-e312-44c6-bb46-8f20fd511ce0` | `1104feccf5e6746a230285c8a4894c9848093ff27bfddecf0179f69f2f4ee88b` |
| Archived APLR | 10 mm | **0.003302762 mm** | 0.001926478 mm | HTTP 200, warning only | `15abd3a5-4a3f-487b-a900-f3a081e7d058` | `3e76f71ed16cbf96df543fd6a5b16fe93be90d1b6a9059e63e2d69fd2f3d6ee9` |

The 10.1 mm first contact is **10.00857 mm** of body travel. Both 10 mm cases report a non-blocking
`motion.path_misses_seal` warning with the gap, the end-of-stroke clearance and the reference gap, and
Prepare stays enabled; `can_prepare` is true in all three. Every deck contains Body seating then Closing,
body +10/+10.1 and door −10 mm, one solid section, WSFIX equal to the reviewed set, 58 door and 122 body
R2D2 elements, and the independent SPOS check gives min dot **+0.999989** (door) and **+1.000000** (body).

### Independent geometry oracle

| Case | Independent expectation | Production | Acceptance helper |
|---|---|---|---|
| Collinear slide `[0,1]` +2 into `[2,3]` | t = 0.5, witnesses (2,0) | t = 0.5, (2,0)/(2,0) | t = 0.5 |
| `(−5,3)–(0,1)` + `(0,−2)` into `(−2,0)–(2,0)` | t = 0.5, (0,0) | t = 0.5, (0,0)/(0,0) | t = 0.5 |
| Near-parallel archived body pair (1.9 mm apart at the numerical crossing) | no hit | **no hit** | no hit |
| Horizontal panel from y=3 to y=−2 through a 0–2 mm seal | min 0, final 2 mm | **min 0.0, final 2.0 mm** | n/a |
| Random 600 pairs vs swept-region oracle | no false/missed hit | agrees; witnesses on both segments | agrees |

A 0.5 mm neighbourhood of a stopped-short path is no longer contact evidence: the exact minimum pair is
used, and a tie whose local sides genuinely oppose still raises `panel.contact_side_ambiguous`.

### Native spline verification

| Fixture | Splines | Face | Mesh boundary vs analytic | Prepare |
|---|---|---|---|---|
| `spline_test.dwg` (control points) | 2 | 1 closed | 0.0190 mm CAD→FE (tolerance 0.02) | Closing deck completed |
| `spline_test.bak` (fit + control) | 2 | 1 closed | 0.0015/0.0190 mm; fit-point errors ≤ 0.00127 mm | Closing deck completed |

The open profile stays an inspectable curve with the existing closure diagnostic; the closed native
spline keeps its exact OCC curve (no sampling fallback was needed).

### Limits

Contact onset, convergence, pressure and force are not solver measurements. The deck is a valid,
verified input deck; the requested acceptance endpoint stops there. The 1 µm hairline quality and the
remaining readiness cost are recorded as engineering observations, not failures.

## Assembly geometry, motion and contact-side validation · 2026-11-26

This section supports the assembly-validation delivery on the working tree after `aeaa650`. It records
**code-level geometry and generated-deck evidence**, not solver physics unless a native case is named.
Native Abaqus execution is recorded separately below once it has actually been performed.

### Reproduced baseline defects (audited commit `aeaa650`)

| Defect | Baseline behaviour | Reproduction | Correction |
|---|---|---|---|
| Vertical-only restriction in directional mode | `no_x_overlap` raised when a profile had no X overlap with the seal and found no contact, even for a valid arbitrary-direction path | `tests/test_two_step.py::test_g_no_overlapping_x_range_assessed_not_rejected` (was `_rejected`) and `tests/test_assembly_geometry.py::test_panel_beside_the_seal_reaches_it_without_initial_x_overlap` | Stage C classifies the complete path; no X/Y overlap is never a validity criterion |
| Motion away was a blocker | `motion_away` raised for an intentional withdrawal or a miss | `test_d_wrong_sign_travel_is_reported_and_legacy_vertical_rejects_it` and the API test `test_motion_away_is_a_warning_and_the_prescribed_deck_is_written` | Non-blocking warning; the prescribed deck is written exactly |
| Endpoint-only approach test | `approaching = final_distance < initial_distance` missed a closest approach in the middle of the path | `test_closest_approach_occurs_midway_and_then_separates` | Exact distance from the swept parallelogram region to the material boundary |
| Sampled penetration test | Endpoints + midpoints could miss a thin lip between samples; a full crossing with all original endpoints outside was only caught when a midpoint happened to fall inside | `test_thin_lip_between_sampled_points_is_detected`, `test_endpoint_and_full_crossing_penetration` | Line-versus-material-region intersection with strict interior probes |
| False penetration depth | `depth = min(-minimum, maximum)` labelled a vertical overclosure as physical penetration depth | `test_f_initial_door_penetration_is_rejected` (curved crown: measured intersecting length and interior witness, no `depth`) | Reports intersecting length, affected element count and deepest measured interior witness |
| Zero-clearance orientation | A stationary panel touching the seal had no nearest-point vector, so a hold with valid initial contact was rejected | `test_stationary_body_touching_the_seal_is_a_valid_deck`, `test_stationary_door_on_the_crown_is_a_valid_deck` | The element line's own material side decides the SPOS direction; genuine opposing material sides stay a blocker |
| Shared vertical-ambiguity message | `panel.contact_side_ambiguous` was mapped to `motion.side_ambiguous`, i.e. a contact-orientation failure was reported as a vertical-position problem | `test_contact_orientation.py::test_opposing_local_normals_are_ambiguous` plus the identity mapping in `services/readiness.py` | Readiness keeps the specific contact-orientation code |
| One role hid the other | An exception from the door assessment discarded the valid body measurement | `test_role_failure_does_not_hide_the_other_measurement` | Per-role results and issues; independent blockers are all reported |
| Two-step certainty overstated | A door miss against undeformed geometry was not labelled conditional on Step 1 | `test_door_miss_in_two_step_is_provisional_not_a_blocker`; API `motion.door_contact_conditional` | Explicit `undeformed_reference_conditional` basis |
| Hold display | `hold = motion.hold === true || motion.travel_mm === 0` showed a horizontal 10 mm movement as a hold | `apps/web/tests/assembly-diagnostics.spec.ts::a horizontal stroke is displayed as movement, not as a hold` | `travel_mm` remains the signed Y component; the hold flag and stroke are displayed separately |
| Stale assessment | Diagnostics were rendered with `dirty={false}`, so an old saved measurement sat next to edited motion values | `assembly-diagnostics.spec.ts::a pending edit marks the previous assessment stale` and `rapid motion edits settle on the newest assessment` | Pending save/validation marks the measurement stale; late responses are discarded by request identity |

### Material domain and placement cases (measured)

| Fixture | Coordinates / geometry | Expected | Actual |
|---|---|---|---|
| Solid rectangle | 0–10 × 0–2 mm; panel y = 3 | separated, clearance 1 mm | separated, **1.000 mm** |
| Exact tangent | panel y = 2 | touching, not penetration | touching, **0.000 mm** |
| Boundary-coincident | panel y = 0 | touching, not penetration | touching, **0.000 mm** |
| Endpoint penetration | (5,1)→(15,1) | penetrating, 5 mm inside | penetrating, intersection length **5.0 mm** |
| Full crossing, endpoints outside | (−5,1)→(15,1) | penetrating | penetrating, **10.0 mm** |
| Thin lip | 0.02 mm lip at x = 2.5; panel y = 2.5 from 0→10 | penetrating despite all samples outside | penetrating, **0.020 mm** |
| Hollow cavity | 10×4 block with 6×2 hole; panel inside | cavity, not penetration | cavity, clearance **1.0 mm** |
| Crossing a cavity wall | (1,2)→(3,2) | penetrating | penetrating |
| Concave U | notch at top centre | notch is empty | separated, **0.5 mm** |
| Multiple regions | two 2×2 blocks | union, interfaces not external contact | area **8.0 mm²**, both regions detected |
| Near tolerance | 5e-6 mm above the boundary | uncertain | uncertain |
| Corner touch | endpoint at (10,2) | touching | touching |
| Translation | whole fixture +(1000,−250) | same class/clearance | same |
| Rotation | whole fixture 37° | same class/clearance | same |
| Subdivision | one segment split into 20 collinear pieces | same class/length | same |
| Repeatability | two identical calls | identical result | identical |

Cavity/segment parsing is also exercised by the existing `tests/test_two_step.py` rectangular-tube
cavity case and the hollow-bulb meshes.

### Directional motion cases (measured)

| Case | Stroke / angle | Expected | Actual |
|---|---|---|---|
| Horizontal above the seal | 10 mm / 0° | moving, tangential, ΔY = 0 | moving; ΔX **+10.000**, ΔY **+0.000**; tangential; min **1.000 mm** |
| Beside the seal, reaches it | 25 mm / 0° or 180° | contact without initial X overlap | contact, first fraction in **[0,1]** |
| Oblique quadrants | 4 mm / 45°,135°,−45°,−135° | canonical delta | delta equals `motion.delta` in all four |
| Stops short | 5 mm / −90° from an 8 mm initial gap | warning, min clearance 3 mm | approaching, min **3.0 mm** |
| Moves away | 5 mm / +90° | warning, no contact | away; final clearance > initial |
| Closest approach midway | 40 mm / 180° | minimum inside the path | min **3.0 mm** at fraction **0.25–0.5** (flat-face tie) |
| Contact midway | 25 mm / 180° | exact first contact | fraction **0.4** |
| Zero stroke | 0 mm | hold, zero vector | hold, `[0,0]`, no contact |
| Deck displacement | 4 mm / 30° | emitted U1/U2 equal the assessed delta | emitted lines equal `scalar(delta)` |
| Legacy signed Y | travel −5.5 mm, schema 3 | preserved vertical motion | stroke 5.5, angle −90°, delta `[0,−5.5]`, path `prescribed` |

### Contact orientation cases (measured)

| Case | Expected | Actual |
|---|---|---|
| C-section, nearest surface is the lower lip | first hit upper lip; all SPOS normals `(0,+1)` | first fraction **0.75**; min dot **+1.0** |
| Slanted endpoint-only hit | orient to the hit endpoint | min dot **>0.9** |
| Reversed CAD edge order | same physical surface | min dot **+1.0** |
| Initial lower-lip touch, moving up | reaches upper lip at t = 1.0 | first fraction **1.0** |
| Initial upper-lip touch | t = 0 contact | first fraction **0.0** |
| Near miss | no invented contact | no contact; supported deck |
| Opposing local normals | blocker | `panel.contact_side_ambiguous` |
| Stationary body touching the foot | valid, SPOS up, zero displacement | deck written; all BODY normals **>0.999**; `BODY_RP, 2, 2, 0` in both steps |
| Stationary door on the crown | valid, SPOS down | deck written; all PANEL normals **<−0.999** |
| Offset regression (drawn Y = 14, offset −15, up 2 mm) | first touch 1 mm, dot ≈ +1 | first fraction **0.5**; min dot **>0.99** |
| Emitted deck independent parse | PANEL and BODY SPOS verified from deck connectivity | `rigid_spos_checks` min dot **>0.99** for both parts |

### Two-step policy cases

| Case | Expected | Actual |
|---|---|---|
| Door stroke 1 mm against a 1.8 mm undeformed gap, body seats up 5 mm | provisional warning, Prepare allowed | `motion.path_misses_seal` + `motion.door_contact_conditional` warnings; `can_prepare=true`; deck Completed |
| Door initially penetrating (offset −3 mm) | blocker for both the writer and a direct API Prepare | `motion.initial_penetration` blocker; `POST /api/decks` **422** |
| Body attained displacement in Step 2 | preserved | both steps carry the same `BODY_RP` displacement; no `op=NEW` |
| Door and body offsets | independent, applied exactly once | instance lines `PANEL-1: 0., 2, 0.` and `BODY-1: 0., -2, 0.` |
| Contact/friction after motion edits | unchanged | door 0.11, body 0.22, seal self 0.33 survive save/reopen and appear in the deck |

### Performance (this machine, median of runs)

| Section | Mesh nodes / continuum / R2D2 / boundary segments | Baseline full assessment | Modified full assessment |
|---|---|---|---|
| Hollow bulb, 0.5 mm | 708 / 567 / 48 / 184 | **101.8 ms** | **101.6 ms** |
| Two-panel, 0.5 mm | 754 / 564 / 96 / 184 | **244.4 ms** | **202.4 ms** (−17 %) |
| Fine hollow bulb, 0.2 mm | 3,671 / 3,329 / 120 / 442 | **538.2 ms** | **454.4 ms** (−16 %) |

Stage breakdown for the fine mesh: material-domain build **6.9 ms**, placement **2.7 ms**, swept
clearance **9.1 ms**, exact contact target **184.6 ms**, orientation **228.9 ms**. The exact segment
sweep dominates; candidate pairs are now prefiltered by swept bounding box with an STRtree. Raw
measurements are in `.local/evidence/assembly-validation/performance*.json` (ignored).

### Native Abaqus 2024 — two small licensed cases

Both cases ran through API → worker → Abaqus/Standard 2024 → extractor in a disposable `SEAL_DATA`
root (`.local/evidence/assembly-validation/native-door`, `native-two`). Each used the public synthetic
hollow-bulb section, a 1 mm plane-stress thickness, a 100 mm reporting width and the default 0.5 mm
mesh. No operator data was used.

| Case | Job | Deck / model | Solver outcome | Measured behaviour |
|---|---|---|---|---|
| N01 door-only closing | `caf90cdb-33a8-493b-81fa-2759c86c1383` | 2.5 mm at −90°, 0.5 s; 26 frames | **Completed**, 38 increments, 0 cutbacks, 0 errors, 52 iterations | Final U2 **−2.5 mm** exactly; final RF2 **−0.0122732 N** (1 mm thickness), total 100 mm force **1.22732 N**. Geometric prediction first contact **1.8 mm (0.72)**; first nonzero solver reaction at **1.9 mm / 0.38 s** (one 0.1 mm output frame after the prediction). |
| N02 stationary touching body, then door closing | `c4c31b04-809d-4f25-9ee5-27660e16e8d9` | Step 1 body 0 mm (offset +1 mm ⇒ assembled on the foot), door held; Step 2 body held, door 2.5 mm at −90°; 0.5 s each | **Completed**, 76 increments, 0 cutbacks, 0 errors, 90 iterations | Body U2 **0.0 mm** and body reaction **0.0 N** in both steps (touching does not imply preload). Door reached U2 **−2.5 mm**; first door reaction at **1.9 mm** after the 1.8 mm prediction. Total door force **1.22728 N**. Deck holds `BODY_RP, 2, 2, 0` in both steps, no `op=NEW`, all three contact interactions present. |

These two cases verify input acceptance, the sequential body-hold sequence, the stationary zero-clearance
contact surface, and the geometric first-contact prediction to one output frame. They do **not** establish
mesh/stroke convergence, a general force–displacement correlation, oblique/no-contact native behaviour,
folded-panel behaviour or a reference-model regression; those remain outstanding.

## APLR native geometry, contact side and final 2D acceptance · 2026-11-26

This section supports the seven-gate handoff. **No solver was
launched for this pass.** The only native input is the original DWG bytes and their ACadSharp decode;
contact results are generated-deck geometry, and result-generation/cancellation evidence is
manufactured test evidence through the existing launcher double. Retained licensed ODB values from the
preceding validation record were not re-read and are unchanged.

### A. Original APLR DWG — native decode and canonical import

| Item | Measured value |
|---|---|
| Drawing | `examples/APLR.dwg`, SHA-256 `18ef6c7a12f558dd882ddeba21f2e0e25a1ddea03465ce2ca50d43f1e97434fa` |
| Size / version / units | 18,946 bytes, `AC1032`, declared mm |
| Native inventory | 48 `ARC`, 31 `LINE`; layer 0 has 14 arcs + 10 lines, layer 16 carries the seal |
| Negative-Z extrusion | exactly five arcs: handles `FA`, `FC`, `FE`, `FF`, `101` |
| Native reader | `dwg-inventory.exe` SHA-256 `0eec58d65565bb62dcd392a7e4e701704a54e400c6956ff42518035eb63f3db2`, ACadSharp 3.8.35 |
| Baseline acceptance | exit **1** at `expected a door and a body open profile`; canonical model **9 components**, 2 cavities, 1 filled region |
| Fixed acceptance | exit **0**; **3 components**, **2 open chains**, **1 filled region**, **2 cavities** |
| Door | 8 analytic edges: `FA FB FC FD FE FF 100 101`; free endpoints (11.517131474, 62.337321442) and (30.741156721, 62.326254097) mm |
| Body | handles `102`–`111`; free endpoints (12.805847070, 28.486415157) and (36.317131474, 31.326254097) mm |
| Seal | 67 analytic edges after exact-sweep segmentation |
| Filled area | **121.0628326 mm²** (reference 121.062829155) |
| Mesh / fixture / deck | **58 PANEL + 122 BODY R2D2**, **14 WSFIX**, one solid section, Body seating → Closing |
| Deck SHA-256 | `d5199d8aad4c49ecd052af5d1fe786abdb054ecb3a78af7609aaf0745b1689d9` |
| UI workflow | `apps/web/tests/aplr-workflow.spec.ts` **1 passed** (26.3 s) |

The reference replay counted 19 body and 69 seal analytic edges because it used 9-decimal-rounded
angles. The native helper now emits the exact double sweep, so an exact 180° arc segments into two
quarter arcs instead of three and an exact 90° arc is not split by a 3e-10 round-off. Rigid element
counts (58/122), 14 WSFIX and both cavities are unchanged; the difference is recorded rather than
hidden.

### B. Contact side at the surface actually reached — generated-deck geometry

The C-section counterexample (`[(-5,-1),(5,-1),(5,0),(-4,0),(-4,4),(5,4),(5,5),(-5,5)]` seal, straight
door `(-1,1)`→`(1,1)`, `(0,+4)` mm) was driven through API → worker → Prepare on a disposable data
root.

| Observation | Before | After |
|---|---:|---:|
| First-contact fraction | 0.7499997500000001 | **0.75** |
| Hit surface | lower lip at y=0 | **upper lip underside at y=4** |
| Emitted SPOS normals | all `(0,−1)` | all **`(0,+1)`** |
| Independent acceptance min dot | **−1.0** | **+1.0** |
| C-section INP SHA-256 | — | `521fe445ee676c49ba0d94dfe8619272ed5fc30c70ffb6d339bbf21166a1b169` |

Variants measured with the same independent checker: slanted endpoint-only hit dot **+0.978550**;
reversed CAD edge order **+1.0**; door initially touching the lower lip reaches the upper lip at
**t=1.0**; door initially touching the upper lip is contact at **t=0**; a 2.99 mm stroke is a near miss
with `approaching`; the offset regression is **+1.0** at 0.5. The buggy C-section deck reconstructed by
reversing each node pair returns **−1.0**, so the updated acceptance checker detects the old defect.

### C. APLR / OTR / OTR_single Prepare passes — generated decks, no solve

| Drawing | Deck SHA-256 | PANEL R2D2 | BODY R2D2 | WSFIX | PANEL min dot | BODY min dot |
|---|---|---:|---:|---:|---:|---:|
| APLR | `d5199d8aad4c49…` | 58 | 122 | 14 | +0.999976 | +1.000000 |
| OTR | `3cea68bcd55af7…` | 95 | 71 | 10 | +0.998457 | +0.402747 |
| OTR_single | `f4e98160dc7b95…` | 95 | 71 | 10 | +0.998457 | +0.997615 |

All three exit **0**, keep one filled section and both steps, and consume zero solver tokens. The OTR
body dot is the exact first-contact normal at a glancing bulb corner; it is the only positive local
orientation.

### D. Result generation, cancellation and display evidence — manufactured

`tests/test_result_generations.py` (8) proves a slow retry leaves the prior generation readable, a
crash between finalize and commit leaves an unreferenced candidate, a fenced stale attempt cannot
replace a newer generation, overlapping frame names with different payloads are read as one consistent
old or new generation, and packaging reopens in a fresh root. `tests/test_cancellation_recovery.py`
(5) proves one extraction-only recovery after a verified cancelled solver, idempotent repeated cancel,
an actionable no-output reason, a failed+solved partial, legacy **Unknown** provenance and
post-commit auto-package. `tests/test_last_field_frame.py` (5) proves an empty 0.90 s tail is dropped
while 0.60 s remains last, measured zero is usable, missing channels are independent, an unreadable
CPRESS keeps U, and a non-finite-only result raises instead of inventing a frame.
`pressure-identity.spec.ts` (2) and `history-only.spec.ts` (1) are browser evidence on manufactured
`.aqresult` fixtures. These are **software state-machine and display evidence**, not native ODB or
solver evidence.

### E. Commands actually run

~~~powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe scripts\acceptance_dwg.py --drawing examples\APLR.dwg --evidence .local\evidence\final-gates\acceptance\APLR
.\.venv\Scripts\python.exe scripts\acceptance_dwg.py --drawing examples\OTR.dwg --evidence .local\evidence\final-gates\acceptance\OTR
.\.venv\Scripts\python.exe scripts\acceptance_dwg.py --drawing examples\OTR_single.dwg --evidence .local\evidence\final-gates\acceptance\OTR_single
npm --prefix apps/web run test:i18n
npm --prefix apps/web run test:encoding
.\.venv\Scripts\python.exe scripts\schema.py
npm --prefix apps/web run typecheck
npm --prefix apps/web run build
npm --prefix apps/web run test:browser
~~~

Evidence roots are local and ignored:
`.local/evidence/final-gates/acceptance/` (APLR, OTR, OTR_single),
`.local/evidence/final-gates/browser-aplr/`, `.local/evidence/final-gates/browser-pressure/`,
`.local/evidence/final-gates/browser-results/`, `.local/evidence/final-gates/browser-gate7/`,
`.local/evidence/final-gates/browser-full-final/` (full suite),
`.local/evidence/gate2-fix-9b537575117440938df4b561a84e5823/` (C-section and variants) and
`.local/evidence/gate34-fix-718459b98b3a/` (generation/cancellation implementation metrics).

Final measured counts on build `6f6493a65ed0`: Python **433 passed, 1 skipped**; browser **201
passed, 0 failed, 11 skipped (212 tests, 16.0 min)**; translations 1075 keys; encoding 48 files;
typecheck/build pass; schema additive and byte-stable. Eleven browser skips are the documented
opt-in native/licensed/retained-fixture cases, not ordinary regressions.

## Native failure and partial-result recovery · 2026-11-26

This section supports the partial-results execution handoff.
It records three **native** Abaqus/Standard 2024 cases and distinguishes them from manufactured test
evidence. No operator run on port 8765 was contacted. Source ODBs, locks, decks and retained packages
were copied into ignored `.local` evidence roots; every source artifact was read-only.

### A. Retained cancelled ODB re-read through the production extractor — native, cancelled

| Item | Measured value |
|---|---|
| Source job | `313893f2-7a6a-46ab-acb6-a1878922150f` (recorded solver Cancelled, extraction Pending) |
| Source ODB SHA-256 / bytes | `5faf3255638e3cb033f1bd45b2b0ee6c9fa3bf38b3f0f94e430b036c45f528ea` / 40,894,464 |
| Source lock | retained, mtime unchanged after the read |
| Extractor | installed Abaqus 2024 Python, read-only copy, exit **0** in 12.9 s |
| Frames / last ordinal | **43** / **42** (native frame ID and increment **162**) |
| Last saved time | **0.8399999737739563 s** (total), local 0.8399999737739563 s |
| Availability | **partial** (solver outcome Cancelled) |
| Node / station | PANEL-1 node **238**, station **17.5 mm** |
| CPRESS | **2.8307080268859863 MPa = 2830.7080268859863 kPa** |
| CNORMF | **(0.00834000576287508, 1.4145596027374268) N** |
| Index SHA-256 | `4d782a4c1ec0e29c79f4e0c3982a4c0f8d754511881d7b772ddb13609384089d` |
| Partial package | `…-partial.aqresult`, SHA-256 `7fa5545cdf3361e34330f8e4f76e76021f57ee7e729afc71729e2fd81268229e` |
| UI (Results) | `43 / 43`, frame time **0.840 s**, node 238 / 17.5 mm / 2830.7080268859863 kPa / native 2.8307080268859863 MPa / Fx 0.00834000576287508 / Fy 1.4145596027374268 |
| Reopened package | `43 / 43` and the same reference measurement in a fresh data root |

This proves recovery of a native cancellation; it is **not** a failed-solver case.

### B. Bounded native failed one-panel Closing case — genuine solver failure, usable ODB

Deck: the application-generated `synthetic()` one-panel deck, unchanged except `inc=100` and
`time interval=0.01` (the output/increment contract Abaqus requires). Abaqus accepted **100**
increments (11 cutbacks, 288 iterations) and terminated with `**ERROR`/`THE ANALYSIS HAS NOT BEEN
COMPLETED`; `analysis.sta` never reports completion. The batch wrapper returned process exit **0**
even though `launcher.solver_evidence` returned **False** (“Abaqus reported an analysis error”), so
the solver outcome is taken from the evidence, not the wrapper exit code.

| Item | Measured value |
|---|---|
| INP SHA-256 | `04a7950d2aac1c26197fac9ae0841d08dbd3d75713cae7e87fa4caff6c2ac66d` |
| ODB SHA-256 / bytes | `184ef76d9f33563f61e058b011de4dd305dcdf1bf118d09f8881d05633a72c42` / 5,334,008 |
| Solver exit / evidence | **0** / **failure** (2 error messages; last status line `THE ANALYSIS HAS NOT BEEN COMPLETED`) |
| Extraction exit | **0** in 16.2 s |
| Frames / last ordinal | **65** / **64** (native frame ID 100, increment 100) |
| Last saved time | local **0.6324414014816284 s**; total **0.6324414014816284 s** |
| Availability | **partial** |
| Reference node / station | node **264**, station **19.5 mm** |
| CPRESS | **0.17752908170223236 MPa = 177.52908170223236 kPa** |
| CNORMF | **(−0.0006900692242197692, 0.08880005031824112) N** |
| Package SHA-256 | `338f47000e5e99eda1d32fbbcdc3d8513ebeb624dca050083f983693de3137ea` |
| UI / reopened | `65 / 65`, **0.632 s**, same node/station/pressure/force |

### C. Bounded native failed two-panel Closing case — genuine solver failure after Body seating

The `two_panel_section()` deck was bounded only in its **Closing** step (`inc=150`, output interval
0.01 s); Body seating kept its original output plan. Abaqus completed Body seating, accepted 150
Closing increments (22 cutbacks) and then failed. The last saved step is Closing, not Body seating.

| Item | Measured value |
|---|---|
| INP SHA-256 | `0a1c9db1ea737d4434e672dc8b0a7c6c84efacf59455b4816f9a243cb9e8012c` |
| ODB SHA-256 / bytes | `93b266d49ed8ed1906a6701427f054caf6c3e6277bf1ec42e4d4fe2b46869c5a` / 10,896,548 |
| Solver exit / evidence | **0** / **failure** (`THE ANALYSIS HAS NOT BEEN COMPLETED`) |
| Extraction exit | **0** in 35.7 s |
| Frames / last ordinal | **136** / **135** (native frame ID 150, increment 150) |
| Last closing time | local **0.8334758877754211 s**; total **1.8334758877754211 s** |
| Availability | **partial** |
| Reference node / station | node **266**, station **19.5 mm** |
| CPRESS | **0.17229050397872925 MPa = 172.29050397872925 kPa** |
| CNORMF | **(−0.0005710562109015882, 0.08619822561740875) N** |
| Package SHA-256 | `dfa2b4aa48344d610e72e6ec3731aaa33da4511c33c092c01fb6a56e5f81266f` |
| UI / reopened | `136 / 136`, **1.833 s**, same reference |

### D. Manufactured evidence (separate)

Gate 1 lifecycle cases use `tests/fake_abaqus.py` and `tests/manufactured_results.py`; every artifact
is labelled `MANUFACTURED TEST EVIDENCE - not an Abaqus analysis.` They exercise partial publication,
history-only, initial-only, unreadable tail, retry/cancel and portable reopen. They are **not** solver
evidence and are not mixed with A–C.

### Commands actually run

~~~powershell
.\venv\Scripts\python.exe scripts\gate2_native_partial.py --source .local\gate-c\data\jobs\313893f2-7a6a-46ab-acb6-a1878922150f --evidence .local\evidence\gate2-native-partial
.\venv\Scripts\python.exe scripts\gate2_native_failed.py --case one --evidence .local\evidence\gate2-native-failed-one
.\venv\Scripts\python.exe scripts\gate2_native_failed.py --case two --evidence .local\evidence\gate2-native-failed-two
~~~

Each script writes its full report, ODB hash, frame identity, reference measurement, exit statuses,
log tails and a `-partial.aqresult`. The browser evidence (`apps/web/tests/native-partial.spec.ts`)
then opens Results and the packaged file and writes the measured UI coordinates to `ui.json`.

# Engineering validation

## Readable field output from a cancelled Closing run · 2026-11-26

This reference supports the partial-results execution handoff. The isolated job database records `313893f2-7a6a-46ab-acb6-a1878922150f` as solver Cancelled and extraction Pending. Its last retained status line reports step time 0.855 s. The cancelled-run ODB has SHA-256 `5faf3255638e3cb033f1bd45b2b0ee6c9fa3bf38b3f0f94e430b036c45f528ea` and size 40,894,464 bytes. The inspection used a copy of the ODB and opened it with `readOnly=True` under the installed Abaqus 2024 Python. The original directory contains a retained lock file.

| Native Closing output | Read from the copy |
|---|---|
| Last saved field frame | 43 frames, final ordinal 42, native frame ID 162, increment 162 |
| Local and cumulative time | 0.8399999737739563 s, step start 0 s |
| Selected door profile | PANEL-1, 49 nodes over 24 mm, 26 nodes with positive pressure |
| Peak node | 238 at station 17.5 mm, deformed XY (5.5, 8.53999996185) mm at true scale |
| Nodal CPRESS | 2.83070802689 MPa, equivalent to 2830.70802689 kPa |
| Signed nodal CNORMF | (0.00834000576, 1.41455960274) N |

A direct `odbAccess` read enumerated steps, frames, increments and field values. A second check used `abq2024 python scripts/read_app_odb_node.py <copied-analysis.odb> --step Closing`. These measurements establish native output available for recovery from this retained cancellation. Verification of the proposed app workflow and separate failed-solver cases remains pending. This inspection launched no solve.

## OTR curved-profile decks and resampled exports · 2026-11-26

The execution brief defines the slice. **No solver was
launched for this delivery.** The deck path is input-generation evidence; the numerical export checks
re-read two already accepted licensed result packages. Solver convergence, mesh/stroke sensitivity
and physical correlation remain separate, unestablished work.

### OTR geometry and generated decks — PASS

The original `examples/OTR.dwg` (`aacc24c7…`) and `examples/OTR_single.dwg` (`52c9e554…`) imported
through the normal API → worker → DXF/DWG path and produced completed two-step decks. The upper
profile is the door and the lower profile is the body; the CAD component IDs swap between files
(`section2`/`section3`), so the roles were selected by measured mean Y, never by ordinal.

| Case | Door/body components | Door / body R2D2 elements | Deck SHA-256 | WSFIX labels |
|---|---|---|---:|---|
| OTR | `section2` / `section3` | 95 / 71 | `1521a89c0278…` | 26, 27, 248–254, 258 (10) |
| OTR_single | `section3` / `section2` | 95 / 71 | `b57c0c0be182…` | 52, 53, 414–420, 424 (10) |

The body chain is an open, simple 71-element R2D2 profile of length 27.388 mm and includes a local
return in X. The generated deck keeps every original R2D2 element ID and node identity; only the
per-element node order may reverse to select SPOS. Both decks contain one `*Solid Section` for the one
filled region and none for the cavities, `Body seating` then `Closing`, door–seal and body–seal pairs
plus seal self-contact, and `*Contact Output, nset=DOOR_PROFILE_NODES` with CFORCE alongside global
CSTRESS.

The independent local SPOS check recomputed each normal from the generated connectivity and compared
it with the direction to the nearest seal segment in the predicted first-contact neighborhood:

| Part | Closest separation | First-contact elements | Minimum local dot |
|---|---:|---:|---:|
| PANEL (door) | 4.6816 mm | 10 | **+0.922995** |
| BODY (body) | 2.3023 mm | 8 | **+0.859663** |

The geometry-only sweep predicts first contact at **4.8487 mm** of the 10 mm downward door stroke and
**8.1912 mm** of the 10 mm upward body stroke. These are undeformed-seal geometric checks, not solver
contact or convergence.

### Load CSV — numerical reference — PASS

Real browser downloads from the accepted licensed run `9efc065a-805c-4215-b651-3349f6ebba24`
(Closing, default sign, represented width 100 mm):

| Stroke (mm) | 0 | 1 | 2 | 2.5 |
|---|---:|---:|---:|---:|
| Reference F (N/100mm) | 0 | 0 | 8.26096907258 | 51.3679385185 |
| Downloaded F (N/100mm) | 0 | 0 | 8.26096907258 | 51.3679385185 |

At the custom 0.65 mm interval the grid is `0, 0.65, 1.3, 1.95, 2.5`; the downloaded value at
**1.95 mm** is **5.61357017395 N/100mm** (reference 5.6135701740), interpolated between the measured
strokes 1.8999999762 (2.9661700130) and 2.0 (8.2609690726). The exact end 2.5 mm is appended once.

### Door pressure CSV — numerical reference — PASS

`9efc065a` final Closing frame, 24 mm profile, 1.3 mm interval:

| Station (mm) | 11.7 | 13.0 | 14.3 | 24.0 |
|---|---:|---:|---:|---:|
| Reference CPRESS (kPa) | 67.1798393130 | 125.8664876223 | 52.4925112724 | 0 |
| Downloaded CPRESS (kPa) | 67.179839313 | 125.866487622 | 52.4925112724 | 0 |

The 24.0 mm measured endpoint appears exactly once. Original profile nodes retain the measured peak
**165.369302 kPa at 13.5 mm**.

`GENKOU-reference.aqresult`, Step-2 final, selected `UPPER_ROOFBARA-1` (non-axis-aligned,
nonuniform 73.5880868374 mm profile):

| Station (mm) | 35.1 | 45.5 | 55.9 | 73.5880868374 |
|---|---:|---:|---:|---:|
| Reference CPRESS (kPa) | 17.0842183789 | 0 | 14.0379243522 | 0 |
| Downloaded CPRESS (kPa) | 17.0842183789 | 0 | 14.0379243522 | 0 |

The last station appears once. Original profile nodes retain the measured **45.5090888 kPa peak at
56.405592 mm** and show nonuniform station spacing.

### Portability and immutability — PASS

The retained live job `9efc065a` in a copied data root and the same `.aqresult` reopened in a fresh
disposable root produced **byte-identical** load (0.65 mm) and pressure (1.3 mm, final frame) CSVs.
The `.aqresult` SHA-256, the live `results.json` and the live `history.csv` were unchanged after both
reads and downloads. A manufactured legacy load-only result exported `F (N)` correctly and showed
pressure unavailable.

### Regression suite — PASS with known suite-load cases

Final build `c4081e11df79`: Python **391 passed, 1 skipped**; translations 1045 keys; encoding 48
files; typecheck/build pass. The full isolated browser suite was **186 passed, 4 failed, 10 skipped**
(200 tests, 22.8 min). The four failures are the previously recorded suite-load cases (`gate-f`
playback cadence, `motion-preview` body/door, `offset-picking`, centred `partition` mixed draft); a
combined isolation rerun gave 8 passed, 1 skipped and `offset-picking`, and `offset-picking` passed
alone in 16.1 s. None is an OTR-deck or export regression.

Local detail: deck summary (local evidence: ../.local/evidence/otr-deck-exports/deck-summary.json),
Gate A OTR proof (local evidence: ../.local/evidence/otr-deck-exports/gate-a-otr.json),
acceptance log (local evidence: ../.local/evidence/otr-deck-exports/acceptance.log), representative downloaded CSVs
under `.local/evidence/otr-deck-exports/`, and `browser-full.log`.


## Door-panel contact pressure implementation · Gates A–F · 2026-11-25

The execution brief defines the feature. This delivery was
implemented on the working tree after `001d2db` and exercised against the three supplied
Abaqus/Standard 2023 ODBs and new licensed Abaqus/Standard 2024 runs. **Solver execution, extraction
and the local numerical/UI acceptance are separate evidence from mesh sensitivity and physical
correlation, which remain unestablished.**

### Gate A · Deck and contact identity — PASS

The generated one-step deck for the 49-node panel profile contains exactly one
`*Nset, nset=DOOR_PROFILE_NODES, instance=PANEL-1`; the set equals the unique geometric R2D2 nodes,
excludes `PANEL_RP`, seal and body nodes. With global stress on it requests `*Contact Output \n
CSTRESS` once and `*Contact Output, nset=DOOR_PROFILE_NODES \n CFORCE` once; with global stress off
the door set requests `CFORCE, CSTRESS` together. `U` is present in `*Node Output`. The two-step deck
has the same request in both `Body seating` and `Closing`, and the body profile never appears in the
door set. An output-only opt-out and re-opt-in left `mesh_compat` unchanged; the opt-out deck hash
differed, the original INP bytes stayed identical, and the re-opted deck returned to the exact
original SHA-256.

| Case | Door nodes | Steps | Original INP SHA-256 | Door output off | Re-opt-in |
|---|---:|---:|---|---|---|
| one-step hollow | 49 | 1 | `c2c54ab272f5…` | `66796f0b7034…`, no door set | byte-identical to original |
| body-then-door | 49 | 2 | `d9842ffd2cae…` | `bbbb65d2757f…`, no door set | byte-identical to original |

Local detail: gate-a-deck.json (local evidence: ../.local/evidence/door-panel-pressure/gate-a-deck.json).

### Gate B · Numerical reference — PASS (exact)

The production extractor (`scripts/reference_extract.py`, shared `extract_odb`/`door_pressure`
modules) was run under Abaqus Python 2024 against all three supplied ODBs. The independent reader
(`scripts/reference_door_pressure.py`) was run separately at Step-1 final, Step-2 initial, Step-2
middle (array index 50) and Step-2 final. All **608 stations × 12 frames = 7,296 station samples**
matched on labels, station, pressure, both signed `CNORMF` components and null masks. Maximum
absolute differences were **0 mm station, 0 kPa pressure and 0 N force component**; the required
tolerances were 0.0001 mm, 0.001 kPa and 0.0000001 N. Positive-node counts were 30 / 35 / 39 at the
three final frames, matching the handoff. Native frame IDs (205, 251, 233 at the final Step-2 frame)
and times were retained.

| Case | Step-1 final (native) | Step-2 initial | Step-2 middle (native) | Step-2 final (native) | Positive nodes (final) |
|---|---:|---:|---|---:|---:|
| GENKOU | 0 kPa (117) | 0 kPa (0) | 608 stations (77) | 30 positive (205) | 30 |
| HK01 | 0 kPa (116) | 0 kPa (0) | 608 stations (110) | 35 positive (251) | 35 |
| HK02 | 0 kPa (120) | 0 kPa (0) | 608 stations (100) | 39 positive (233) | 39 |

The production frame `door_pressure` arrays retain the native `pressure_mpa` and the display
`pressure_kpa`, `CNORMF` components, per-node ambiguity entries, per-profile orientation/stations and
the two MPa→kPa units. Local detail:
gate-b-comparison.json (local evidence: ../.local/evidence/door-panel-pressure/gate-b-comparison.json).

### Gate C · Licensed current workflow — PASS (small synthetic case)

Two isolated licensed runs were completed through the normal browser workflow
(Dashboard → New project → Import DXF → roles → materials → mesh → fixture → motion → Prepare →
Submit) on disposable `SEAL_DATA`. The accepted run
`9efc065a-805c-4215-b651-3349f6ebba24` used the 24 mm imported door profile, a 2.5 mm closing stroke
over 0.5 s, default reporting width 100 mm and solver thickness 1 mm. Solver and extraction both
succeeded; exit codes 0/0. It produced 26 frames. The deck requested `CFORCE` once on the door set
and global `CSTRESS`, with `U`; no duplicate pressure request was present. The ODB contains one
`CPRESS` and one `CNORMF` field key (`General_Contact_Faces/General_Contact_Faces`) and the
pointed-at node 230, station **13.5 mm**, measured **165.36930203437805 kPa** native
**0.16536930203437805 MPa** with `CNORMF` **(2.5648099835962057e-05, 0.08260141313076019) N**.
Eleven door nodes were positive and the UI drew 11 arrows. The first attempt with a 6.5 mm stroke
(`313893f2-…`) was cancelled at step time 0.855 after 1461 increments without a completed result and
is not acceptance evidence.

| Artifact | Value |
|---|---|
| Run | `9efc065a-805c-4215-b651-3349f6ebba24` |
| Submitted INP SHA-256 | `58b467ad206c1378df164ac11ad72a103e56a6a2bca460a5f4cfe35c8e3f0ba0` |
| ODB SHA-256 | `b0eddc73e5f4108d88ce8a0b4c618ef894b3b539c0c1d2a8d57e7242d9f01645` |
| Results index SHA-256 | `bf69102fb3b2ee010f8adcdbf5a6c262aac30f569896f1ada8b6b2fc4ecd729b` |
| `.aqresult` SHA-256 | `7b6e159754b54dbbfeed3b3877a621ec974db7fbddd96d931a44c0ab95d22073` |

The same nonzero node was read directly from the ODB (`scripts/read_app_odb_node.py`, Abaqus Python
2024), from the live Results artifacts and from the reopened `.aqresult`: pressure, native MPa and
both force components were bit-identical (differences 0.0). Local detail:
gate-c-evidence.json (local evidence: ../.local/gate-c/evidence/gate-c-evidence.json) and
gate-c-odb-node.json (local evidence: ../.local/gate-c/evidence/gate-c-odb-node.json).

The required **body-plus-door** case was also executed through the same API → worker →
Abaqus/Standard → extractor path in a second isolated root: run
**`25fa7055-7cbe-4b20-9257-f1f5841525b6`**, 4.0 mm body seating / 2.5 mm door closing at 0.4 s each,
42 frames (21 per step), solver and extraction exit 0/0. The deck requested door output in both
steps. The door profile has 49 stations; Body seating had **zero** positive door pressure and
Closing had 9 positive stations. The final closing peak was node 250 at station **11.5 mm**, native
**0.005145416595041752 MPa** = **5.145416595041752 kPa** with CNORMF
**(−3.088685787133727e-07, 0.002571261487901211) N**. INP SHA-256
`24f990cdf3698f28342c64d6c1686d98ad2d8173dc5d1aabd89b573619c35acc`; ODB
`9194b691d804bb1da315828dec5ab0364b5b930a123739bd6bbcc49162eea33b`; index
`46467c0f23fbc566d4ceeefd2dfdc8bb58d30febfffe2b9ff756fa3bf4720859`. Local detail:
gate-c-twostep.json (local evidence: ../.local/gate-c/gate-c-twostep.json).

### Gate D · Arrow and graph behavior — PASS (browser)

A disposable result packaged from the supplied GENKOU ODB (`scripts/reference_extract.py` plus the
portable container) was opened in the normal Results UI. The profile selector exposed all six upper
profiles. On `UPPER_ROOFBARA-1` the final Step-2 frame had 124 stations, **6 positive stations in two
separated patches**, no null gaps and a run-wide maximum of 46.5045 kPa. Selecting the graph point at
node 17 recovered station **56.405592 mm**, **45.509089 kPa**, native **0.045509089 MPa** and
`CNORMF` **(0.021603798, 0.014067459) N**; the plotted arrow direction dotted with the normalized
world force above 0.999. The glyph anchor matched the independently re-projected deformed node
within the 2 CSS px requirement. A measured-zero frame (array index 50) showed a zero line and zero
arrows; step transition, a delayed frame fetch, profile changes and playback kept the arrows, graph,
frame label and camera together. At 1280 × 720 both axis titles remained inside the viewport. Local
screenshots: EN (local evidence: ../.local/evidence/door-panel-pressure/gate-d-genkou-en.png) and
JA (local evidence: ../.local/evidence/door-panel-pressure/gate-d-genkou-ja.png).

Playback timing on the licensed run, same build and data, measured through the frame-count mutation
stream: arrows on median **280.8 ms**, p95 296.3 ms, one camera signature; arrows off median
**266.3 ms**, p95 280.8 ms, one camera signature. The difference is 14.5 ms in the median; no camera
jump or stale frame was observed. Local detail:
gate-f-timing.json (local evidence: ../.local/gate-c/evidence/gate-f-timing.json).

### Gate E · Portability and history — PASS

The worker published the licensed run as a `.aqresult`; opening it in an empty fresh data root
preserved all 26 frames byte-for-byte, the index, frame order, the 49-label/24 mm profile axis,
native MPa / display kPa / conversion and the history CSV. The source artifacts were hashed before
and after and were unchanged. A retained pre-pressure vertical result was also packaged and reopened:
it has no `door_pressure` metadata, but all 26 frames and history stayed identical, so older results
remain readable. A DEMO result opened with **Door-panel contact pressure is unavailable for this
result**, while its force–displacement plot, export, history CSV, units and `Synthetic data (DEMO)`
provenance stayed available. Local detail: gate-e-reopen.json (local evidence: ../.local/gate-c/evidence/gate-e-reopen.json),
gate-e-legacy.json (local evidence: ../.local/gate-e/gate-e-legacy.json) and
Gate E DEMO (local evidence: ../.local/evidence/door-panel-pressure/gate-e-demo.png).

### Gate F · Regression and reporting — PASS (with known suite-load exceptions)

- Python: **383 passed, 1 skipped** (the opt-in Abaqus-Python roundtrip), exit 0. New
  `tests/test_door_pressure.py` covers profiles, orientation, units, duplicate/ambiguity, identity,
  deck output combinations, the two-step deck and display metadata.
- Translations **990 keys** both languages; encoding 47 files; typecheck pass; release
  **`24102ca8108b`** (`index-Duef0qdY.js`, API 3); `scripts/schema.py` regenerated `generated.ts`
  with only the additive `door_pressure` field.
- Browser acceptance specs: `door-pressure.spec.ts` (external GENKOU, pass), `door-pressure-app.spec.ts`
  (existing licensed run, pass), `door-pressure-run.spec.ts` (full Dashboard → import → Prepare →
  licensed submit → Results, pass, 53.1 s), `door-pressure-timing.spec.ts` (arrows on/off, pass).
- Full isolated browser suite on build `24102ca8108b`, port 19930: **171 passed, 4 failed,
  8 skipped** (183 tests, 12.5 min). The four failures — `gate-a` camera Fit/reset comparison,
  `materials` library validation, `offset-picking` and the centered `partition` guide — all passed
  together in a 17.1 s isolated rerun on port 19931, so they are suite-load behaviour, not this
  feature. The in-suite `gate-f` playback cadence passed. The door-pressure on/off measurement above
  used the same licensed data and build.
- DEMO browser check: pressure unavailable, one force chart, export and history CSV available,
  provenance still `Synthetic data (DEMO)`. Screenshot (local evidence: ../.local/evidence/door-panel-pressure/gate-e-demo.png).

### Separate status

- **Solver execution:** yes, two accepted small licensed runs (`9efc065a…` door-only and
  `25fa7055…` body-then-door) plus the supplied reference ODB reads and one cancelled trial.
- **Actual extraction:** yes, production extractor output, not a manufactured result.
- **Mesh sensitivity / physical correlation:** **not established.** One mesh and one stroke were
  solved; no refinement study, independent physical measurement or agreed tolerance exists.
- **Software rendering:** the browser arrow/graph evidence used SwiftShader in Edge.
- **Pressure sign:** the accepted frame contains compressive (positive) values only. Tensile sign
  handling is implemented and unit-tested but not exercised by a solver result.

## Door-panel contact pressure reference and keyword pilots · 2026-11-25

The execution brief defines the feature and release gates. On checkout `001d2db` the [independent reader](../scripts/reference_door_pressure.py) opened all three supplied Abaqus/Standard 2023 ODBs read-only under Abaqus Python 2024. The final-step door nodal CPRESS and CNORMF, station and deformed position matched a separate native ODB traversal at all **1,824 stations** across the three closing frames. The three final seating frames contained **1,824 measured zero pressure/force samples** on those same profiles. The original INP and ODB SHA-256 hashes were unchanged after the inspection. The measured units use the N–mm convention.

| Reference ODB (SHA-256 prefix) | Final native frame | Upper profile, node | Station (mm) | CPRESS (kPa) |
|---|---:|---|---:|---:|
| GENKOU `41abb0adaca4` | 205 | UPPER_ROOFBARA-1, 17 | 56.405592 | 45.509089 |
| HK01 `1eec6dc2a047` | 251 | UPPER_ROOF-1, 44 | 28.074212 | 47.434494 |
| HK02 `e8a678a2a7ca` | 233 | UPPER_LOWER_HINGEBARA-1, 39 | 29.612239 | 30.820487 |

Three new, sequential, synthetic Abaqus/Standard 2024 jobs completed, each on one CPU with five Standard tokens checked out. The normal mesh and INP writers produced their base decks. The test harness edited the contact output blocks and door NSET **in scratch copies** and submitted those copies directly. The one-step cases used solver thickness 1 mm, reporting width 100 mm and a 5.5 mm closing stroke. The two-step case used a 1.5 mm mesh and a moving body below the seal. The native reader tested field extraction; product pressure extraction and UI remain implementation gates.

| Pilot | Submitted INP / ODB SHA-256 prefixes | Measured result |
|---|---|---|
| `pressureunique` | `5ca4c67ecc33` / `97a7d404583d` | Global CSTRESS plus door NSET CFORCE. All 49 door stations had one CPRESS and one CNORMF. All zero initially, 14 positive in the last frame. Closing node 262 at 18.5 mm had **102.009602 kPa**, CNORMF (−0.0001272505, +0.05108861) N. |
| `pressureproof` | `3806c4d89ea3` / `62d48e204712` | Global CSTRESS plus door NSET CFORCE **and** CSTRESS. At the final frame the same ODB field had **98 CPRESS records for 49 nodes**, with two identical scalars per node, alongside 49 CNORMF records. |
| `pressuretwostep` | `622afb3699a6` / `d15bf36971cc` | Door NSET CFORCE and CSTRESS only in both steps. 17 pressure/force samples on each final door frame. `Bodyseating` had zero positive samples. Closing had six; node 103 at 6.0 mm had **70.216551 kPa**, CNORMF (−0.0003574215, +0.10495484) N. |

The 2024 solver reported DAT/MSG warnings in all three runs, including negative-eigenvalue warnings. These jobs establish output availability, units and duplicate behavior. They do not establish numerical sensitivity, production seal performance or physical correlation. The existing `test_abaqus.py`, `test_two_step.py` and `test_results_fields.py` modules returned **51 passed, 1 skipped**. The operator service was outside the test path. Local source hashes and profile measurements (local evidence: ../.local/evidence/door-panel-pressure/reference-summary.json) · Local reference plot (local evidence: ../.local/evidence/door-panel-pressure/GENKOU-door-pressure.png)

## CAE 2024 material-reference check · 2026-11-25 (CAE license used, no solver)

One Abaqus/CAE 2024 noGUI session (`abaqus cae noGUI=…`) imported the app-emitted material keyword
blocks for five representative source combinations and re-read every behaviour, option and numerical
row from the resulting CAE material objects. This checks the **input keywords and values**, not
solver acceptance, convergence or physical behaviour. No analysis was submitted and no ODB exists.

| Case | Source definition | CAE 2024 re-read | Verdict |
|---|---|---|---|
| `E13` | Density + Hyperfoam test data, N=1, `moduli=LONG_TERM`, lateral flag OFF, 130 rows | `n=1`, `testData=ON`, `moduli=LONG_TERM`, 130 rows with the lateral column omitted (CAE pads its storage with 0) | PASS |
| `EPTO_E110` | Density + direct Hyperfoam, N=1, `moduli=INSTANTANEOUS`, 3 coefficients | `n=1`, `testData=OFF`, `moduli=INSTANTANEOUS`, table equals source | PASS |
| `DKSPONGEHK` | Density + direct Hyperfoam, N=5, `moduli=INSTANTANEOUS`, 15 coefficients + Prony 3×3 | `n=5`, `moduli=INSTANTANEOUS`, 15-value table equals source; `*Viscoelastic, time=PRONY` 3 rows equal source | PASS |
| `E18WW` | Density + Yeoh N=3 (6 coefficients) + Mullins constants (3 values) | `type=YEOH`, `n=3`, table equals source; `mullinsEffect` table equals source | PASS |
| `SPCC` | Density + isotropic elastic + 8-row isotropic plastic table | `*Elastic` and all 8 plastic rows equal source (including the source's non-monotonic row) | PASS |

Two real writer defects were found and fixed by this check; neither had been caught by reading the
keyword reference:

1. A direct `*Hyperfoam` row must be packed at most **eight values per data line**. The app emitted
   one 3N-value line, which CAE 2024 rejected (`IndexError: tuple index out of range … *HYPERFOAM`).
2. CAE 2024 rejects a `DEFINITION` parameter on the Mullins constants form; the accepted keyword is
   the bare `*Mullins Effect`.

Artifacts (local, ignored by Git): `.local/evidence/cae-reference/` contains the app INPs, the CAE
re-read JSON (`cae-reference-final.json`), the verdict (`cae-reference-verdict.json`, **5/5 PASS**)
and the keyword-form matrix that established the two fixes. Library SHA-256
`7ab001b64d3a35fe6d40bdc9c3feb253b74b4e2480e8615e34be635084dbbca6`, 79,592 bytes, 27 records.

**Not verified.** A licensed solve of any Hyperfoam card, hyperelastic/plastic convergence, the CAE
GUI Material Library Manager file-open path, and direct N>1 Ogden/Polynomial hyperelastic tables.

## Independent file and CAE material software checks · 2026-11-25

Release `81fc7a73aa30` previewed all 27 supplied CAE cards. The ordinary import endpoint registered two and skipped 25 when every source record was requested. Exporting the selected PA6 card returned the entire original 27-record library. A synthetic model with unregistered cards could prepare without a registry-related readiness finding. The audit and execution handoff records the Hyperfoam source options, open-file and fixture reproduction, and full-suite outcomes. This audit used read-only access to operator metadata and disposable application runs. It adds no licensed solver, CAE GUI or physical-correlation evidence.

## Independent retained material-overlay replay · 2026-11-24

An independent read-only check used completed run `632ad17b-fae7-4774-a9e9-ee1e550523c7`, its submitted setup, converted index and frames. All **783** deformable elements mapped to material assignments. Counting instance-qualified corner edges gave **8** shared by different materials, **4** across different CAD faces with the same material, **1,370** internal to a single face and **239** perimeter edges. A fresh Edge session on isolated frontend `4933ae101e08` displayed **8 interfaces and 239 perimeters** in both languages. Original results were only read. This is a viewer check with previously generated data.

Recounting manufactured run `9b713f7e-9f87-4c96-9be2-cb9e86485fb4` gave the reported 36 interfaces, 184 perimeter edges and 567 mapped deformable elements. All 1,006 other interior edges were within **one CAD face per edge**. This sample has zero same-material edges between distinct faces. The earlier counter checked the material identity only. Operator health during this later audit reported API `be1bb24c071006c8`, release `4933ae101e08`. No additional licensed solve or CAE library round-trip was performed.

## Workbench edit/readiness/dashboard/axis/outlines pass · 2026-11-24 (no solver launch)

No Abaqus license was checked out, no solver process was started and no retained operator artifact
was read or modified. Every "completed" run in this pass came from the license-free launcher double
(`tests/fake_abaqus.py`) through the real API → SQLite queue → worker → artifact path. Results are
therefore **manufactured test evidence**, not solver physics.

| Item | Value |
|---|---|
| Verified build | API `be1bb24c071006c8`, release `4933ae101e08`, entry `index-BZ3wYYIK.js`, API 3 |
| Checkout | `84ab7a2` plus the uncommitted changes in this pass |
| Isolated data | `--test-data` temp root on port 8876; disposable `SEAL_DATA` for Python |
| Operator instance | port 8765 release `5be20b24e6d0`; not contacted, stopped or modified |
| Manufactured Gate E run | mesh 708 nodes / 615 elements; 567 deformable seal elements, all mapped; 36 internal material interfaces; 184 perimeter segments; 1006 same-material interior edges excluded; rigid `PANEL-1` excluded |
| Solver physics | **not exercised** |
| Numerical sensitivity | **not exercised** |
| Physical correlation | **BLOCKED** |
| Self-contact participation | **BLOCKED** |
| Retained operator result | not re-read; the brief's 8-interface / 4-same-material-seam observation is the operator's measurement |

The material-interface counts were computed independently of the renderer from `results.json`
connectivity and the job's immutable revision using `.local/gate-e-counts.py` (isolated, license-free).
A separate browser test recomputes the same count from the artifact and asserts it against the drawn
overlay, legend and interface count.

## Force-axis replay of retained licensed run 76b20d84 · 2026-11-24 (no solver launch)

The oblique two-panel run recorded below was replayed through the built UI from a **copy** of its
retained artifacts. No Abaqus license was checked out, no solver process was started and the original
artifacts were not modified. This check answers only whether the viewer plots and exports the stored
measured components on the selected step's own projection axis.

| Item | Closing | Body seating |
|---|---|---|
| Role / instance / RP label | door / `PANEL-1` / 275 | body / `BODY-1` / 322 |
| Direction d (global XY) | (0.6, −0.8), −53.1301° | (0, 1), 90° |
| Final signed raw RF (N) | (0.0130300671, −0.0774725974) | (−2.0×10⁻¹³, 1178.3289795) |
| Final dot product RF·d (N) | 0.0697961181 | 1178.3289795 |
| Reporting basis | total width, W = 100 mm, t = 1 mm | same |
| Final displayed force (N) | **6.979611814** | **117832.8979** |
| Plot samples checked | 31 | 21 |
| Max absolute plotted-vs-independent difference | 0 | 0 |
| Max absolute exported-row-vs-trace difference | 4.68×10⁻¹² | 2.19×10⁻⁷ |

The exported second row was read from the two-row CSV download after switching the **Curve step**
selector. The independent arithmetic used the stored `rf1`/`rf2` and the step direction, multiplied
once by W/t. Reverse Y was off for these readings.

**Limits.** This is agreement between the stored measured components, the plotted trace and the exported
row for one retained run. It is not a new solve, not a mesh/time sensitivity study and not physical
correlation. The very large body-seating value is the run's recorded reaction under the represented
100 mm width, not an independently validated contact force.

## Second UI and 2D engineering pass — licensed execution · 2026-11-24

Three small disposable synthetic cases were run through the normal API -> worker -> Abaqus 2024 solver ->
Abaqus-Python extractor path on this machine, under an isolated `SEAL_DATA`
(`.local/phase2-licensed/data`). License checkout succeeded (5 tokens from the local Flexnet server).
Artifacts were retained under `.local/phase2-licensed/`; they are not committed. No operator project,
retained licensed run or original drawing was modified.

**These are execution and extraction results, not physical validation.** All three runs completed with
repeated contact penetration-error and cut-back warnings. They do not establish mesh/time sensitivity,
contact onset accuracy or agreement with an independent reference.

### Case 1 — vertical door-only reference (t = 1 mm, W = 100 mm, stroke 2.5 mm at −90°, 0.5 s)

| Item | Value |
|---|---|
| Run | `b3859d0a-606f-4685-93bb-ba199e2d4d96` |
| Solver / extraction | Succeeded / Succeeded (Completed) |
| Mesh digest | `5a3bfaa14c54f97c3a9ffb3c345fcfda8e5ca8fe84b3cc9f8063151be0d68bad` |
| Input deck SHA-256 | `59a7bb66c7360de7a8e062baa0b0f4fed66a219a825701b91a123dab7c1ec768` |
| Frames / aligned samples | 26 / 26 |
| Final measured RP | U1 = 0.0, U2 = −2.5 mm; RF1 = 0.0001033 N, RF2 = −0.0122732 N |
| Projection | (RF·d) = +0.0122732 N at d = (0,−1) |
| Displayed total | 0.0122732 × 100 / 1 = **1.2273 N** (matches `history.csv` `force`) |
| Thickness / width / basis | 1.0 mm / 100.0 mm / `total_width` |
| Contact | named pairs, door 0.7 / body 0.7 / self 0.7 |

### Case 2 — oblique two-panel with distinct coefficients

Door stroke 5.0 mm at −53.130102° → Δ = (3,−4) mm over 0.6 s; body stroke 2.0 mm at +90° → Δ = (0,2) mm
over 0.4 s; μ door 0.17, body 0.43, self 0.81.

| Item | Value |
|---|---|
| Run | `76b20d84-dc96-4d24-8059-85ed8a3942ad` |
| Solver / extraction | Succeeded / Succeeded (Completed) |
| Mesh digest | `c3a80d49512a03bce4a43e6e1bf59bf78b34362502993849db11aeadb6910282` |
| Input deck SHA-256 | `83093f33d9b095665f41938b674242bc576c86217fb32e9c891c4d4ce75c32b4` |
| Frames / aligned samples | 52 / 52 |
| Body seating final | U = (0, 2.0) mm; RF2 = 1178.329 N; projected total 117832.9 N at W = 100 |
| Closing final | U = (3.0, −4.0) mm; RF = (0.013030, −0.077473) N |
| Closing projection | 0.6(0.013030) + (−0.8)(−0.077473) = 0.069796 N → **6.9796 N** total |
| Metadata | two steps, directions (0,1) and (0.6,−0.8), Δ (0,2)/(3,−4); μ 0.17/0.43/0.81; W = 100; t = 1 |
| Contact evidence | `.msg` reports contact points changing open→closed in both steps; the datacheck names the three surface interactions and property assignments |

The body-seating reaction is very large (1178 N raw at 2 mm into the seal) and is reported as a numerical
observation, not a validated physical magnitude.

### Case 3 — bonded partition, two child materials, then solve

Synthetic foot cut at x = 0 from (0,0) to (0,3.2); children assigned `base_rubber` and `bulb_foam`;
default door closing 10 mm.

| Item | Value |
|---|---|
| Run | `bbe7a44c-773d-4fe6-8973-6b8f90860caf` |
| Solver / extraction | Succeeded / Succeeded (Completed) |
| Input deck SHA-256 | `3ef78cf39268e83e4da348c7e0e2066eb12b91c41e6254c563386f409f6047b8` |
| Children / areas | `p09bfe93481f1`, `p09bfe93481f2`; 28.8 / 28.8 mm² |
| Sections in INP | 3 (`REGION_1`..`REGION_3`) with both child materials |
| Interface | 9 shared mesh nodes between the two children; no internal seam side in `SEAL_EXTERIOR` |
| Frames / samples | 51 / 51; final U2 = −10.0 mm, total force 1264.84 N at W = 100 |
| Contact | door ↔ seal and seal ↔ self (no body); 0.7 each |

### What these runs do not establish

- **Self-contact participation — BLOCKED.** No measured pressure/slip evidence shows the seal touching
  itself. The self pair is declared and accepted by the input processor, but no claim of occurrence is made.
- **Numerical sensitivity — BLOCKED.** No mesh or time/ramp refinement was run.
- **Physical correlation — BLOCKED.** No independent reference measurements or agreed tolerances exist.
- **Convergence quality.** The message files show recurring “penetration error too large compared with the
  displacement increment”, displacement-correction and cut-back warnings. A Completed status alone is not
  convergence-quality evidence.
- A first vertical attempt (`c7a7e2e9-…`) solved but failed extraction because the metadata version had been
  bumped; that defect was fixed (version restored to 1 for the installed extractor) and the case re-ran.
  The failed artifacts were kept under `.local/phase2-licensed/vertical-odb-failed-extraction/`.

## UI redesign, direct deletion and seal partitioning · 2026-11-23

This slice changed the browser/API workflow and added a CAD material partition. **No licensed solver
was launched, no license was consumed and no retained ODB/INP/history was modified.** The four
engineering outcomes stay separate:

| Outcome | State |
|---|---|
| Software behaviour | Exercised by pytest domain/API/mesh/deck tests and the isolated browser harness (`--test-data` launcher double). A partition of the synthetic foot at x = 0 produces two bonded children that share one conforming interface node set, one `*Solid Section` per region, and an internal seam absent from `SEAL_EXTERIOR`; both door-only and two-step deck writers were inspected. |
| Licensed execution of the partition | **Not performed.** The partition feature has no licensed ODB, reference run ID or extraction evidence. The manufactured launcher double is not solver evidence. |
| Extraction/ODB agreement | Not revalidated in this slice. The retained moving-body, held-body and neo-Hookean runs were not replayed read-only here. |
| Numerical sensitivity (mesh/time) | Not studied for the partition children. A topology change necessarily produces a new mesh; no convergence comparison was executed. |
| Physical correlation | **BLOCKED** — still no independent reference measurements and no agreed tolerance. A converged run or a shared-interface mesh cannot establish physical accuracy. |

Partition material cards are inherited from the parent. The deck records the same section thickness for
both children and the unit system N-mm-s-tonne; the internal cut is a bonded interface, not a contact
surface. Prior licensed runs predate the partition feature and remain comparisons only.

## New default under verification · 2026-11-23

New models prescribe door U2 = −10 mm (Y-positive upward); this is not a gap
measurement or a safe-compression limit. Earlier licensed cases and their
recorded commands remain unchanged. No licensed solve or independent physical
correlation of the new default was performed in this repair.

Read-only `Get-FileHash -Algorithm SHA256` checks of the retained moving-body
5 mm-gap, held-body and neo-Hookean input decks matched the three hashes in the
records below. This checks file integrity only; the ODBs, revision linkage,
extraction agreement and licensed viewer replay were not independently
revalidated in this repair.

This document states exactly what is supported, what has been executed, and what remains unverified.
It is deliberately conservative: a solver finishing is **not** evidence of engineering accuracy.
Three outcomes are kept separate everywhere: solver executed, extraction succeeded, engineering
comparison passed.

## Supported analysis scope

| Aspect | Supported |
|---|---|
| Solver | Abaqus/Standard 2024 |
| Formulation | 2D plane stress (`plane_stress`), nonlinear geometry, implicit dynamic ramp |
| Elements | CPS3 (triangle), CPS4R (reduced-integration quad) |
| Rigid body | One or two R2D2 rigid profiles (moving door, optional moving body), each with its own reference node, contact surface and assembled instance |
| Material | Linear elastic, or hyperfoam with uniaxial test data (`*Hyperfoam, N=1`) |
| Contact | Hard general contact (`pressure-overclosure=HARD`), all exterior, Coulomb friction |
| Motion | Door closing from above the seal; body seating from above or below with the sign checked against the measured contact side; one or two steps |
| Fixture | Reviewed mesh-node selection (`WSFIX`); legacy CAD-edge mounting resolved to nodes |
| Mesh reuse | A new mesh is required only when geometry, roles, region fill or mesh controls change |
| Drawing curves | Exact B-spline (`SPLINE`) with control points/knots/weights, or the AutoCAD-compatible cubic through fit points; chord tolerance 0.02 mm for display and approximation |
| History output | `U1, U2, RF1, RF2` at the reference point that owns each step |
| Field output | `U`, `RF` (nodal), `LE`, `S` (element), `CSTRESS` (contact) requests |
| Units | N, mm, s, tonne (density in tonne/mm³, stress in MPa) |

Not supported: 3D solving, more than two moving rigid profiles, simultaneous panel motion, a door
that closes from **below** the seal (the door travel is negative by schema; a bottom mount uses the
moving-body role, whose travel sign is open), oblique X/Y motion, a profile that straddles the seal
or has an ambiguous contact side, arbitrary STEP assemblies, curved sweeps, installation preload,
full-perimeter closing, additional constitutive models.

## Physical assumptions

- Plane stress with an explicit section thickness. Thickness is applied to the contact surface and the
  solid sections consistently.
- The panel is rigid. Deformation of the mating component is not modelled.
- Contact is hard in the normal direction with Coulomb friction; no cohesive or adhesive model.
- The prescribed travel starts from the assembled position. The reported initial vertical clearance is
  the minimum gap between the faceted seal boundary and the panel profile at that position, measured
  along Y over the shared X range. It is positive for a panel above **or** below the seal; the contact
  side is measured from the drawn profile, not assumed.
- Force reporting is either total reaction (N) or reaction per millimetre of thickness (N/mm), chosen
  explicitly and recorded in the run metadata.
- Signed global components are preserved end to end. The chart projects `U` and `RF` onto the
  configured closing direction; it never replaces the raw component history.

## Door response definition

For a closing direction `d` (unit vector, `[0, -1]` for the vertical template):

- closing travel `= (U - U_step_start) · d`, measured from the first sample of the closing step;
- closing force `= (RF · d) / normalization`.

Abaqus reports `RF2 < 0` while the seal resists the downward stroke, so a resisting seal produces a
**positive** closing force. This was measured, not assumed (see below). The raw `u1, u2, rf1, rf2`
values are stored in every history row and in `history.csv`; `results.json` is never rewritten to
reflect a display preference. The "Reverse X sign" and "Reverse Y sign" controls affect only the chart
and the client-side "Export displayed curve" CSV.

## What has actually been executed

| Check | Status | Evidence |
|---|---|---|
| Deterministic INP generation with required keywords | PASS | `tests/test_abaqus.py::test_deck_sections_history_mesh_and_motion` |
| History request covers all four signed components | PASS | same test (`U1, U2, RF1, RF2`) |
| Material card mapping and section assignment | PASS | `tests/test_abaqus.py`, `apps/web/tests/materials.spec.ts` |
| Element set / mounting / rigid reference point | PASS | `tests/test_abaqus.py`, `apps/web/tests/workflow.spec.ts` |
| Deck rejection of invalid material and mounting data | PASS | `tests/test_abaqus.py` |
| Gmsh meshing and inverted-element rejection | PASS | `tests/test_geometry.py`, `tests/test_workbench.py` |
| Abaqus launcher argument construction (batch fixture) | PASS | `tests/test_abaqus.py::test_windows_batch_launcher_spaces_and_fixed_arguments` |
| Completion-evidence detection, license diagnosis | PASS | `tests/test_abaqus.py` |
| History alignment, step identity and projection | PASS | `tests/test_abaqus.py::test_histories_align_in_time_and_normalize` |
| Role-aware clearance, contact normals, two-step deck and per-motion projection | PASS (license-free) | `tests/test_two_step.py` (24 tests, A–M and the user scenario) |
| Readiness exposes the assembly measurement and penetration blocker | PASS (license-free) | `tests/test_two_step.py::test_readiness_exposes_the_bottom_body_measurement` |
| Assembled viewport instances and Motion/Review diagnostics | PASS (browser) | `apps/web/tests/assembly.spec.ts` |
| Door response is projected, sign-reversible, exported | PASS | `apps/web/tests/curve.spec.ts` |
| ODB extraction round trip (`abaqus python`, manufactured ODB) | PASS (optional) | gated by `SIMPLIFY_ABAQUS_TEST_LAUNCHER` |
| **Real licensed Abaqus/Standard closing analysis** | **PASS** | below |
| Mesh-first fixture: exact `WSFIX` from a saved node selection | PASS | `tests/test_fixture.py`, `apps/web/tests/fixture.spec.ts` |
| Spline import, tessellation and meshing follow the drawn curve | PASS | `tests/test_spline.py` |
| Licensed closing case through the mesh → fixture → deck path | **PASS** | below |
| Contact onset compared with a reference curve | **BLOCKED** | No trusted reference supplied |
| Force–displacement compared with a reference curve | **BLOCKED** | No trusted reference supplied |
| Mesh convergence study | **BLOCKED** | One mesh size only |
| Time-step / ramp sensitivity | **BLOCKED** | One duration only |

### Licensed execution record — door-only closing, 2026-11-21

Environment: Windows, Abaqus/Standard 2024 (`C:\SIMULIA\Commands\abq2024.bat`), 1 CPU, synthetic
"Hollow bulb section" (no proprietary geometry), mesh size 1.5 mm, travel −6.0 mm, step duration 0.5 s,
thickness 1.0 mm, total reaction reporting.

| Item | Value |
|---|---|
| Run UUID | `39f696ee-c757-44ba-bb42-9e8f9671bfe6` |
| Retained local evidence | `.local/licensed-evidence/39f696ee-c757-44ba-bb42-9e8f9671bfe6/` on the reviewed machine; generated files are excluded from Git |
| Solver / extraction | `Succeeded` / `Succeeded`, launcher exit 0 at both stages |
| Wall time | 38.2 s (solve + extraction) |
| Analysis status | `THE ANALYSIS HAS COMPLETED SUCCESSFULLY`, 47 increments |
| `analysis.inp` SHA-256 | `4e3cf6fe1d1f564d2e969bb87bfe8335ecbafe62d645c2f171008eda4666fc35` (matches the recorded `input_hash`) |
| `mesh.json` SHA-256 | `59d98e164692a301ae112520b0ea23de6abdc2eecacfce56ada5a572adb95a2c` |
| Frames / steps | 26 frames, one step `Closing` |
| `WSFIX` membership | 13 node labels: 1, 2, 15–25 |
| Held-node displacement | max \|U\| over **all** frames = 8.25e-37 mm (floating-point zero) |
| Panel RP `U2` | 0.0 → −6.0 mm, monotonically non-increasing |
| Geometric initial clearance | 1.80 mm (reported in `result-metadata.json`) |
| First contact sample | t = 0.16 s, travel 1.92 mm, `RF2` = −1.38e-3 N |
| Final `RF2` / projected closing force | −0.3335 N / **+0.3335 N** |
| Final signed `RF1` | −2.45e-6 N (extracted final sample) |
| Exported CSV identity | `closing_force_N == -panel_RF2_N` and `closing_displacement_mm == -panel_U2_mm` for every row (exact) |
| Unavailable outputs | none |

Interpretation and tolerances actually used:

- **Contact onset vs geometry.** The reported clearance (1.80 mm) and the solver's first contact sample
  (1.92 mm) agree within one history output interval (0.24 mm). This checks that the geometric
  clearance quoted by the tool is a fair predictor of when contact starts; it is **not** a correlation
  with a reference curve.
- **Held nodes.** `WSFIX` was checked by exact set membership against the INP and by a
  floating-point-zero displacement tolerance (1e-12 mm) over every frame.
- **Projection.** Checked as an exact arithmetic identity against the raw history, in both the stored
  index and the CSV.
- **No engineering tolerance has been agreed** for force magnitude, contact pressure or onset, so no
  correlation claim is made.

### Licensed execution record — mesh-first fixture, 2026-11-21

Same machine, launcher and synthetic section as above, but driven through the mesh-first workflow:
generate the mesh, box-select an explicit node patch, save the fixture, prepare the deck, submit.

| Item | Value |
|---|---|
| Model revision | `35462af6-768b-4b8b-b176-d9450ebaf7b0` |
| Mesh job / digest | `cc3fcc81-2f7c-4ffa-9c57-dbe98df396f7` / `59d98e164692a301ae112520b0ea23de6abdc2eecacfce56ada5a572adb95a2c` |
| Mesh compatibility digest | `1b214a822a3eccce719af0f3682d48b37c825f6a0c9eaa5652ce73a48194aad1` |
| Fixture | 18 labels `WS-1:{1, 2, 15–26, 42, 100, 117, 121}`, hash `a83ea4905bcb1ac9c224ddf41103d723435ec8cf296db450ff00b137a9b2497f` |
| Selection rule | deformable WS nodes with `y ≤ 1.0 mm` (a rectangle, not a CAD edge) |
| Deck job / SHA-256 | `f53ed7d3-fca8-48ae-8c96-17f825a41536` / `b68b7d84c31cdf60d1276cccd86d21f1452c2fb6b0519dfd33bcd870e3457ed7` (file hash equal to the recorded `input_hash`) |
| Run | `54b7be8c-d260-4a65-adcf-0205263032f3`, solver and extraction `Succeeded`, 42.3 s |
| Analysis status | `THE ANALYSIS HAS COMPLETED SUCCESSFULLY`, 48 increments |
| `WSFIX` in the submitted deck | exactly the 18 selected labels (set equality; no extra node) |
| Selected-node displacement | max \|U\| over all 26 frames = 8.03e-37 mm |
| Panel RP `U1` / `U2` at the end | 2.0e-41 mm / −6.0 mm (prescribed travel attained) |
| Panel RP `RF1` / `RF2` at the end | −1.95e-5 N / −0.33797 N |
| Projected closing force | +0.33797 N |
| First contact sample | t = 0.16 s, travel 1.92 mm, `RF2` = −1.39e-3 N |
| Geometric clearance | 1.80 mm |
| Raw CSV | `panel_RF2_N` = `panel_total_RF2_N` = −0.33797; `closing_force_N` = `closing_total_force_N` = +0.33797 |

Checks and tolerances used:

- **Fixture exactness.** The `WSFIX` list parsed from `analysis.inp` equals the saved label set
  element-for-element; no neighbouring node and no rigid-panel node is present.
- **Held nodes.** Every selected label appears in the ODB and its displacement is below 1e-12 mm in
  every frame.
- **Attained travel.** The RP `U2` equals the prescribed −6.0 mm; the transverse `U1` is numerically
  zero, so no unintended in-plane motion was introduced.
- **Contact.** Onset at 1.92 mm travel versus a reported clearance of 1.80 mm, i.e. within one 0.24 mm
  history output interval. Self-consistency, not correlation.
- **Force.** A different fixture patch changes the force curve: this case gives −0.33797 N against
  −0.33351 N for the earlier 13-node edge fixture, a 1.3 % difference. Neither value is a pass
  threshold; there is still no trusted reference.
- **Provenance.** `result-metadata.json` records `fixture.source = mesh-node-selection`, the 18 labels
  and the count; `results.json` carries the same block.
- **Provenance re-extraction (2026-11-21, after this record was first written).** The originally
  retained `results.json` was produced by an extractor build that predated the `fixture` header block,
  so only `result-metadata.json` carried the labels. The same ODB was re-extracted with the current
  extractor into `.local/licensed-evidence/54b7be8c-reextract/` (launcher exit 0). In that output both
  `result-metadata.json` and `results.json` carry the same 18 labels, and both sets equal the deck's
  `WSFIX`. The original run directory was left untouched; the run ID, mesh digest, deck hash and
  solver results above are unchanged.

## Native DWG evidence on the original drawing

Executed on the reviewed machine with `SEAL_ODA` and `ABAQUS_QOL_ODA` unset and the ODA entry
points replaced by functions that raise if called. `tests/test_dwg.py::test_original_drawing_reaches_a_deck_without_any_converter`
asserts that the converter is never reached, and the acceptance harness below runs the whole path.

| Item | Value |
|---|---|
| Drawing | `examples/hollow-section_2.dwg`, 14 503 bytes, header `AC1032`, SHA-256 `8592c3c2aa59530e7b937d58f6354f6beeb24b6bc56cfcb6d37945e483aac771` (matches the expected value) |
| Units | header `$INSUNITS = 4` (millimetres), confirmed by the reader |
| Reader | ACadSharp 3.8.35 (MIT), `integrations/dwg/bin/dwg-inventory.exe` → `DwgReader.Read`; no DXF, ODA, AutoCAD automation or network |
| Model space | 5 entities on one layer (`0`): 1 `LINE` (handle CC), 1 `LWPOLYLINE` (D7, 8 vertices with 4 bulges), 3 `SPLINE` (CD 21 fit points, 11D 13 fit points closing on itself, 120 6 fit points) |
| Spline provenance | All three are **fit-point** splines (`controlPoints` empty, `knots` empty) and were reconstructed with the AutoCAD-compatible cubic; recorded in `import-report.json` as `{"fit_points": 3}` |
| Accounting | 0 unknown entities, 0 skipped entities; reader warnings: one unlisted `SUN` object, one unresolved `CellStyle` table reference, three `knot count does not match control points` notes that reflect the fit-point-only storage |
| Canonical model | 11 analytic edges, 13 vertices, 3 components: seal loop (LINE CC + SPLINE CD + cavity SPLINE 11D), body profile (D7), door profile (SPLINE 120) |
| Regions | 1 filled region with 2 loops (outer + cavity) and 1 cavity; filled area 98.29 mm²; 2 open chains excluded and offered as rigid profiles |
| Mesh | 83 CPS3 + 291 CPS4R (WS) + 38 R2D2 (door), 453 nodes; the 128.32 mm² cavity contains **0** material elements; the body component is reported as excluded, not silently dropped |
| Fixture | 15 nodes `WS-1:{1, 2, 98–110}` on the mounting foot; `WSFIX` parsed from the deck equals that set exactly |
| Deck | job `bd6ec609-01b5-4ea8-a422-ff9bb79592bb`, SHA-256 `ff0de2ec50b3c9a5ac3570f99c3bfcc5df9b7974d0c94d1510377945a9afb827`, one step `Closing`, one rigid body (`PANEL_RP`), travel −6.5 mm, duration 1.3 s, thickness 1.0 mm |
| Run | `8a0cefa3-6bef-4eaf-97d6-94d3712c33b1`, solver and extraction `Succeeded`, evidence under `.local/dwg-acceptance-contact/` (ignored) |
| Solver | `THE ANALYSIS HAS COMPLETED SUCCESSFULLY`, 84 increments, 66 ODB frames |
| Held nodes | all 15 labels present in every frame; worst \|U\| over all frames = 8.40e-39 mm |
| Panel RP | `U2` 0 → −6.5 mm (prescribed travel attained), `U1` 2.66e-40 mm, final `RF2` −0.018122 N |
| Contact | first non-zero `RF2` at travel 5.70 mm against a reported geometric clearance of 5.66153 mm, i.e. inside one 0.1 mm output interval |
| Projected closing force | +0.018122 N at 6.5 mm travel (resisting seal ⇒ positive) |
| CSV vs ODB | `history.csv` equals the extracted history exactly for `panel_U2_mm`, `panel_RF2_N` and `closing_force_N` at the final sample |

Interpretation:

- This is a **door-only** closing case on the real drawing. The body profile is imported, reviewed and
  reported as excluded; it is not meshed and it does not move. At the time of this session body
  seating followed by door closing (two panels, two steps) was not implemented; the milestone
  delivery below adds and exercises that template, so this bullet is the historical door-only record,
  not a current limitation.
- The material card is the illustrative hyperfoam card carried by the repository; it is not a measured
  compound. The force value is therefore an execution result, not a correlation result.
- No engineering tolerance has been agreed, so the closing force is recorded, not judged.

### Mesh-fidelity correction on the private drawing (release candidate)

The first private-drawing mesh did not satisfy the boundary tolerance. Measured against the analytic
curves rather than the display tessellation:

| Group | First mesh | Refined mesh | Limit |
|---|---|---|---|
| Outer WS (spline CD) | 0.30747 mm | 0.01549 mm | 0.02 mm |
| Cavity (spline 11D) | 0.11288 mm | 0.01974 mm | 0.02 mm |
| Door (spline 120) | 0.01423 mm | 0.01423 mm | 0.02 mm |
| Fit points beyond 0.02 mm | 10 of 21 (worst 0.29415 mm) | 0 of 21 (worst 0.01071 mm) | 0 |

Two causes were found and fixed: the boundary polyline of a closed spline was compared without its
closing segment, and the global `MeshSizeMin` floor blocked curvature refinement below 0.25 mm on a
sub-millimetre hook. Meshing now refines from curvature and re-measures until every boundary group is
inside 0.02 mm, or raises a diagnostic naming the measured deviation.

Refined licensed run (same drawing, same fixture, door travel ?6.5 mm, one CPU):

| Item | Value |
|---|---|
| Run | `d0d409c2-6fc9-4e69-95a1-c75069075d68` |
| Solver / extraction | `Succeeded` / `Succeeded`, `THE ANALYSIS HAS COMPLETED SUCCESSFULLY`, 90 increments |
| Frames | 66; worst fixed-node \|U\| 1.811e-38 mm; all 15 labels present in every frame |
| Travel | 6.5 mm of 6.5 mm prescribed; clearance 5.66497 mm; first contact at 5.70 mm |
| Final `RF2` / projected closing force | ?0.016966 N / +0.016966 N |
| Previous coarse-mesh value | ?0.018122 N (a 6.4 % difference from the mesh change; both are comparison values, not a target) |
| CSV vs ODB | last row equals the extracted sample for `panel_U2_mm` and `panel_RF2_N` |
| Solver warnings | 3 ? "THE SOLUTION APPEARS TO BE DIVERGING" and 3 ? negative-eigenvalue warnings ? **needing engineering review**, not an expected output limitation |
| Expected limitations | Body profile excluded; hyperfoam card is illustrative |

## Drawing-curve evidence (synthetic, no license needed)

`tests/test_spline.py` measures the imported curve rather than the control values:

| Check | Measurement |
|---|---|
| S-curve regression (brief-specified) | Clamped cubic Bézier `(0,0),(1,1),(2,−1),(3,0)`: the midpoint lies on the endpoint chord, `y(0.25) = 0.28125`, a single chord is 0.2887 away, and the adaptive tessellation reaches 0.0127 ≤ 0.02 mm |
| Display/approximation promise | Adaptive tessellation deviation from the true curve ≤ the declared `tolerance` (0.02 mm), measured by sampling the curve at 257 parameters and projecting onto the polyline |
| Exact meshing path | For an open, clamped B-spline boundary at 1.0 mm global size, every boundary mesh node is within **0.012 mm** of the true curve; a straight chord between its endpoints would be **0.577 mm** away |
| Approximation path | A closed spline region (descriptor unavailable to OCC) meshes through its sampled chain; every boundary mesh node stays within the declared tolerance |
| DXF round trip | Control points, degree, knots and the source handle survive import; the spline's ends snap onto the adjoining line's vertices so the contour closes |
| Fit-point splines | An entity that stores only fit points is rebuilt with the AutoCAD-compatible cubic and passes through every fit point (test tolerance 0.05 mm) |
| Mesh identity | Renaming the edge keeps the mesh compatibility digest; changing the spline (including its tolerance) changes it, so the mesh is re-reviewed |
| API → worker path | An uploaded spline DXF goes through `/api/projects/{id}/drawing` → role assignment → `/api/meshes` → `PUT /api/meshes/{id}/fixture` → `/api/decks`, and the produced `analysis.inp` contains `WSFIX` with the saved labels |

The DWG that this increment was asked to reproduce could not be converted (see Remaining blockers), so
no claim is made about how that specific drawing stores its curves.

## Benchmark procedure (to be executed by the responsible engineer)

1. Obtain written authorization and a configured launcher (`SIMPLIFY_ABAQUS_LAUNCHER` or
   `ABAQUS_QOL_LAUNCHER`).
2. Save a revision and record its ID, the INP SHA-256 shown in Run diagnostics, the material card
   versions and the mesh metrics from the review step.
3. Submit one `ABAQUS` run. Confirm Run diagnostics shows `Succeeded` for both solver and extraction.
4. Compare, against a trusted reference from the same geometry and material:
   - contact onset travel,
   - projected closing force at matching travel,
   - raw `RF1`/`RF2` where a directional check is needed,
   - contact pressure where available.
5. Repeat at two further element sizes and report the change in peak force and contact onset. Record
   the chosen mesh as converged only if the change is inside the approved tolerance.
6. Repeat with half and double the step duration to expose rate sensitivity.
7. Agree and record numerical tolerances **before** comparing. Tolerances must come from the responsible
   engineer, not from the tool.
8. Record the reviewer's approval in the release record.

The harness must not substitute synthetic DEMO output for any of these steps.

## Retained licensed replay — 2026-11-22 (no solver launch)

The retained licensed run `989fec4a-98fa-4a61-999a-e16ec886ac68` was copied to an isolated data
directory and replayed through the built application on a separate loopback port. No solver process
was started, no license was checked out, and the retained directory was not modified.

| Observation | Value |
|---|---|
| Frames | 66 (slider 0–65) |
| Camera | Panned and zoomed, then stepped through every frame; the grid size and position were identical at the end |
| Final frame | 1.300 s |
| Closing travel (displayed) | 6.5 mm |
| Signed `RF2` | −0.0169664863 N |
| Projected closing force | +0.0169664863 N |
| `history.csv` vs `results.json` | Last row agrees: time 1.2999999523 s, `panel_U2` −6.5 mm, `panel_RF2` −0.0169664863 N, closing travel 6.5 mm, projected force 0.0169664863 N |
| Display metadata | The older result had no recorded block; the first request derived bounds/ranges server-side and cached them. Magnitude 6.5 mm, `U1` 0.4226605 mm, `U2` 6.5 mm. Original artifacts unchanged. |
| Page errors | None |

This is replay of retained licensed evidence. It confirms that the displayed history matches the
recorded artifacts; it does not establish physical correlation, contact accuracy or mesh convergence.

## Remaining blockers

| Area | Blocker |
|---|---|
| DWG conversion | **Resolved for reading.** The original `examples/hollow-section_2.dwg` (AutoCAD 2018, `AC1032`, SHA-256 `8592c3c2…aac771`) is read natively by ACadSharp 3.8.35 (MIT); no ODA converter, DXF intermediate or CAD automation takes part. Reading is proven for this drawing and for the entity types it contains (`LINE`, `LWPOLYLINE` with bulges, `SPLINE` with fit points). Other DWG versions are accepted by the reader but were not exercised. |
| Licensed execution breadth | Door-only closing is executed, including on the original drawing. Two-step body-then-door deck preparation is implemented for both above and below body mounts, but **no licensed two-step ODB has been produced or extracted**, so no two-panel trajectory, contact or force result is evidenced. |
| Friction assignment | One global coefficient; per-pair overrides are not implemented. |
| Drawing role review | Roles are assigned per connected component after import; an in-viewport chain review with per-chain WS/Door/Body confirmation is not implemented. |
| Fixture history view | **Resolved 2026-11-22.** A submitted setup now resolves the mesh job recorded by its deck and verifies the digest chain before drawing archived labels. An unverifiable archive reports why; a newer mesh is never substituted. |
| Physical correlation | No trusted reference curve and no agreed engineering tolerance exist. |
| Mesh/time convergence | Not studied; two mesh sizes were exercised only as an invalidation test, not as a convergence study. |

## Limitations that remain after this phase

- No engineering benchmark comparison has been executed; no tolerance has been agreed.
- The historical DEMO curve is illustrative only and its coefficients are not measured material parameters. Its
  sign convention matches the measured solver convention (`RF2 < 0` while resisting), which is
  regression-tested. New submissions are Abaqus-only.
- Mesh metrics shown in the review step are measured from the produced mesh (node/element counts,
  shortest and longest element edge, max/min edge ratio per element, per-region counts). Inverted and
  degenerate elements are rejected during generation, so their count is always zero by construction.
- Contact onset is not predicted a priori; it must be read from a solved result.
- Legacy results produced before this phase have history rows without `u1/u2/rf1/rf2`. They remain
  viewable and exportable with their original U2/RF2 meaning; the chart states that the projected door
  response is unavailable for them.

## Release-safety pass — 2026-11-22

No solver process was launched in this pass or in Phases 0, 2 and 3, and no Abaqus license was
consumed. The retained licensed
runs (`989fec4a-98fa-4a61-999a-e16ec886ac68`, `54b7be8c-d260-4a65-adcf-0205263032f3`,
`39f696ee-c757-44ba-bb42-9e8f9671bfe6`) and their ODBs, decks, meshes and history files were not
modified or re-extracted. The pass changed browser release serving, HTTP request validation, readiness
reporting and UI state handling; it did not change the INP writer, solver invocation, extraction code
or any physical assumption.

Where this record cites the door-only result (contact at about 5.70 mm, projected +0.016966 N, signed
`RF2` −0.0169664863 N), that evidence comes from the earlier licensed run and remains a regression
replay anchor for that artifact, not an acceptance threshold for another model. A new licensed solve
would be required to claim contact or force accuracy on a different geometry, material or fixture.

Backup/restore drill for this pass: **executed on isolated data**. A retained revision with a completed
mesh (19 fixed nodes, fixture hash `97eab31a…`), a completed deck (input hash `a8e66b22…`) and its
`analysis.inp` were created in an isolated data root, the API was stopped, the whole directory was
copied, the original moved aside and the copy restored. After restart the project, revision, deck job,
fixture hash and downloaded INP were re-read: the INP SHA-256 matched exactly and the `WSFIX` block was
present. The `instance.json` left by the stopped process was recognised as stale and taken over by the
new PID. Low-disk and interrupted-write fault injection were **not** repeated in this pass.

### Phase 4 two-step template — 2026-11-22

Status by category, kept separate:

1. **Code implemented:** yes — model mode, body motion, body R2D2 meshing, two-step INP with
   propagated BCs, two-reference metadata, per-step history projection and a results step selector.
2. **Automated tests passed:** yes — 8 Python tests (INP structure, step order, BC values, rigid
   bodies, history requests, metadata, legacy regression, mesh-identity sensitivity, validation,
   projection) and 1 browser test (mode UI/missing-body rejection).
3. **Real solver executed:** **NO.**
4. **Result extraction succeeded:** **NO** for a two-step ODB (the extractor code path exists but has
   not been run against licensed output).
5. **Sensitivity/correlation qualified:** **NO.**

**Gate 4B is BLOCKED** pending an authorized Abaqus/Standard 2024 run of the two-step template on a
trusted geometry, with retained INP/ODB evidence, verification that step 1 moves only the body and
step 2 only the door, seal deformation/contact carry-over, correct force/displacement signs and units,
and no rigid-body or overconstraint artefacts. No synthetic playback is accepted for this gate.

### Phase 5 live diagnostics — 2026-11-22

Status by category:

1. **Code implemented:** yes — simulated-time progress card, per-step states, separate solver and
   extraction status, license-wait, stale-heartbeat, extraction-failure and unknown-step handling,
   with no ETA.
2. **Automated tests passed:** yes — 4 browser tests with mocked job/revision state covering both
   steps, 99 vs 100, queued 0%, license wait, unknown step, stale heartbeat and failed extraction.
3. **Real solver executed:** no new licensed solve; the existing retained runs were not modified.
4. **Result extraction succeeded:** unchanged; no extraction was run this phase.
5. **Sensitivity/correlation qualified:** no.

### Panel placement, contact orientation and motion projection - 2026-11-22

Status by category, kept separate:

1. **Code implemented:** yes - role-aware clearance for a profile above **or** below the seal,
   geometric contact-side detection, per-profile R2D2 orientation, per-motion projection direction,
   separate viewport instances and Motion/Review diagnostics.
2. **Automated tests passed:** yes - `tests/test_two_step.py` (24 tests: A-M scenarios, the reported
   user arrangement, readiness exposure and penetration blocker), `apps/web/tests/assembly.spec.ts`
   (scene instances/offsets and localized Motion/Review diagnostics), the existing renderer,
   playback, picking and review browser tests, and the full Python suite.
3. **Real solver executed:** **NO.** No licensed run was started, no license was consumed, and no
   retained ODB, INP, mesh or history file was modified.
4. **Result extraction succeeded:** **NO** for a two-step ODB. The extractor now selects the
   reference that owns each step and projects it along that step's own direction, but that path was
   not run against licensed output in this pass.
5. **Sensitivity/correlation qualified:** **NO.**

The reported arrangement - door above the seal at -5.5 mm over 1.3 s, body below the seal at
+5 mm over 1.0 s, both initial offsets 0 mm - now prepares a deck containing the `WS`, `PANEL` and
`BODY` parts, the `PANEL_RP` and `BODY_RP` references, `Body seating` then `Closing`, the declared
initial placements and displacement BCs, and one rigid contact surface per part whose SPOS side
faces the seal. That is deck-preparation evidence, not solver evidence.

What the geometric checks actually establish:

- **Clearance.** The minimum of the piecewise-linear difference between the FE seal boundary and the
  FE rigid profile over their shared X range, evaluated exactly at every breakpoint (including
  sloped, curved and vertical segments). The reported value is positive for both mounts; the
  separation convention is not an absolute value, because a profile on the wrong side of the seal
  keeps a negative separation and is rejected as initial penetration.
- **Normals.** Recomputed as `(-dy, dx)/|...|` from the connectivity written into each part, not from
  the presence of `SPOS`. Every door segment normal has a negative Y component and every
  below-mounted body segment normal a positive one, i.e. toward the seal under the Abaqus local-2
  (SPOS) convention. The above-seal orientation is the one used by the retained licensed door-only
  runs, which did reach contact (first contact at 5.70 mm travel, final `RF2` -0.016966 N); the body
  orientation mirrors that executed convention. Neither is a new contact-pressure result.
- **Projection.** `align_histories` is checked as an exact arithmetic identity: raw `u1/u2/rf1/rf2`
  stay signed, while `displacement` and `force` are projected onto the step's own direction
  (door `[0,-1]`, bottom body `[0,+1]`). No raw evidence is rewritten.

**Gate 7 remains BLOCKED.** A licensed Abaqus/Standard 2024 run of this exact arrangement is still
required to show that step 1 moves only the body, step 2 only the door, the seal contact carries
over, the attained positions match the deck, the reaction signs are physically consistent, and no
rigid-body or overconstraint artefact appears. Until then the deck preparation is supported and the
solver physics are not claimed.

Supported geometry limitations of this increment:

- The door closes from above; its travel is negative by schema. A bottom-mounted profile must use
  the moving-body role, whose travel sign is free.
- Motion is a single vertical translation along Y. Oblique X/Y motion, a profile that straddles the
  seal boundary at the assembled position, and an ambiguous contact side are rejected explicitly.
- Clearance is measured along Y over the shared X range, not as a minimum normal distance to an
  arbitrary surface.
- More than two moving rigid profiles and simultaneous motion are not supported.
- A moving-body component can be introduced from a native DWG (which allows open contours) or a
  model that already carries one. The DXF reader still rejects open non-PANEL contours and merges
  multiple open PANEL contours into one component, so a DXF-only two-panel drawing cannot yet
  declare a separate body profile.

## Milestone delivery — import units, defaults, zero travel, stress viewer and licensed two-panel runs

Date: 2026-11-23 (work started 2026-11-22). Baseline `5104b99`. Isolated data roots and ports were
used throughout; the engineer's live instance (8765) and its database, drawings and retained runs
were not restarted or modified.

### What was executed

| Area | Status | Evidence |
|---|---|---|
| Import unit policy: declared mm, unitless-as-mm, missing header, inches rejection | PASS | `tests/test_units.py`; browser `apps/web/tests/import-units.spec.ts` |
| Import without the mm checkbox, first click opens the picker, cancel/corrupt/two models | PASS | `import-units.spec.ts`, `isolation.spec.ts` |
| New-model defaults 0.5 mm / 1.0 s; version-1 payloads keep 1.0 mm / 1.3 s | PASS | `tests/test_defaults.py`, API creation/duplication |
| Rubber quadrilateral reduced-integration policy and CPS4 rejection | PASS | `tests/test_abaqus.py::test_rubber_quadrilateral_is_rejected_as_full_integration`; Mesh UI policy and element legend |
| Solid hyperelastic rubber (compressible neo-Hookean C10/D1) | PASS | `tests/test_abaqus.py`, `tests/test_material_library.py`, browser `materials.spec.ts`; licensed run `a8f47acc-dd15-42df-8f61-a0feed14adb9` |
| Zero travel as a true hold (four combinations + door-only) | PASS | `tests/test_two_step.py`; browser `apps/web/tests/zero-travel.spec.ts` (0/−5.5 and 0/0) |
| Draft validation never blanks the last geometry | PASS | `zero-travel.spec.ts`; display no longer clears on a draft 422 |
| Assembled-offset placement, intersection vs ambiguous side, no X overlap | PASS | `tests/test_two_step.py` geometric tests |
| Missing raw components preserved (null, empty CSV cell); measured zero numeric | PASS | `tests/test_results_fields.py` |
| Canonical step identity incl. Abaqus space-stripped names | PASS | re-extracted licensed ODBs; `test_results_fields.py` |
| Stress-default Results view, cell colouring and max-IP policy | PASS | browser `results-retained.spec.ts` on retained licensed `39f696ee…` |
| White Results canvas, fixed 0–0.5 MPa limits, saturation, range editing | PASS | `results-retained.spec.ts`, screenshots under `.local/milestone/` |
| Edges/node markers independent toggles, deformation scale | PASS | `results-retained.spec.ts` |
| Licensed two-panel body+door and held-body+door execution | PASS (execution) | runs below |
| Viewer/extractor Mises vs ODB | PASS (extraction agreement) | element 217 IP1 values below |
| Physical correlation | BLOCKED | no independent reference data or agreed tolerance |
| Mesh-artifact recovery for missing/corrupt active mesh | PASS | `test_release_and_compatibility.py::test_missing_or_corrupt_active_mesh_names_the_recovery`; readiness `mesh.artifact_missing/corrupt`, deck refusal, historical deck readable |
| Offset-profile picking in a real browser | PASS | browser `offset-picking.spec.ts`: door/body at +0.5/−1.0 mm, zoom and middle-button pan |
| Two-step result replay in the Results UI | PASS | browser `two-step-results.spec.ts` on a re-extracted licensed result: opens on Closing, switches to Body seating, canonical CSV step |

### Licensed execution record — two-panel synthetic, 2026-11-23

Environment: Abaqus/Standard 2024 (`C:\SIMULIA\Commands\abq2024.bat`), one CPU, isolated
`SEAL_DATA`, synthetic `Two-panel seating section` (coarse 1.5 mm acceptance mesh), `Body seating`
(1.0 s) then `Closing` (1.3 s). Run through the normal API → worker → solver → read-only extractor
path. ODBs were inspected read-only with `abaqus python`.

| Case | Run | Body step | Closing step | Fixed WS nodes | Final max CPRESS | Max Mises (ODB) |
|---|---|---|---|---|---|---|
| moving body 5 mm gap, door −5.5 | `eca0c88e-8196-48cc-964a-971f2f8c24e3` | BODY U2 0→5.0, RF2 0.0; PANEL 0→0 | BODY held 5.0→5.0, RF2 ≈0; PANEL 0→−5.5, RF2 −0.17537114024162292 | 13 labels, max \|U\| 9.15e-38 mm | 0.05185 MPa | 0.162458926 MPa (WS-1 el. 217 IP 1) |
| held body, door −5.5 | `89fab9df-23fd-481c-a8d5-bbcb934f0354` | BODY 0→0, RF2 0; PANEL 0→0 | BODY 0→0, RF2 0; PANEL 0→−5.5, RF2 −0.17537090182304382 | 13 labels, max \|U\| 9.15e-38 mm | 0.05185 MPa | 0.162471995 MPa (WS-1 el. 217 IP 1) |

| Case | Mesh digest | Deck SHA-256 | Solver / extraction | Frames |
|---|---|---|---|---|
| moving body 5 mm gap | `51ef1a65fa5b7701156f9ce6c93b4bd2411fd63b0c6b490f6e10b19d929b0c15` | `b5b0413517ac770645d88d68732428008595ccd495263bee93992489c9ff4bf1` | Succeeded / Succeeded | 117 |
| held body | `487df47458048a8b9ded0689a855b8c9c473b8c0a657406c9f9617cc32619104` | `c75f09b0735ac36b02570257cfde6a177f67500c9bc7d76cddf5f13595856dd5` | Succeeded / Succeeded | 117 |

Checks actually made:

- **Prescribed and attained motion.** Both reference points were read directly from the ODB in
  both steps. The commanded body/door travel is attained; the non-moving reference stays fixed.
- **Step-boundary continuity.** The body's Closing-step first U2 equals its Body-seating last U2;
  the door's Closing-step first U2 is 0.
- **Fixed nodes.** The 13 reviewed `WS-1` labels move by at most ~1e-37 mm over every frame.
- **Projection and CSV.** `history.csv` final door row equals the ODB RP: U2 −5.5,
  RF2 −0.17537114024162292 / −0.17537090182304382, projected force +0.17537…; body step rows carry
  U2 5.0 / 0.0 with `step_id` `bodyseating`.
- **Mises agreement.** The extractor's `Mises` field for WS-1 element 217 integration point 1
  equals the ODB invariant to the printed precision (0.162458926 vs 0.16245892643928528;
  0.162471995 vs 0.16247199475765228). The viewer colours an element by its maximum
  integration-point Mises and the Gate F browser test verifies the displayed probe value against
  the extracted frame.
- **Solver warnings.** Both analyses completed successfully but emitted divergence/cut-back
  warnings and "3 unconnected regions" (the two rigid instances and the seal are separate
  instances until contact). The 5 mm-gap body step also reports zero force before contact. These
  warnings require engineering review; a converged solve is not a physical validation.
- **Sensitivity, not a target.** An earlier moving-body run with the synthetic body drawn only
  1 mm below the seal and commanded +5 mm (`4279bf92-e9e6-4f4f-a011-a02fbfe60ef8`) over-compressed
  the foot: BODY RF2 1975.7 N and CPRESS 109.76 MPa. It is retained as a high-compression
  sensitivity case and is **not** presented as a representative seating result.

### Licensed neo-Hookean solid-rubber verification

The same API → worker → solver → extractor path was used for a door-only synthetic section whose
bulb is assigned a compressible neo-Hookean card (C10 = 0.5 MPa, D1 = 0.01 MPa⁻¹). The deck contains
`*Hyperelastic, neo Hooke` followed by `0.5, 0.01`; this is a deliberately named synthetic card, not
a material qualification.

| Run | Mesh digest | Deck SHA-256 | Solver / extraction | Result |
|---|---|---|---|---|
| `a8f47acc-dd15-42df-8f61-a0feed14adb9` | `3869f07dfd81e4ea8a26e37cb0c0a5737b6bb752f42914d1e849ea7a2aa5bfd3` | `cf4017b226c3523d17bf7920dca332256074fb9add9c2c4668aa6cd63437bf84` | Succeeded / Succeeded | Closing 51 frames; PANEL U2 0→−5.5, RF2 −0.3982129693031311; 13 fixed nodes max \|U\| 8.41e-37 mm; CPRESS 0.116296 MPa; max Mises 0.367282778 MPa (WS-1 el. 199 IP 1) |

The analysis ended with "THE ANALYSIS HAS BEEN COMPLETED" and **0 ERROR MESSAGES**. It emitted
divergence/cut-back warnings and "2 unconnected regions", which remain engineering-review items.
The material library keeps C10/D1 as versioned values (v1/v2 tested), and a linear-elastic card is
never relabelled.

### Two-step result replay

A re-extracted copy of the held-body licensed run (source `89fab9df-23fd-481c-a8d5-bbcb934f0354`)
was served on an isolated instance as completed run `62ce070f-5803-44ac-a14b-4488d574b09f`. The
browser spec opens it on the **Closing** frame (t = 1.0 s), shows both canonical step options, switches
the curve/CSV to **Body seating** (`step_id=bodyseating`) while retaining the displayed frame and
field/probe policy, then returns to **Closing** (`step_id=closing`) and reaches 5.5 mm. This is a
replay of extracted evidence, not a new solve.

### Final regression

pytest **230 passed, 1 opt-in skipped**; Playwright **71 passed, 1 opt-in skipped** (the retained
8891 replay was not running for the final suite, so it skipped by design; the two-step 8892 replay
ran and passed); `test:i18n` **700 keys**; encoding **41 files**; `typecheck`; production build
**`50f7b3465baf`**. No solver is used by the automated suites.

### Separate conclusions

These are intentionally separate; none implies the next one.

| Conclusion | Outcome | Basis |
|---|---|---|
| Workflow readiness | **PASS for the stated gates** | Import/units, defaults, zero holds, placement, mesh recovery, results controls and step identity are automated and pass; Gates A–F/H above. |
| Successful solver execution | **PASS for the three synthetic acceptance cases** | `eca0c88e…`, `89fab9df…` and `a8f47acc…` each completed solver and extraction; ODB read-only inspection. Not a statement about arbitrary geometry or production decks. |
| Viewer agreement with the ODB | **PASS for the extracted fields tested** | Extractor Mises equals the ODB invariant to ~1e-9 MPa; the browser probe equals the extracted max-IP value; RP histories/CSV equal the ODB; two-step replay preserves canonical step identity. |
| Physical correlation | **BLOCKED** | No independent reference measurement, boundary condition set or agreed tolerance. Convergence alone, and a completed solve, do not establish it. |

### Remaining blockers

| Area | Status |
|---|---|
| Physical correlation | No independent reference and no agreed tolerance. |
| Convergence/rate sensitivity | Not studied; the synthetic cases emit divergence cut-backs and zero-force warnings before contact. |

## Abaqus/CAE material-library card verification — 2026-11-24 (no solver launch)

**Scope.** One Abaqus/CAE 2024 noGUI session (`C:\SIMULIA\Commands\abq2024.bat`,
license token consumed) was used to read the supplied library's material data
through CAE's own kernel. No analysis was submitted and no ODB or deck was
created.

**Input.** `I:\GithubProjects\AbaqusLibrary\HK_matlib.lib`, 79,592 bytes, SHA-256
`7ab001b64d3a35fe6d40bdc9c3feb253b74b4e2480e8615e34be635084dbbca6`. It is a
legacy protocol-0 pickle: 28 records (27 materials, 1 container). The
application reader never executes it; it interprets data opcodes only and
rejects `GLOBAL`/`REDUCE`/`OBJ`/`BUILD`/`INST`.

**Method.** The application parser extracted each card's `Data` string (Japanese
values decoded to UTF-8). A CAE noGUI script called
`matG_MatLibKernel.createMaterialFromDataString(model, name, '6-12', data)` for
all 27 cards, then read back density, elastic table and type from
`mdb.models['Model-1']`.

**Result.** 27 of 27 cards were created without error. Reproduced values:

| Card | Density | Elastic table | Type |
|---|---|---|---|
| PA6 | `1.13e-09` | `[[2600.0, 0.39]]` | `ISOTROPIC` |
| METAL | `7.65e-09` | `[[206000.0, 0.3]]` | `ISOTROPIC` |

Application eligibility was 2 of 27: only a pure isotropic linear-elastic card
with constant density maps exactly. Hyperfoam (11), hyperelastic (9), plastic
(2), viscoelastic (4), Mullins (2) and thermal-only (1) cards are shown with
precise reasons and are not registered. The exported `.lib` is byte-identical to
the CAE-authored source (same SHA-256), and the export is re-parsed and verified
before the file is published.

**Gap.** The CAE GUI `Material Library Manager` file-open path is not scriptable
in this environment, so the GUI action itself is **not verified**. Card data,
the exported container bytes and the application's decoded metadata are verified.
This is a verification gap, not a claim of physical material validation.

**Separate conclusions.**

| Conclusion | Outcome |
|---|---|
| CAE card-data interoperability | **PASS for the supplied library** (27/27 created, numbers reproduced) |
| CAE GUI library manager round-trip | **NOT VERIFIED** (GUI-only path) |
| Material behaviour validation | **BLOCKED** — no physical test data or agreed tolerance for these cards |
| Licensed solver execution | **NOT RUN** in this pass |

## Portable model/result containers — 2026-11-24 (software evidence)

`.aqmodel` and `.aqresult` are versioned ZIP containers with per-member sizes and
SHA-256. Opening validates kind, version, required members, member hashes,
expansion bound (4 GiB) and safe relative paths before extracting anything.
Writes stage to a temporary sibling, re-read the staged container, then replace
atomically.

Verified in disposable data roots and temporary folders:

| Check | Result |
|---|---|
| Model round-trip after moving the file and using a fresh data root | PASS — setup edges/faces/source preserved; new independent head |
| Save As preserves the original bytes; Save replaces the same pathname | PASS (SHA-256 compared) |
| External edit + Save without overwrite | 409 with `currentSha`; explicit overwrite succeeds |
| Renamed JSON as `.aqmodel` | refused as "not a readable portable container" |
| Worker publishes `.aqresult` after extraction with no browser | PASS — two runs, two distinct collision-safe files |
| Result opened in a fresh installation | PASS — frames, history and index readable; read-only import |
| Truncated / unsupported-version file | refused; the open document is untouched |
| Failed extraction | result file not published |

No solver was launched; these runs used the manufactured test launcher.
