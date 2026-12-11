# Current agent handoff

Updated 11 December 2026. Documentation baseline: commit 193b653, with the documentation changes in this working tree. At entry the only untracked path was .codex/; preserve this local configuration and do not commit it by default.

## Start here

1. Read [AGENTS.md](AGENTS.md), then inspect git status and recent commits. The user's current request determines scope.
2. Use the [documentation index](docs/README.md) to find the relevant operating guide, implementation entry and engineering evidence.
3. Treat [historical handoffs](agent-history.md) and dated report entries as history. Do not rerun their old next steps without checking current code and authorization.

## Implemented state

| Workflow | Current behavior | Main implementation |
|---|---|---|
| 2D compression | Single/multiple seals, shared panel motions, Closing or Body seating then Closing; plane-stress implicit dynamics | [deck.py](integrations/abaqus/deck.py), [multiple.py](integrations/abaqus/multiple.py) |
| 2D holding force | Insertion then Withdrawal, two fixed retaining walls, insertion-only fixture, free/guided transverse panel motion | [holding geometry](packages/engineering/holding.py), [holding deck](integrations/abaqus/holding.py) |
| 3D Welt followability | Partitioned solid sweep, prescribed base guide, nonlinear static step | [Welt geometry](packages/engineering/welt.py), [Welt deck](integrations/abaqus/welt.py) |
| 3D OTR followability | Bonded footprint, fixed floor, wall seating then followability, free overhang | [OTR geometry](packages/engineering/otr.py), [OTR deck](integrations/abaqus/otr.py) |

The Materials → Material region selector is shared by all four workflows. It lists enclosed unfilled faces as well as assigned regions. Assigning a card fills an enclosed insert; clearing it restores a void. Conforming interfaces share nodes, including at each longitudinal station in 3D. Geometry cannot determine actual rubber grades or whether an enclosed outline is metal or a cavity.

Holding decks cap each step's maximum increment at duration/1000. The angle-quality report is diagnostic; the existing bounded geometric meshing recovery is implemented. Thin-feature/contact-aware candidate generation, licensed datacheck orchestration and automatic solver retries remain proposals in [holding-mesh-strategy.md](docs/holding-mesh-strategy.md).

## Evidence and limits

- Latest recorded workflow slice: 54 targeted Python tests, 3 multipartition browser cases and frontend typecheck passed. The preceding holding material-selector slice recorded 60 Python passes / 3 skips, 3 holding browser passes, translation parity (1,370 keys), encoding and build success.
- Last recorded full Python baseline: 617 passed / 32 skipped on 10 December. Later targeted runs overlap; do not add their counts or describe them as a new full-suite run.
- Last recorded built frontend: f008de1a6634. That is historical build evidence, not a live health check. This documentation turn did not restart production.
- Supplied holding recovery run f429676e-e123-4ce0-ab43-eae297e3f5db completed and extracted 102 frames. This does not establish force convergence or physical correlation.
- NONAME_3 preparation used provisional materials/walls/fixture and did not launch a solver. See [engineering validation](docs/engineering-validation.md) for exact run IDs, measurements, units and limitations.

## Next executable engineering slice

For the supplied holding model, obtain the actual sponge and solid-rubber library grades and confirm the physical retaining walls, insertion direction, transverse freedom and temporary fixture. Inspect the intended saved revision and drawing digest before editing; the Downloads drawing and saved import previously differed. Apply the approved setup to a new editable revision, review the mesh and fixture, save and prepare the deck. Run licensed verification only within the current user's authorized scope, then assess force, travel, energy and mesh/time sensitivity separately. Keep proprietary and native artifacts local.

If the task is meshing development, start with the outstanding candidate controller in the holding design. Do not reimplement the November boundary-distance fix or existing six-attempt recovery from the old meshing assessment.

## This documentation delivery

Refreshed the repository guides, integration notes, release/recovery guidance and Japanese internal manual; added a documentation index and archived the chronological handoff without discarding its evidence. No application or solver code changes were intended. This turn passed 234 local Markdown link/anchor checks, strict UTF-8 decoding for all 18 Markdown documents, translation parity (1,370 keys), source encoding (58 files) and git diff --check. The 16-page Word/PDF manual was rendered and visually reviewed; original media and drawing placements were preserved. No Python/browser regression suite or licensed solve was run. Details are in the newest [implementation report](docs/implementation-report.md) entry.

Use an isolated data directory for development. Preserve submitted setups, original artifacts, CAD IDs, instance-qualified FE labels, separate solver/extraction state and existing environment-variable precedence. Standard regression commands are in [AGENTS.md](AGENTS.md); run checks appropriate to the actual change and record their exact scope. Do not infer a running job's state from an old note or relaunch after a lost heartbeat without reconciliation.
