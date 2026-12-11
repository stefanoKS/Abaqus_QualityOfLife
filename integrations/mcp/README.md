# Local Abaqus QOL MCP server

This Windows stdio server connects to the workbench API and worker on the same machine. Start the workbench from this checkout with `start-abaqus-qol.cmd`. The default API port is 8765. Set `ABAQUS_QOL_MCP_PORT` in the MCP server environment for another local port.

## Installation

From the repository root, install the optional SDK in its own environment.

```powershell
.\.venv\Scripts\python.exe -m venv .local\mcp-venv
.\.local\mcp-venv\Scripts\python.exe -m pip install -r integrations\mcp\requirements.txt
```

A workstation-local `.codex/config.toml` may register `abaqus_qol` from the repository root; that configuration is not a tracked installation prerequisite. For another stdio MCP client, configure the absolute path to `.local\mcp-venv\Scripts\python.exe` as the command and the absolute path to `integrations\mcp\server.py` as its sole argument.

## Single weatherstrip workflow

Example request: “Import `examples/SingleWS.dwg`, assign the upper door, seal and lower body, and preview any material partition line found in the drawing. Give me the workspace link.”

1. Call `import_drawing` once for a new draft, then poll `job_status` with its import job ID. The completed import returns the saved revision, component and face IDs, warnings, and recognized DWG guides. Relative paths resolve against the project root. Each import starts a separate model.
2. Use `inspect_model` to review the component Y ranges. `assign_roles` without an explicit mapping applies the upper-door convention to three components with one filled seal and profiles entirely above and below it. Supply the component-to-role map when the drawing uses a different orientation or the rule is ambiguous.
3. For each detected guide, review the source handle, target face and XY stroke in millimetres. Group strokes for the same face and call `partition_region`. Inspect the returned child count and areas, then repeat with the same revision, face, strokes and `apply=true` to save the split. Use the resulting revision for subsequent edits. An isolated straight DWG LINE extending beyond both sides of a closed outline qualifies as a guide. Set `detect_partition_guides=false` for ordinary strict import. The original DWG remains available in the workbench.
4. Use `list_materials` and `assign_material` to pin library versions to the resulting material regions. Supply the engineering motion and section parameters through `configure_compression`. Use `seal_edges` and `select_mounting_edges` with the specified mounting feature.
5. Call `generate_mesh`, wait for completion, then use `resolve_mounting_nodes` to review the instance-qualified labels. Pass these to `set_mesh_fixture` with the mesh's current fixture hash (empty string initially). Prepare the deck with the returned fixture hash. `check_readiness` reports outstanding findings.
6. `save_model` writes a portable model and returns its document ID. On a request to run the licensed analysis, use that ID and the prepared deck with `submit_run`. Keep the same UUID token when retrying mesh, deck or run requests. `job_status` reports solver and extraction states separately. `result_index` reads the published results after extraction.

The inspected SingleWS reference contains one filled section, two cavities and two open panel profiles. Its model-space inventory contains no independent crossing LINE. The material interface needs a drawing revision containing the guide or specified XY coordinates. The drawing alone also leaves material cards, fixture choice and physical loading unspecified.

## Run and review a single W/S

For a model with the mounting and motion specified, try:

> Apply the registered material “Dense EPDM” to the mounting foot and “Sponge EPDM” to the bulb. Save the model and prepare the deck. Run with 4 CPUs. Once extraction completes, open the results in my browser with 係数 2. Tell me the archived and displayed final door closing loads, with units.

Use names from your material library and identify the matching seal regions. `assign_material_by_name` pins the requested version or the current version for a unique name. `submit_run` defaults to 1 CPU. The agent can use `job_status` to wait for solver and extraction completion.

`open_results` takes a run ID or local `.aqresult` path. Each call opens a results view at the requested display multiplier, initially 1. Use the returned run ID and the same multiplier with `final_closing_load`. This reads the signed reference reaction along the closing direction at the end of Closing. It reports both values, N or N/mm, time, reference node, direction, solver thickness and reporting width. Partial or missing endpoint measurements return a diagnostic.

To revisit a result, say “Open this .aqresult with 係数 0.5 and read the final load.” To repeat the optional MCP checks, run `.\.local\mcp-venv\Scripts\python.exe integrations\mcp\check_compression_tools.py` in the repository root.

## Scope and evidence

The tools currently expose the single-W/S compression setup and result workflow described here. The browser also supports holding force, Welt and OTR; do not assume compression-only configuration or final_closing_load applies to those analyses. Preserve the latest returned revision and fixture hash through edits. Drawing guides and automatic role suggestions do not specify physical materials, mounting or loads.

The local MCP configuration and private drawing paths remain workstation-specific. Keep them out of shared configuration and commits. A successful mesh/deck request is preparation evidence; report solver and extraction states separately. See the [current agent handoff](../../agent.md) and [validation record](../../docs/engineering-validation.md).
