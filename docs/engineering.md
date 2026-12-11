# Engineering and operations

## Holding force and shared material regions

Holding uses 2D plane stress and Abaqus/Standard implicit dynamics with nonlinear geometry. Two fixed retaining walls surround the insertion panel and seal. Insertion applies the reviewed temporary seal fixture; Withdrawal releases that fixture while retaining the deformed state and fixed walls. Panel motion follows the specified in-plane axis, with transverse motion explicitly free or guided. [Geometry and preflight](../packages/engineering/holding.py) · [Deck and metadata](../integrations/abaqus/holding.py)

New holding steps cap their maximum increment at step duration/1000; the initial increment is min(0.0001 s, duration/1000). This reproduced one supplied-case recovery, not a force-accuracy or universal convergence result. The reported holding value is the maximum recorded signed reaction projected along withdrawal, with submitted thickness/reporting-width normalization. It depends on the available history samples; it is not an interpolated continuous peak. Preserve raw reaction components and distinguish display scaling from archived force basis.

Across compression, holding, Welt and OTR, sponge, solid rubber and metal use independently assigned material regions with conforming shared nodes. An enclosed unassigned face remains a cavity; assigning a material fills it. Neither drawing nesting nor the selector infers physical grades. Review every region before mesh generation. Shared-node bonding does not model interface slip or debonding.

The initial corner-angle report identifies elements for review; it is not Abaqus CHECK. Existing bounded geometric recovery is implemented. Proposed thin-feature sizing, contact patches, datacheck orchestration and solver-candidate comparisons remain in the [holding mesh design](holding-mesh-strategy.md). [Measured evidence and limits](engineering-validation.md)

## 3D OTR W/S followability

The workbench implements a straight exterior CAD land as the continuous tape surrogate. The default selection is the nearest horizontal exterior edge spanning X = 0. The section rotates about its virtual origin to align that land with the floor. Its original normal distance to the floor is preserved. The import and mesh stages expose the floor tilt and width, signed wall toe offset, inside wall angle, wall length, supported guide length, baseline bend radius and final tangent angle.

The floor and wall are independent rigid surfaces with separate nodes at the toe. The floor stays fixed in both static steps. A starting distance d and angle θ put the wall at (d sin θ, −d cos θ, 0) relative to its final coordinates. Zero degrees is down in global Y, positive angles point toward +X. Automatic distance starts at zero when the nominal wall clears and otherwise finds a clear start along the specified direction. A specified distance is used exactly. The mesh checks the rolled, straight seal against the finite wall at its starting pose and against the fixed floor over the full initial extrusion. The geometric tolerance is 0.0001 mm.

