# Abaqus QOL release status

The client installs and updates from a private Git repository. See the [Windows startup and update instructions](README.md#internal-client-checkout). The maintained 手順書 has a [12-page Japanese PDF](docs/manual/internal/simulation-guide-ja.pdf), an [editable Word master](docs/manual/internal/simulation-guide-ja.docx) and 19 replacement figures.

## Verification

The Mesh page now shows the latest failed attempt for the current mesh inputs. Inverted or collapsed elements get a Japanese or English size-adjustment hint alongside the worker diagnostic. Verification covered the original 0.5 mm spline failure, a 0.4 mm retry, 20 geometry tests, translation and encoding checks, a production build and the focused Edge warning/retry regression.

On a clean client clone, `git pull --ff-only` succeeded, the PDF, DOCX and all 19 figures matched the release files byte for byte, and the guide links resolved. The Windows launcher installed dependencies, built release `228ecc91d752` and served the dashboard, JavaScript and project list with a healthy API. The 52 focused startup and file-document tests, translation parity and encoding checks passed. The prior full regression pass recorded 541 Python passes and 215 Edge passes. [Implementation report](docs/implementation-report.md)

## Open items

- The GitHub origin configured on the release workstation was public at the delivery check. Confirm private client access before pushing the internal release. Earlier Git revisions also contain proprietary CAD backups.
- The supplied OTR fixture contains 80 verified labels. Mouse selection produced 78–81 labels during rehearsal. Use the saved set for exact replay. See the [engineering validation record](docs/engineering-validation.md).
