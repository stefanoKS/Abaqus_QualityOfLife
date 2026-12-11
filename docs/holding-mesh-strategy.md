# Holding-force mesh robustness design

Reviewed 11 December 2026. [Current handoff](../agent.md) · [Engineering evidence](engineering-validation.md) · [Documentation index](README.md)

Before comparing candidates on the multipartition supplied section, confirm actual material grades, retaining walls and the temporary fixture. The later NONAME_3 mesh/deck check used provisional inputs and did not solve. Shared sponge/rubber/metal interfaces are already supported across all workflows; the outstanding work here concerns feature/contact sizing and engineering sensitivity, not adding basic material partitions.

Status: initial quality evidence is implemented; adaptive candidate generation and automatic solver retries are not enabled. This design separates mesh validity, solver completion, numerical sensitivity and physical correlation. No near-100% success rate has been established.

## Observed failure

Run 12fb06da-0320-47de-a518-449a3160dd53 finished Insertion and stopped at Withdrawal local time 0.4 s (total 1.4 s). The terminal error is excessive increment attempts, with 57 cutbacks across the analysis. Final iterations alternate contact opening/closing and sticking/slipping at WS-1:199–200 on the rubber lip near the rigid panel corner. Earlier rejected trials also report distortion. Five initial elements (663, 665, 666, 667, 669) were reported distorted by Abaqus; those warnings alone do not establish the cause of the terminal failure.

The submitted mesh target was 0.5 mm: 724 CPS4R, 138 CPS4, 12 CPS3, 58 R2D2. Its submitted material assignments, 12 mm strokes, one-second step durations, friction and free transverse panel motion remain the engineering reference.

## Proposed pipeline

1. **Preflight geometry and constraints.** Retain the existing wall/rigid intersection, material coverage, fixture, mesh digest and CAD-fidelity checks. Detect disconnected rubber/metal interfaces and confirm a bonded shared-node interface. Never infer that a free transverse panel is guided. Check intended tip radii against the actual drawing; do not invent a radius to force convergence.
2. **Size for features, not only the bounding box.** Identify opposing boundaries of thin rubber ligaments and metal bands within each material region. For bending regions using first-order reduced integration, target at least four elements across local thickness, then verify the actual mesh count. Preserve shared interfaces. Refine lip roots, contact corners and curvature locally. Cap curvature chord error by both the existing 0.02 mm absolute tolerance and a fraction of the local contact clearance/feature thickness. Use a graded transition to the coarse bulk (proposed adjacent target-size ratio at most 1.5); calibrate that heuristic before treating it as a gate.
3. **Quality audit before solver launch.** Record component/region/element IDs, corner-angle extrema and edge-length ratio. The implemented audit flags quad angles outside 45–135 degrees and triangle angles outside 20–140 degrees for review, not rejection. These are application heuristics, not a reproduction of Abaqus CHECK. Retain the existing hard rejection of inverted/collapsed elements. In a future local retry, smooth/reseed the flagged patch and try the alternate meshing algorithm; do not switch element family or remove a narrow CAD feature silently. Add a licensed datacheck gate before expensive production runs, with separate state/artifacts and explicit warning review.
4. **Contact-aware candidate.** Use sufficiently fine discrete rigid profiles and rubber contact boundaries around the actual curved features. Review abrupt facet-normal changes and sharp-corner transitions. Do not change friction or contact formulation as part of a mesh-only retry. General-contact behavior and free-panel dynamics require separate checks.
5. **Bounded comparison, not blind retries.** Preserve the failed run. Candidate A refines only the measured lip/contact patch and its transition band. Candidate B refines the same patch once more if quality and contact evidence justify it. Stop after two mesh candidates if the same contact failure persists or failure moves earlier. Require fixture footprint transfer in CAD coordinates with displacement/coverage evidence; never reuse FE labels after remeshing. Independently test a smaller maximum increment on the unchanged mesh to distinguish spatial from time-step sensitivity.
6. **Acceptance.** Require native solver completion through both steps and extraction success. Compare peak holding force, its travel, contact penetration, fixture motion and energy histories against a second resolution. A provisional force-change target of 5% is a proposed engineering criterion requiring agreement, not physical validation. Flag missing measurements. Retain all attempts and never publish a partial solve as complete.

## Why uniform refinement is insufficient

A separately remeshed 0.25 mm comparison (run b279e570-ccc6-4e32-81b2-9b967055ccc1) failed earlier, at Insertion local time 0.8 s, again with contact/force-equilibrium divergence. The nine temporary fixture points were transferred to distinct nearest seal nodes with maximum displacement 0.048347 mm; therefore this is not a perfectly isolated mesh-only comparison. It nevertheless provides no evidence for making global halving an automatic remedy. Original and comparison artifacts remain local.

## Verified time-resolution correction

The original 0.5 mm mesh with a maximum increment of 0.001 s completed both steps in run f429676e-e123-4ce0-ab43-eae297e3f5db; extraction produced 102 frames at 2 s. Original FE coordinates/connectivity and all nine fixture positions match exactly. New holding decks cap increments at step duration/1000, retaining automatic cutbacks and physical step duration. This increases runtime and is verified on this case, not a universal convergence guarantee. See the [validation record](engineering-validation.md).

## Implementation and validation boundary

New planar meshes retain an initial corner-angle quality report in meshing.quality, including flagged element IDs and a truncation indicator. This is diagnostic metadata and does not change the generated topology or silently reject valid historical meshes. Terminal cutback errors now take precedence over earlier distortion warnings in the failure explanation.

The proposed thin-feature sizing, graded patch regeneration, licensed datacheck gate and multi-candidate acceptance controller still require implementation and representative solver validation. The existing six-attempt geometric mesh recovery stays in place; successful CAD meshing is not evidence of nonlinear solver convergence.

## References

[Abaqus element guidance](https://docs.software.vt.edu/abaqusv2025/English/SIMACAEGSARefMap/simagsa-c-ctmsummary.htm) recommends four elements through bending thickness for first-order reduced integration. [Contact diagnostics](https://docs.software.vt.edu/abaqusv2026/English/SIMACAEITNRefMap/simaitn-c-contactdiagnostics.htm) and [contact difficulties](https://docs.software.vt.edu/abaqusv2026/English/SIMACAEITNRefMap/simaitn-c-contacttrouble.htm) distinguish convergence problems from discretization accuracy; completion alone is not sufficient validation.
