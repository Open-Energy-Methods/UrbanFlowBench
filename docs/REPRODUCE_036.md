# Reproduce the upstream distance and ceiling tests

## Offline

Run from the repository root with Python 3.12. The archived results need only the standard library.

~~~sh
python -m unittest discover -s tests -v
python development_report.py
python development_plot.py
git diff --exit-code -- results/development/
~~~

The report regenerates each set of initial conditions and solver dictionaries in a temporary directory, compares SHA-256 fingerprints and rescores the original gates. CI runs the offline checks. The solver and raw-field verification require a local OpenFOAM installation and the corresponding case directories.

## Six fresh serial solves

Use the [v0.2 environment](REPRODUCE_02.md#new-cfd-runs) with OpenCFD v1912 patch 200626. The published runs used Debian 13 packages openfoam and libopenfoam 1912.200626-3+b1. Check that blockMesh, checkMesh and simpleFoam are on PATH and that the OpenFOAM environment is initialized. Reserve at least 1 GB of free space. Each run refuses to overwrite an existing directory.

~~~sh
set -e
work=$(mktemp -d)
for name in sym52 sym84 sym116 wall52 wall84 wall116
do
    python development.py "$work" "$name"
done
out=$(mktemp -d)
python development_report.py --extract "$work" --archive "$out"
python development_verify.py "$work" --archive "$out"
python development_plot.py --archive "$out"
cat "$out/summary.json"
~~~

The loop runs sequentially. The published cases ran concurrently, with one serial process per case. Execution time depends on the machine. Compare new scores, inputs and residuals with the archive. Times will differ, and roundoff can vary across machines.

## What to inspect

- Each case directory contains `run.json` with mesh status, build, input hashes, net flow, bounding messages, timing and the last 50 initial residuals. The solver logs and volume fields stay in the local working directory.
- `samples.csv` in each directory stores 664 unique cells at steps 1400 and 1600. Of those cells, 423 enter the original drift and stationarity checks at the inlet, just upstream of the centre and near the outlet. The extra cells support interpolation and do not enter those maxima.
- `profiles.csv` includes the final values at 17 heights and three centreline stations per run. U, k and ε have units m/s, m²/s² and m²/s³. Only the x = 0 rows report signed errors against the tunnel average.
- `summary.json` holds each gate, the sym84 replay, the seven paired changes in percentage points and four comparisons at equal distance from the inlet. Each change label gives the first run minus the second. Positive changes in maximum absolute errors indicate worse agreement.
- `development_verify.py` reads mesh vertices and full fields, checks zero normal flux on the top and reconstructs the profiles by interpolating vertically before taking the mean across the face. It checks all 18 drift maxima directly against the prescribed inlet face values. Its 10⁻⁸ tolerances in relative interpolation difference and percentage-point drift difference check the arithmetic only.

See the [protocol](PROTOCOL_036.md) and [technical note](RESULTS_036.md) for the comparison and its limits.
