# Documentation index

Reviewed 11 December 2026 against source baseline 193b653 and the current documentation working tree. Start with the guide matching your task.

| Reader or task | Document |
|---|---|
| Install, launch, configure and update | [Repository README](../README.md) |
| Operate the workbench in Japanese | [日本語ユーザーガイド](user-guide-ja.md) |
| Operate the workbench in English | [English user guide](user-guide-en.md) |
| Internal illustrated examples and current supplement | [Japanese PDF](manual/internal/simulation-guide-ja.pdf), [Word master](manual/internal/simulation-guide-ja.docx) |
| Continue as an agent | [Repository instructions](../AGENTS.md), [current handoff](../agent.md) |
| Understand modules and data flow | [Architecture](architecture.md) |
| Understand formulations and result conventions | [Engineering and operations](engineering.md) |
| Check measured evidence and limitations | [Engineering validation](engineering-validation.md) |
| Review deliveries and tests actually run | [Implementation report](implementation-report.md) |
| Release and client update verification | [Release checklist](release-checklist.md) |
| Back up, migrate or recover | [Migration and recovery](migration-and-recovery.md) |
| Plan future holding mesh work | [Holding mesh robustness design](holding-mesh-strategy.md) |
| Understand the November meshing investigation | [Historical meshing assessment](meshing-strategy-handoff.md) |
| Review older agent context | [Historical agent handoffs](../agent-history.md) |
| Work on adapters | [Abaqus](../integrations/abaqus/README.md), [DWG](../integrations/dwg/README.md), [local MCP](../integrations/mcp/README.md) |

## How to read status

The current handoff summarizes the latest known state. Dated implementation and validation entries preserve what was tested at that time; their earlier limitations or proposed next steps can be superseded by newer entries and code. Solver completion, extraction, numerical sensitivity and physical correlation are distinct claims. DEMO, manufactured ODB tests, browser launcher doubles and mesh/deck preparation are not licensed solver verification.

The illustrated manual retains measured OTR/APLR examples. Its OTR drawing example is **2D compression**, distinct from the **3D OTR followability** formulation. Follow its dated supplement and the live language guides for current controls. Historical example counts and material grades are not defaults for other drawings.

## Maintenance

Update both language guides for workflow changes, architecture/engineering notes for contract or formulation changes, and release/recovery notes for lifecycle changes. Update the compact current handoff at delivery; retain detailed history in the implementation report and measured native evidence in the validation record. Keep proposals explicitly marked. Re-export the PDF when changing the Word master and inspect all pages. Keep supplied CAD, native solver artifacts, databases and local configuration out of new commits and external uploads.
