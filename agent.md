# Abaqus QOL release status

The client installs and updates from a private Git repository. See the [Windows startup and update instructions](README.md#internal-client-checkout). The maintained 手順書 has a [12-page Japanese PDF](docs/manual/internal/simulation-guide-ja.pdf), an [editable Word master](docs/manual/internal/simulation-guide-ja.docx) and 19 replacement figures.

## Verification

The last full application regression pass recorded 541 Python passes and 215 Edge passes. The subsequent startup check passed 34 tests. Build identity, suite skips and engineering evidence are in the [implementation report](docs/implementation-report.md).

## Open items

- The GitHub origin configured on the release workstation was public at the delivery check. Confirm private client access before pushing the internal release. Earlier Git revisions also contain proprietary CAD backups.
- The supplied OTR fixture contains 80 verified labels. Mouse selection produced 78–81 labels during rehearsal. Use the saved set for exact replay. See the [engineering validation record](docs/engineering-validation.md).
