# Abaqus integration

## Current adapter scope

The current adapter supports 2D compression and holding force, plus dedicated 3D Welt and OTR followability. The historical 2024 command examples below remain configuration examples; recorded holding and followability cases used Abaqus/Standard 2026. Select the installed launcher appropriate to the native artifacts and consult the [validation record](../../docs/engineering-validation.md) for case-specific evidence.

[deck.py](deck.py) dispatches holding, Welt and OTR to their dedicated writers. Holding uses Insertion then Withdrawal with fixed walls, an insertion-only fixture and a maximum increment of duration/1000. Welt and OTR use nonlinear static solid models. All share versioned materials, immutable submitted artifacts and separate solve/extraction states. The host environment writes decks; the extractor must remain compatible with Abaqus Python and its bundled libraries.

A manufactured ODB extractor test requires the installed runtime but does not launch a licensed solve. A licensed verification must separately record solver status, extraction status, units, force/height basis, artifact identities and sensitivity limitations.

The host Python process writes an input deck and launches a configured local installation. Extraction runs under Abaqus Python and imports only its bundled libraries. Configure the running API and worker with the same launcher path.

~~~powershell
$env:SIMPLIFY_ABAQUS_LAUNCHER = 'C:\SIMULIA\Commands\abq2024.bat'
~~~

A submitted analysis uses a fresh run directory with fixed internal names. The worker invokes the equivalent of the following commands. The first consumes solver licenses.

~~~text
abq2024 job=analysis input=analysis.inp cpus=1 interactive
abq2024 python extract_odb.py
~~~

The 2D deck uses an XY plane-stress seal with bonded regions and open rigid panel chains. A door-only setup has one Closing step. A participating body adds a seating step before Closing. Each panel has a prescribed in-plane vector and can hold at zero stroke. The deck resolves the active SPOS side from assembly geometry. Branches, disconnected chains and ambiguous sides require correction before submission.

The writer emits CPS3/CPS4R seal cells, R2D2 rigid profiles and an explicit section thickness. Supported constitutive families include linear elasticity, first-order hyperfoam with uniaxial test data and compressible neo-Hookean rubber. The deck uses hard normal contact, pair friction and implicit dynamics with nonlinear geometry.

Results keep topology, instance-qualified labels, field location, per-step reference-point history, units and the force basis. Requested door pressure and normal force are reported where measurements exist. New curve data use the signed reaction projected along the panel's prescribed direction. Historical files can carry a legacy force basis. Raw history, derived exports and the exact submitted artifacts have distinct roles. A failed solve can yield a validated partial result. See the [engineering notes](../../docs/engineering.md) and [validation record](../../docs/engineering-validation.md).

## Diagnostics

- An explicit launcher override takes precedence. In its absence the adapter searches supported local launchers. Windows batch paths containing shell expansion characters are rejected. The adapter also supports executable launchers.
- Queue and license messages are read from `solver.log`, `analysis.log` and the Abaqus/Standard status file. An Abaqus launcher can exit with code zero following a child Python exception. Inspect `extract.log` when the results index is missing. Solving requires an explicit successful status record, a nonempty ODB, an acceptable exit code and no recognized fatal diagnostic.
- Keep the ODB and original run artifacts after a failed extraction. Open run Diagnostics and retry extraction once the ODB version, disk space or launcher configuration is corrected.
- The app expects a time-domain ODB produced for its submitted setup. Arbitrary ODB upload, model remapping and viewer-equivalent stress contours are outside this adapter. Dedicated Welt and OTR solid analyses are supported; this is not a general-purpose 3D CAD/FE importer.

## License-free verification

~~~powershell
$env:SIMPLIFY_ABAQUS_TEST_LAUNCHER = 'C:\SIMULIA\Commands\abq2024.bat'
.venv\Scripts\python -m pytest tests/test_abaqus.py -q
~~~

The installed Abaqus 2024 Python 3.10.5 parsed the generated synthetic deck with `inpParser`. The integration test also created a manufactured ODB with two instances, overlapping labels, nodal displacements, integration-point stress and independently sampled U2/RF2 histories. It ran the actual read-only extractor and verified the database checksum. This manufactured ODB test does not launch an analysis. Separate [licensed verification cases](../../docs/engineering-validation.md) record measured results and outstanding sensitivity and correlation work.

The public 2024 documentation endpoint was inaccessible during implementation. The publicly available vendor manuals below informed the adapter alongside tests with the installed 2024 runtime.

- The execution procedure supports direct input files, CPU selection and interactive runs. [Analysis execution](https://docs.software.vt.edu/abaqusv2025/English/SIMACAEEXCRefMap/simaexc-c-analysisproc.htm)
- Element ordering controls the contact normal for two-node rigid profiles. [Rigid elements](https://docs.software.vt.edu/abaqusv2026/English/SIMACAEELMRefMap/simaelm-c-rigid.htm)
- Hyperfoam accepts fitted uniaxial test data with a lateral strain column. [Uniaxial data](https://docs.software.vt.edu/abaqusv2026/English/SIMACAEKEYRefMap/simakey-r-uniaxialtestdata.htm)
- Output locations distinguish nodal and integration-point values, and variables can vary by frame. [Reading fields](https://docs.software.vt.edu/abaqusv2025/English/SIMACAECMDRefMap/simacmd-c-odbintroreadfieldpyc.htm)
