# Reproduce the neutral boundary-layer tests

## Offline

From the repository root with Python 3.12 and its standard library, run

~~~sh
python neutral.py
python -m unittest discover -s tests -v
python neutral_report.py
python neutral_plot.py
git diff --exit-code -- results/neutral/
~~~

The first command runs only the analytical controls. Rebuilding the report checks the original input hashes, model coefficients, archived wall and interior data and all gates. CI runs the offline checks. The [frozen study design](PROTOCOL_037.md) defines the sequence and the [results](RESULTS_037.md) explain the limits.

## Seven fresh CFD runs

Use the [v0.2 Linux setup](REPRODUCE_02.md#new-cfd-runs) with serial OpenCFD v1912 patch 200626. The published runs used Debian 13 packages openfoam and libopenfoam 1912.200626-3+b1. Initialize the OpenFOAM environment and check that blockMesh, checkMesh and simpleFoam are on PATH. Reserve at least 1 GB of free space. Existing case folders are never overwritten.

~~~sh
set -e
python neutral.py
work=$(mktemp -d)
for name in logBase logTop logSource logMatched stressBase stressSource stressMatched
do
    python neutral.py "$work" "$name"
done
out=$(mktemp -d)
python neutral_report.py --extract "$work" --archive "$out"
python neutral_verify.py "$work" --archive "$out"
python neutral_plot.py --archive "$out"
cat "$out/summary.json"
~~~

The loop runs sequentially. The published calculations ran concurrently, one process per case. Each execution checks the analytical controls before solving. Compare the new scores and replay deltas with the [archive](../results/neutral/). Execution times and final digits may vary.

## Evidence layout

- Each `samples.csv` contains 472 indexed cells with U, k and ε at iterations 1400 and 1600. The original 423 drift probes are unchanged. Extra cells enable centre-plane interpolation.
- Each `run.json` contains the solver build, coefficient values read from the log, dictionary hashes, basic mesh report, peak lateral velocity, net flows, execution time, bounding count and last 50 initial residual vectors.
- Each `wall.csv` has 682 rows. Indices ix and iy identify the adjacent floor cell. The extractor reads the boundary face owners to put the wall viscosity and adjacent values into the same order. For the three shear cases it also stores the upper cell and face streamwise velocities and upper face turbulent viscosity. The extractor checks zero normal flux at both boundaries. On symmetry tops the shear is zero by construction.
- `profiles.csv` compares the centre-plane solution at 17 heights with the measured approach profile. Units are m, m/s, m²/s² and m²/s³. Only U and k have tunnel references. Each signed error uses its local observation as denominator.
- `summary.json` includes the controls, original checks, wall statistics, baseline replays and paired changes. The raw verifier independently interpolates vertically before averaging the two centre columns. It also recomputes drift using the prescribed inlet face values. Its 10⁻⁸ tolerances in relative interpolation difference and percentage-point drift difference check arithmetic only.

## Implementation references

The inspected [Debian v1912 source distribution](https://deb.debian.org/debian/pool/main/o/openfoam/openfoam_1912.200626.orig.tar.bz2) has SHA-256 `c75ca0f04cc4f49708296c1926cbde9d0138b3fef298fed54270dfe29e2df404`. The relevant routines are in these source files under `src`.

- `TurbulenceModels/turbulenceModels/RAS/kEpsilon/kEpsilon.C` reads C₂ and applies it in ε destruction.
- `atmosphericModels/derivedFvPatchFields/nutkAtmRoughWallFunction/nutkAtmRoughWallFunctionFvPatchScalarField.C` computes the effective wall viscosity from the roughness length and local k.
- `TurbulenceModels/turbulenceModels/derivedFvPatchFields/wallFunctions/epsilonWallFunctions/epsilonWallFunction/epsilonWallFunctionFvPatchScalarField.C` uses the associated viscosity wall function’s κ for ε and G.
- `TurbulenceModels/turbulenceModels/derivedFvPatchFields/fixedShearStress/fixedShearStressFvPatchVectorField.C` sets the boundary velocity from the adjacent velocity, kinematic shear and effective viscosity. The sign is checked directly against the saved velocity difference at the upper face.

For this mesh only, every floor face has the same first-cell distance. Recalculate both effective wall inputs if that distance changes. A mesh with varying wall distances would need a separate treatment.
