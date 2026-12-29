# Reproduce Case D

## Offline comparison

Use Python 3.12 and the standard library from the repository root. The [data](../data/README.md) include all approach and instrument CSVs and the original ASCII STL.

~~~sh
python -m unittest discover -s tests
python district_report.py
python district_plot.py
git diff --exit-code -- results/district/
~~~

The offline report checks source and checkpoint hashes, reconstructs the 83 buildings, regenerates the solver dictionaries and initial fields, verifies probe coordinates and recalculates the flags and scores. The checks use the archived field minima, residual maxima and flows. Checking those values against full fields and logs requires solver output. CI runs the offline path.

## Six fresh solver runs

Use the [Linux setup](REPRODUCE_02.md#new-cfd-runs) for serial OpenCFD v1912 patch 200626. The published runs used Debian 13 packages openfoam and libopenfoam 1912.200626-3+b1 with 32-bit labels and 64-bit scalars. Initialize the OpenFOAM environment, check that blockMesh, checkMesh and simpleFoam are on PATH and allow at least 2 GB of free storage.

~~~sh
set -e
work=$(mktemp -d)
out=$(mktemp -d)
for name in $(python -c 'from district import CASES; print(*CASES)')
do
    python district.py "$work" "$name"
done
python district_report.py --extract "$work" --archive "$out"
python district_plot.py --archive "$out"
diff -u results/district/summary.json "$out/summary.json"
~~~

The loop is sequential. The study ran six independent serial processes concurrently on a shared Linux host reporting nine CPUs (AMD EPYC 9V74) and 9.7 GiB of RAM. Compare magnitudes and numerical flags if final digits differ. Wall times are machine-specific. The generator creates a fresh directory per run. A quick geometry check can use a separate directory and skip the solver.

~~~sh
python district.py "$(mktemp -d)" district_22.5 --mesh-only
~~~

## Evidence and units

- [Protocol](PROTOCOL_05.md) and [inputs](../experiments/protocol_05.json). The [geometry code](../district.py) recovers the [cuboid extents in metres](../results/district/buildings.csv) from the original surface. The shared block generator applies each case's own angle convention.
- [Evidence](../results/district/evidence.json) records mesh metrics, solver times in seconds, peak initial residuals over the last 50 iterations, field minima, volume flows in m³/s and SHA-256 digests of the solver inputs and checkpoint files.
- Six files named after the runs contain model-scale coordinates, U components in m/s, k in m²/s² and ε in m²/s³ at iterations 500 and 600. All 78 IDs participate in numerical checks. The [district](../results/district/district_0.csv) and [empty control](../results/district/empty_0.csv) form one pair. Empty controls also carry 27 station samples.
- [Thermistor](../results/district/thermistor.csv) and [split-fibre](../results/district/wire.csv) rows retain measured positions only. M is the norm of the mean vector. The upper moment bound is √(M² + 2k). The wire file uses measured U, V, W to reconstruct M and the source k for the bound. Positive differences indicate high model values.
- [Empty-domain drift](../results/district/drift.csv) uses the station distance along the flow from the tower centre, in metres. The final three columns are dimensionless fractions, calculated as actual divided by prescribed minus one.
- [Summary](../results/district/summary.json) separates numerical flags, thermistor discrepancies, split-fibre errors and instrument overlap. Derived plots and observation tables retain [Case D attribution](../data/README.md).

## Optional cross-check of the final field

In the same shell after the fresh solves, export just iteration 600 in a new run directory. Each case must have a single internal VTU file. This check is separate from the frozen solver and comparison criteria.

~~~sh
for name in district_0 district_22.5 district_45
do
    (cd "$work/$name" && foamToVTK -ascii -no-boundary -no-point-data -time 600 -fields '(U k)')
done
python district_vtk.py "$work" "$out"
~~~

The [VTK reader](../district_vtk.py) derives cell centres from the eight exported vertices per cell and independently interpolates the exported fields at all 78 locations for each wind angle. It does not import the mesh generator or the original interpolation code. OpenFOAM's ASCII Float32 export rounds the coordinates and values. The reported differences check sample extraction, not physical accuracy. The [archived cross-check](../results/district/vtk_check.json) is a record of the solver-side check and needs fresh exports to reproduce.