In Seating, the bonded footprint is held straight while the wall moves back to its nominal toe with frictionless contact active. In Followability, the wall remains there and the supported footprint moves along the baseline. The overhang stays free. The station CSV reports gap to the nominal target wall, including during Seating. Native pressure describes actual contact. The [wall-only solver check](engineering-validation.md#otr-wall-only-seating--4-december-2026) covers this sequence.

The whole material section at Z = 0 receives ZSYMM in both steps. For these solid nodes this fixes U3. Tape nodes retain their prescribed in-plane motion. The end beyond the guide remains free.

The single graph is the change in peak height per original material station, in mm. Project the measured positions onto the current floor normal through the current mounting datum, take the maximum over the section, then subtract the original section maximum along the initial floor normal. During Seating the reference is the straight, rolled seal. During Followability use the station origins and orientations interpolated from the same 40 amplitude intervals as the deck, normalizing the interpolated direction before projection. Beyond the supported length the tangent extends only the measurement datum. A station missing required nodal displacement data plots as a gap. The raw CSV uses the fixed, final panel datum for its supported peak and wall-gap columns.

### Original design (historical rationale)

The design discussion through the original implementation plan below is retained as historical rationale. The current fixed-floor, wall-only seating behavior described above supersedes the earlier joined-panel proposal; the old implementation plan is not an outstanding task list.

The installation uses a straight, stress-free extrusion of the imported XY weatherstrip section, a rigid base panel with a side wall, and a curved installation baseline. The real mounting has clips at discrete stations. The requested first formulation approximates them with a continuous, perfectly bonded footprint. Its engineering outputs are the installed bulb and lip shape, wall contact and lift of the unbonded rubber. Clip forces and lift between clips require a discrete mounting model.

### Profile placement and panel dimensions

- Retain the drawing origin as the virtual mounting datum. It can lie in the recess between the feet. Let the operator pick the exterior CAD edge or edges that represent the bonded lands, and specify a mounting direction with an edge or two datum points. Mesh the original profile with its cavities and material partitions. Derive the bonded node set from the selected CAD edges at every material station.
- In the longitudinal YZ view, start along +Z and bend toward −Y as in the supplied side view. Enter developed length in mm, radius in mm and final tangent angle in degrees. Measure the tangent angle from −Y toward +Z, the OTR equivalent of the Welt convention. A 90° tangent gives a straight installation. Place a mesh station exactly at the arc-to-straight transition.
- In the transverse view, enter the base tilt about the initial +Z axis. Rotate the straight seal about its drawing datum until its chosen mounting direction is parallel to the panel floor. Write that pose into the reference configuration. A datum between two feet needs no material node. A raised mounting land requires an explicit physical stand-off if it is to represent a tape interface.
- Define the wall toe by a signed distance along the tilted floor from the datum. Measure the inside angle from the floor ray pointing into the usable panel toward the wall tip. At 90° the wall is perpendicular to the floor. Include the finite wall length and usable floor width. Sweep this L section in the local baseline frame, with shared geometry at the corner and separately identifiable floor and wall contact faces. The end view shows the measured offset, angle, surface normals and which side faces the lip. The source pictures provide no calibrated dimensions.

### Bond motion and initial interference

At developed station s, let C(s) denote the datum curve, T(s) its unit tangent, a(s) the unit vector across the tilted floor, and n(s) = T(s) × a(s) the floor normal. For a bonded mesh node with datum-relative coordinates (u,v) in the mounting frame, prescribe its installed position as **C(s) + u a(s) + v n(s)**. Preserve each land's offset. Two laterally separated points determine roll about the tangent. Reject a selection with insufficient width or one that would bury a bonded land in the panel. Drive only these footprint nodes. The same degrees of freedom must have a single owner. Use unilateral, finite-sliding contact for the rest of the exterior against the panel and retain seal self-contact where appropriate.

1. **Check the starting pose.** Measure signed clearances to the finite floor and wall against the rolled section and the entire straight extrusion. Report the surface, CAD edge, station, penetration depth and closest points. Distinguish intentional compression of the free lip from a wall cutting through the prescribed footprint. Check the seated footprint and its planned travel against both panel faces, including the corner, to catch impossible setups before submission.
2. **Seat the section.** Keep the straight datum on its initial tangent. Start the complete rigid panel at a common retracted pose that clears the seal. Choose and verify a withdrawal direction that opens both faces, then smoothly return the panel to its nominal pose with contact active. A nominal free-lip interference becomes deformation and preload during this step. Preview the panel travel and first contact. If no clear approach exists, identify the obstruction so the operator can change the approach or the geometry. Large strain-free adjustments would erase some of the intended seating deformation. Review the solver's initial adjustments as part of verification. [Abaqus/Standard contact initialization](https://docs.software.vt.edu/abaqusv2026/English/SIMACAEITNRefMap/simaitn-c-genlcontinitializationstd.htm)
3. **Lay the strip around the bend.** Hold the joined panel at its nominal position and carry the deformed seating state into a second geometrically nonlinear static step. Advance a laydown station q from 0 to L. For m = min(s,q), use C(m) + (s − m) T(m) for the moving datum and the section frame at m for its bonded nodes. The installed part stays on the target and the guided tail extends along the current tangent. The construction starts straight, preserves developed length on the datum and ends with the footprint following the complete arc and tangent. The kinematically guided installation is an approximation to the real clipping sequence.

### Supplied OTR reference

The [native CAD check](engineering-validation.md#otr-ws-native-geometry-confirmation--4-december-2026) establishes three requirements for this case. First, apply the +13.3925° stress-free rotation about the datum before testing for initial interference. The full wall then clears the straight seal by 1.4290 mm. Start directly from this aligned pose with contact enabled when only the measured 0.000033 mm floor mismatch remains within the reviewed initialization tolerance. Use a seating motion for interference that actually remains. Second, store seal length and supported guide length independently. For this part the panel ends at 79.9913 mm along a 100 mm seal. A free overhang is the proposed default for the last 20.0087 mm. A mounting condition on that length needs an explicit guide extension. Third, show the two rounded foot contacts and the raised central land during mounting selection. If the central land represents the tape, preserve its 0.6981 mm stand-off when driving it. The CAD contains no identified tape layer.

### Original implementation and verification plan

1. Add a distinct `otr_followability` model type, stored geometry parameters and CAD mounting selections. Reuse the XY import, material partitions, solid sweep and station spacing. Implement the longitudinal path, transported frame, finite panel surfaces and signed-clearance checks in a common engineering geometry layer. Use those same coordinates for preview and deck generation. Make the section placement and side-view laydown preview the first executable slice.
2. Generate the rigid tool and the two-step Abaqus/Standard deck. Use instance-qualified solid labels and record the selected edges, prescribed footprints, datum convention, contact settings, retraction vector and step identities in result metadata. Choose and record the contact friction assumption. The bonded lands already carry the no-slip installation constraint.
3. Check a straight clearance case, a tilted section with zero nominal wall interference, a deliberately interfering free lip, a curved guide, and an impossible wall/footprint crossing. In a licensed synthetic run compare native ODB coordinates of separated footprint nodes to their targets at every station, check preload continuity across steps, and compare the bulb peak measured along the local panel normal and the free-lip gap/pressure against the extracted results. Repeat with finer wall/solid meshes and smaller installation increments. Production correlation needs the actual profile, material and installed section measurements.

## Welt guide kinematics

With material station s ∈ [0,L], final tangent angle α measured from +X toward −Z, and signed turn β = (90° − α) in radians, the arc consumes a = R |β|. Require L ≥ a. For step fraction f the signed curvature is k = f β/a. For u = min(s,a) and v = s−u, the imposed XZ coordinates are x = (1−cos(ku))/k + v sin(ku) and z = −sin(ku)/k − v cos(ku). The straight limit is (0,−s). The tangent has unit length by construction. The mesh includes the tangency and end stations and subdivides the circular portion to at most five degrees per chord. Users partition the original XY regions and assign their materials before meshing. The cross-section uses the section’s global size and local edge controls. With maximum longitudinal spacing h, the arc and straight parts each get at least ceil(length/h) intervals. The angular cap can add further intervals on the arc. Count-based models retain their original station algorithm. Each guide component has a tabulated displacement amplitude sampled over 40 equal static-step intervals.

Every node of the starting XY face has U3 = 0. Nodes on the connected, exposed Y = 0 base have U2 = 0. The guide drives U1 and U3 along the material line through the drawing origin, with U3 at the origin already supplied by the plane constraint. At each material station the graph shows max(Y + U2) − max(Y) across the nodes of that original XY section, in mm. The station CSV records absolute `peak_y_mm`, vertical span `section_height_mm` and the measured guide relative to its final target. Missing displacements leave a gap in the curve.

While Abaqus is solving, an on-demand read of its native ODB returns the latest readable nodal U frame with its step, increment and total analysis time. The preview computes the change in peak height at each station for Welt and OTR from those same displacements. For compression, it uses the active step’s measured reference-point histories through the frame time, projected on the step motion axis and scaled by the submitted force basis. Final extraction owns the complete field set and exports.

## Model and identity

Pydantic defines the saved setup and API contract. OpenAPI generates TypeScript types for the browser. SQLite stores a project head and append-only revision records. Saves carry a base-revision ID so two editors cannot silently overwrite one another. Run preparation references one specific revision. Submissions reference its successful build, copy its input artifacts, and verify the SHA-256 digest of the deck.

Section coordinates are XYZ in an explicit XY coordinate system. The geometry dimension and formulation have separate fields. Components have engineering roles independent of geometric entity type. A face owns a region's material-card assignment. The canonical setup stores topology, analytic edges, material versions, mounting selection, contact, offsets, travel, extrusion, mesh sizes and output requests. A drawing replacement rebuilds selections. Normal edits can change assignments and settings while preserving the original CAD topology.

The viewport consumes disposable primitives with a display ID, CAD entity ID, component ID and source region. Picking resolves these identities using the active camera and CSS-pixel edge tolerance. Faces and extruded walls retain section membership. Mesh artifacts contain global generation labels, CAD-to-element and CAD-edge-to-ordered-node maps. The input writer maps those to part/instance-qualified sets. Result nodes and elements carry their original instance-qualified labels. Triangulated quad picking resolves to its parent element.

## Import, mesh and analysis scope

- **DXF.** Modelspace LINE, ARC, CIRCLE and closed, zero-width LWPOLYLINE with bulges. Use the XY plane at Z = 0 and positive Z extrusion. Supported declared lengths are converted to mm once. Missing and explicitly unitless headers both use mm and retain distinct provenance. Put the open moving profile on layer `PANEL` or `MOVING_PANEL`. Split section boundaries at every intended junction. The importer checks unsupported entities, intersections, unresolved blocks, nonplanarity, gaps and ambiguous contours. It retains source handles, layers and an input digest. The original upload is stored separately.
- **Regions.** Analytic circular arcs survive import and supply the Gmsh OpenCASCADE model. Fixed angular chord sampling assists planar region construction and display. Nested cells default to unfilled cavities. Explicit assignment can fill one. Shared CAD edges represent bonded interfaces. Complex drawings may require CAD cleanup outside the workbench.
- **Limits.** Each drawing is limited to 8 MiB, 4,096 analytic edges and 512 regions. A conservative estimate limits the requested mesh. Local sizes refine selected edges. Quad recombination permits triangular fallback. Checks cover edge sharing, complete connected material regions, valid connectivity, positive orientation and quad corner Jacobians.
- **Compression.** Each connected deformable seal has its own fixed nodes. Participating rigid doors share their prescribed in-plane closing motion. Optional bodies share a preceding seating motion. It supports plane-stress triangles and quads, R2D2 rigid elements, elastic, uniaxial-test hyperfoam or compressible neo-Hookean material cards, hard general contact with friction, nonlinear geometry and an implicit dynamic ramp. Section thickness and total or thickness-normalized force are explicit. The deck uses pair-specific friction. Physical correlation requires case-specific evidence.
- **Placement.** New setups start at the drawing position. Legacy offsets are applied once. The assembly assessment measures clearance along the prescribed path. Prescribed travel starts at that assembled position. The synthetic history uses the gap to construct its illustrative post-contact response. Actual contact and force require a solve.
- **3D Welt followability.** One connected XY section is swept along −Z with shared nodes across bonded regions and empty cavities. Rubber uses C3D8RH bricks, metal quads sweep to C3D8, and triangular fillers sweep to C3D6H. Static NLGEOM with frictionless exterior self-contact drives the guide. The old extrusion-preview formulation retains its own behavior. [Abaqus solid element library](https://docs.software.vt.edu/abaqusv2025/English/SIMACAEELMRefMap/simaelm-r-3delem.htm)

## Processes and state transitions

React, VTK.js and Plotly run in the browser. FastAPI validates requests and stores revisions. A separate Python worker imports drawings, generates meshes/decks, supervises solver processes and extracts results. The browser polls persisted job state. Reloading a tab or restarting the API leaves the worker and database independent.

The SQLite queue uses WAL, foreign keys and `BEGIN IMMEDIATE` for claims. Submission tokens make retries idempotent. A worker claims solve and extraction stages separately. Each run records its owner, heartbeat, child process identity when available, status, observed increments/time, exits, diagnostics and file manifest. The active worker uses fixed filenames in a UUID directory. Missing input, unrecognized completion evidence and unavailable capabilities surface as failures. [SQLite transactions](https://www.sqlite.org/lang_transaction.html) · [WAL deployment constraints](https://www.sqlite.org/wal.html)

Queued cancellation is transactional. Running cancellation goes to the owning worker, which stops only its tracked child tree. Import and native meshing can finish their current library operation before cancellation takes effect. A worker without a heartbeat for 30 seconds appears as **Unknown / worker disconnected**. A replacement worker claims queued work only. For an unknown job, inspect its logged process identity, directory, Abaqus status and Windows process tree before deciding whether a new submission is appropriate. The original record remains available for diagnosis.

Solver success requires acceptable exit and diagnostic evidence, a Standard completion record, and a nonempty ODB. Extraction publishes a result index after frame files and CSV and validates their presence. A failed extraction retains successful solver state. Retry requeues extraction only.

## Result interchange v1

Each run has a submitted setup, input deck, mesh, mapping/placement metadata and logs. A real solve also owns its ODB. The manifest restricts downloads to known artifacts inside the run directory.

`results.json` stores mode, units, thickness, normalization, instance topology, region IDs, time-indexed frame filenames, variable availability and a panel history. `frame-NNNNN.json` contains instance-qualified nodal U and supported raw field records with position and integration/section-point identity. History interpolation is restricted to the shared sampled time interval of each step. Every history row keeps the raw signed `u1/u2/rf1/rf2` and adds the closing-direction projection (`displacement`, `force`) plus the step name; `closing` records the direction and whether travel is measured from the step start. `history.csv` includes the step, all four raw components, total `RF2` in N and the projected closing values. Missing values remain unavailable. The UI fetches topology once and frame payloads on demand, scales actual displacement by one, and contours the selected nodal U component. A component is coloured by its absolute value while the probe field reports the signed value, so the ramp is never mistaken for a signed field. Variables listed in `unavailable` are shown as unavailable rather than as zero. Display-only sign reversal affects the chart and the exported displayed curve, never the stored artifacts. The Welt index instead carries its guide stations, targets, reference height and native-frame measurements. Its CSV is organized by frame and developed length. The volume topology stays in the result while the renderer draws only exposed solid faces.

## Material cards

The top-level material library owns card edits. Each region assignment pins the selected version in the model. Density, Young's modulus and Poisson's ratio are editable for linear elastic cards; hyperfoam cards expose an editable uniaxial test-data table with row paste and a chart; compressible neo-Hookean cards expose C10 (MPa) and D1 (MPa⁻¹). Card validation runs in the browser before saving and blocks saving on non-finite, non-positive or out-of-range values; engineering advice such as non-monotonic axial strain is reported as a warning only. The server recomputes `version` on save from the actual data difference, so an unchanged card never bumps and historical revisions keep their values. `integrations/abaqus/deck.py` writes material cards only for materials assigned to meshed regions, as `*Elastic`, `*Hyperfoam, N=1, test data input` or `*Hyperelastic, neo Hooke` respectively.

## Mesh-only boundary spans

A dense imported polyline is one CAD edge per chord, so the nominal global size alone cannot remove its
vertices. The mesher therefore builds a temporary boundary representation (`packages.engineering.simplify`)
while the canonical setup, its CAD IDs, its arclength and its selections are untouched. Runs of adjacent
straight chords are simplified with a topology-preserving Douglas-Peucker pass at a 0.005 mm deviation
budget, including across a closed-loop seam. A corner is retained or absorbed by that deviation budget:
a real corner survives, a sub-tolerance dogleg is absorbed and recorded (`meshing.absorbed_doglegs`).
A run is eligible only when it is not a shared material interface, not named by a local size or CAD
selection, and not an arc or native spline. Every candidate span is checked against the whole source
section: a 0.02 mm near-wall guard that distinguishes a connected, smoothly continuing arc of the same
ring (including a fold-back lip) from a real opposing wall by along-ring arc distance, accumulated turn,
travel direction and the connecting path's own deviation; monotonic source projection; ring validity;
per-ring area; and a symmetric source/FE deviation bound. A failing span is split locally and re-checked,
and a run that cannot pass keeps its original chords. The simplified boundary gets a bounded graded size
field, and a densely chorded mounting band is re-meshed at a measured spacing so the reviewed fixture
support count is preserved. The audited Gmsh setting for a simplified boundary is frontal-Delaunay with
blossom recombination (Algorithm 6, recombination 1); unsimplified models keep their historical
settings. The produced mesh records the policy, guard classes, span count, covered edge intervals,
grading and measured deviation, and the policy participates in `mesh_compat` only when at least one span
exists (so models that are not simplified keep their historical digest). Each source edge still owns FE
nodes for the fixture picker through the span interval map; the deck and fidelity checks use the same
map.

## Near-contact decisions on a separated path

A prescribed stroke that stops short has no first contact. The deck and readiness measure the exact closest
pair between the whole moving element (its swept convex hull over the prescribed translation) and the seal
boundary, and use only the elements at the exact minimum as contact-side evidence. A 0.5 mm neighbourhood is
kept for the static call only. When the measured gap is inside the mesher's 0.02 mm boundary budget, the same
gap is re-measured on the canonical source geometry and both values are reported; the stroke and step order
never change. The selected side is shared by readiness, the writer and the viewport marker. Genuinely
opposing sides at the same minimum remain `panel.contact_side_ambiguous`. Contact, touching and initial
penetration keep their existing decisions.

## Mesh review metrics

The review step reports values measured from the produced mesh: node and element counts, counts by element type, per-region element counts, boundary edge segment counts, the shortest and longest element edge, and the worst longest/shortest edge ratio within a single element. Inverted and degenerate elements never appear because the mesher rejects them during generation. No synthetic quality score is displayed.

## Assembly geometry, motion and contact validation

The geometry validation is deliberately split into independent engineering questions. All of them
consume the queued FE mesh; none of them is solver evidence.

| Stage | Question | Implementation | Readiness policy |
|---|---|---|---|
| A — structural validity | Are the seal region, rigid chains, roles, connectivity and required surfaces valid? | `deck._mesh_parts`, `roles`, `mesh` | Blocker |
| B — initial placement | Where is the *assembled* rigid profile relative to undeformed rubber: separated, touching, inside a cavity without material intersection, within tolerance, or penetrating? | `packages.engineering.assembly.classify_placement` | Penetration blocks; cavity/uncertain warn; touching informs |
| C — prescribed motion | Stroke, angle, displacement vector, initial/final/minimum clearance over the complete path, predicted first geometric contact, approach/away/tangential/hold | `assembly.swept_clearance`, `deck._segment_first_contact` | Miss/away/tangential warn; contact informs; geometry never blocks by itself |
| D — contact orientation | Does the emitted R2D2 SPOS side face the rubber? | `deck.orient_toward`, `assembly.element_static_approach` | Unresolvable side blocks |
| E — readiness policy | Which findings block Prepare, warn, or inform? | `services/readiness.py` | Consumes stages A–D; it does not recompute geometry |
| F — Abaqus | Actual deformation, contact onset, pressure and reaction force | generated deck → solver → extractor | Always solver evidence, never a geometric claim |

### Material domain

The exterior FE boundary (`deck.exterior`) is the authoritative rubber boundary. Its closed loops are
assembled in `packages.engineering.assembly.material_domain`: nesting parity decides outer boundaries
and cavities, so a cavity is *not* filled and a reversed CAD traversal cannot flip the material side.
The domain is cached by the complete segment tuple, so two projects or revisions never share a domain
built from different geometry. A material interface shared by two bonded regions is an interior side
in the FE mesh and never enters the exterior set.

Placement is line-versus-material-region geometry, not sampled points. Each linear intersection piece is
probed strictly inside the polygon, which detects a full crossing whose endpoints are outside, a line
ending inside, a fully contained line and a thin lip between sample positions. A boundary-coincident
line is touching, not penetrating. A rigid profile entirely inside a cavity is reported as `cavity`,
not as material penetration. Penetration is reported as intersecting length, affected element count,
witness coordinates and the deepest measured interior distance; a vertical overclosure is never
relabelled as a general penetration depth.

### Arbitrary-direction motion

Schema 4 stores a nonnegative stroke and an in-plane angle (`0° = +X`, `90° = +Y`, `-90° = -Y`,
`180° = -X`). The displacement is always `stroke × (cos θ, sin θ)` from `motion.py`; the writer,
readiness, viewport preview and result metadata consume the same function. No X overlap, no Y overlap,
a panel beside the seal, or a movement that is intentional but does not approach the seal are reported
states, not vertical-position errors. The minimum clearance is the exact distance between the swept
region (parallelograms, or a line region for a parallel translation) and the material boundary, so a
closest approach in the middle of the path is found. The first geometric contact remains the exact
per-segment sweep solve; closest-approach sampling is not used for orientation or contact onset.

A hold is an effective stroke of zero, not a zero Y component. A horizontal 10 mm movement is moving.

### Stationary panels and zero clearance

At exact contact the nearest-point vector has zero length. The contact side is then decided from the
side of the element's own line that contains rubber material, using bounded local probes; a corner or
endpoint-only contact uses local boundary normals that are perpendicular to the panel. Material on
opposing sides of an element stays a genuine ambiguity and blocks deck generation. A stationary body
that touches the seal is valid: it has zero displacement, a resolved SPOS side, and no claimed contact
pressure before solving.

### Contact orientation

Only a whole connected R2D2 chain is reversed; element and node identities are preserved, no element is
duplicated and no contact pair is removed. The orientation is decided at each element's exact first
contact on the assembled profile (offset applied) and re-verified on the reversed connectivity. Curved
panels may have different local normals; that is compatible as long as the chain faces the rubber
consistently. Genuinely opposing evidence is a typed blocker (`panel.contact_side_ambiguous`) shared by
readiness and the writer. `scripts/acceptance_dwg.rigid_spos_checks` independently parses the emitted
part nodes, R2D2 connectivity and instance translation and recomputes the SPOS normals.

### Sequential body-then-door prediction

Step 1 moves the body and holds the door; Step 2 holds the attained body displacement and moves the
door. That sequence is unchanged. Initial time-zero geometry is known and is checked for both panels.
The seal shape at the start of Step 2 is unknown until solved, so the door's prediction is explicitly
labelled `undeformed_reference_conditional`: a miss against the undeformed seal is a provisional
warning, never a claim that the door cannot contact the deformed seal. Rubber deformation is never
estimated by translating the seal by the body stroke.

### Numerical tolerance policy

All tolerances are absolute model millimetres and do not scale with global coordinates, so translation
cannot change a classification.

| Constant | Value | Meaning |
|---|---|---|
| `COINCIDENCE_TOLERANCE_MM` | 1e-7 | floating-point/CAD/FE coincidence; the historical clearance tolerance |
| `CONTACT_UNCERTAINTY_MM` | 1e-5 | near-tolerance band reported as uncertain |
| `MESH_BOUNDARY_TOLERANCE_MM` | 0.02 | mesher's analytic-boundary bound; approximation information, never a penetration mask |
| `PROBE_*` | 1e-7 … 1e-3 | bounded local material-probe step, independent of model size |

A mesh refinement or a larger global tolerance cannot make a measured penetration disappear.

### Readiness taxonomy

Blockers: confirmed initial material penetration, unresolvable seal-facing side, invalid/unsupported
geometry, unreadable mesh, invalid roles or motion input, and the existing artifact/ownership limits.
Warnings: path does not reach the undeformed seal, movement away, tangential movement, cavity placement,
within-tolerance placement, conditional door prediction. Information: stationary panel, initial
touching, predicted first contact, retained legacy placement offset. Door and body findings are
independent: one role's failure does not hide the other's measurement. Placement-only changes
recalculate readiness and invalidate a prepared deck without regenerating the mesh.

### Legacy compatibility

Schema 1–3 revisions keep their signed-Y motion, vertical clearance, single legacy contact coefficient
and reporting-width basis. The deck writer and readiness resolve legacy motion with the historical
policy; a converted project preserves its assembled geometry, displacement, materials, contact and
fixture data and becomes a new revision through the normal mechanism. Nonzero retained offsets are
applied once per panel, never shared between door and body, and reported as retained legacy placement.

## Local storage and distribution

The product is displayed as **Abaqus QOL**. The on-disk directory intentionally keeps its previous
name, `%LOCALAPPDATA%\SimplifyAbaqus`, so an upgrade opens existing projects instead of creating an
empty database beside them. `SEAL_DATA` (legacy) takes precedence over the `ABAQUS_QOL_DATA` alias;
`SIMPLIFY_ABAQUS_LAUNCHER` takes precedence over `ABAQUS_QOL_LAUNCHER`; `SEAL_ODA` takes precedence
over `ABAQUS_QOL_ODA`. The rules are pinned by `tests/test_configuration.py`.

Store confidential fixtures under the ignored `fixtures/private/` or outside the checkout. Local
drawings, database and jobs live under the data directory. Back up the entire data directory with
services stopped. Large ODBs and job artifacts require disk-space planning.

The pilot trusts the Windows user and binds to loopback. Shared deployment requires authenticated project/artifact access, transport security, service-account isolation, resource/disk quotas, retention/backups, managed job supervision and license-aware scheduling. Keep SQLite on one host's local storage.

The Gmsh distribution is GPL-licensed and the authors offer commercial licensing. Review the chosen distribution and linking model before shipping the application. Native DWG reading uses the packaged ACadSharp helper and does **not** require ODA File Converter; ODA is only an optional vendor tool for other conversion workflows, so verify installation, unattended-use and redistribution rights if you choose to use it. Abaqus requires a separately licensed installation and solver entitlements. This repository includes synthetic public engineering data. [Gmsh licensing](https://gmsh.info/#Licensing) · [ODA File Converter](https://www.opendesign.com/guestfiles/oda_file_converter)

## Verification record

Use the [implementation report](implementation-report.md) for release-specific regression results and the [engineering validation record](engineering-validation.md) for licensed cases, measurement locations and limits.

## Tested environment

| Component | Version |
|---|---|
| Windows application Python | 3.11.9 |
| Abaqus 2024 bundled Python | 3.10.5 |
| Node.js / npm | 24.16.0 / 11.13.0 |
| FastAPI / Pydantic / Uvicorn | 0.116.1 / 2.11.7 / 0.35.0 |
| Gmsh / ezdxf / Shapely / NumPy | 4.14.1 / 1.4.2 / 2.1.2 / 2.2.6 |
| React / TypeScript / Vite | 19.1.1 / 5.8.3 / 6.4.1 |
| VTK.js / Plotly.js basic | 34.15.4 / 3.1.0 |
| Playwright / Edge | 1.55.0 / 157.0.4341.60 |

In an earlier 1 mm mesh-size test, the built-in example produced 165 CPS4R elements and 24 R2D2 segments in the tested environment. The separate DXF fixture includes a circular cavity and multiple material regions. No confidential decks were present in the checkout or accessible at their supplied network paths on this PC. An ODB created for testing verified extraction, including overlapping labels across two instances, mismatched history sampling, raw integration-point stress and unchanged ODB checksum. That early environment check used no reference force curve or licensed solve; the later authorized synthetic Abaqus 2024 acceptance runs are recorded separately in the [engineering validation record](engineering-validation.md).

The underlying geometry APIs and the checked input/output procedure are documented by their maintainers. [Gmsh manual](https://gmsh.info/doc/texinfo/gmsh.html) · [ezdxf lightweight polylines](https://ezdxf.readthedocs.io/en/stable/dxfentities/lwpolyline.html) · [Abaqus 2024 analysis execution](https://docs.software.vt.edu/abaqusv2024/English/SIMACAEEXCRefMap/simaexc-c-analysisproc.htm)
