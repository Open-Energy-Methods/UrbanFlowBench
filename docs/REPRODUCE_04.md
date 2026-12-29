# Reproduce the Case C comparison

## Offline replay

Use Python 3.12 with its standard library at the repository root.

~~~sh
python -m unittest discover -s tests
python array_report.py
python array_plot.py
git diff --exit-code -- results/array/
~~~

The offline report checks the original observation hashes, the identities and positions of all 120 probes, the archived sample hashes and regenerated solver input hashes. It recalculates the flags from recorded residual maxima, field minima, flows and checkpoint changes. CI runs this path. Full-volume fields and raw logs stay local. Verifying their extraction requires fresh solves.

## Fresh OpenFOAM runs

Use the [Linux setup](REPRODUCE_02.md#new-cfd-runs) and serial OpenCFD v1912 patch 200626. The published runs used Debian 13 packages openfoam and libopenfoam 1912.200626-3+b1, 32-bit labels and 64-bit scalars. Reserve at least 2 GB. Run from a checkout containing the [frozen method](PROTOCOL_04.md) and v0.4 extraction scripts. Initialize OpenFOAM and confirm blockMesh, checkMesh and simpleFoam are on PATH.

~~~sh
set -e
work=$(mktemp -d)
out=$(mktemp -d)
for name in $(python -c 'from array_case import CASES; print(*CASES)')
do
    python array_case.py "$work" "$name"
done
python array_report.py --extract "$work" --archive "$out"
python array_plot.py --archive "$out"
diff -u results/array/summary.json "$out/summary.json"
~~~

The loop above is sequential. The study ran up to six serial processes concurrently on a shared Linux host reporting nine CPUs (AMD EPYC 9V74) and about 9.7 GiB of RAM. Compare numerical differences and flags before interpreting changes. Timing and final digits can vary. Each solve needs a new folder. For a mesh-only check use a separate temporary directory and append `--mesh-only` to the generator command.

## Archive guide

- [evidence.json](../results/array/evidence.json) records per-run input and sample SHA-256 digests, mesh metrics, solver wall time in seconds, peak initial residuals over the final 50 steps and checkpoint field minima and volume flows.
- Individual CSVs store x, y and z in m, U components in m/s, k in m²/s² and ε in m²/s³ at iterations 500 and 600. Empty runs append station samples. For example, [2D at 22.5°](../results/array/2D_22.5.csv) and [its empty control](../results/array/empty_22.5.csv).
- [comparison.csv](../results/array/comparison.csv) and [changes.csv](../results/array/changes.csv) contain point-level speed comparisons and changes in m/s. Pass flags refer to array numerics only. The matched empty controls have separate flags in [summary.json](../results/array/summary.json).
- [drift.csv](../results/array/drift.csv) contains actual and prescribed empty-domain profiles. Relative drift is actual divided by prescribed minus one. The final three columns are dimensionless fractions.
- Original and derived observations retain [AIJ Case C attribution](../data/README.md) under CC BY 4.0. The comparison adds CFD estimates, differences and maps.
