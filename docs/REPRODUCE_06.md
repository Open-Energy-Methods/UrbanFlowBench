# Reproduce the intervention study

## Offline replay

Use Python 3.12 and the standard library from the repository root.

~~~sh
python -m unittest discover -s tests
python intervention_report.py
python intervention_plot.py
git diff --exit-code -- results/interventions/
~~~

The offline report checks all eight sets of input dictionaries and probe digests, verifies the common grid, matches the two baseline directions to Case D, and recomputes numerical flags and screening decisions. CI runs this path. Full-volume fields and solver logs remain local. The VTK comparison requires fresh exports to regenerate.

## Fresh runs

Use the [Case D environment](REPRODUCE_05.md#six-fresh-solver-runs) with serial OpenCFD v1912 patch 200626 and at least 3 GB of free storage. Initialize OpenFOAM and confirm blockMesh, checkMesh, simpleFoam and foamToVTK are on PATH. The cases use fresh directories. For a single mesh check without solving, run the following separately.

~~~sh
python interventions.py "$(mktemp -d)" canopy_45 --mesh-only
~~~

For the complete matrix, run these commands from the repository root.

~~~sh
set -e
work=$(mktemp -d)
out=$(mktemp -d)
for name in $(python -c 'from interventions import CASES; print(*CASES)')
do
    python interventions.py "$work" "$name"
    (cd "$work/$name" && foamToVTK -ascii -no-boundary -no-point-data -time 600 -fields '(U k)')
done
python intervention_report.py --extract "$work" --archive "$out" --vtk "$work"
python intervention_plot.py --archive "$out"
diff -u results/interventions/summary.json "$out/summary.json"
~~~

The loop is sequential. The original eight cases ran concurrently, one serial solver per case, on a shared Linux host reporting nine CPUs (AMD EPYC 9V74) and 9.7 GiB of RAM. Wall times are specific to that environment. Check numeric differences before interpreting changes in the verdict. For extraction without the VTK cross-check, omit the foamToVTK line and the --vtk argument.

## Archive guide

- [Protocol](PROTOCOL_06.md) and [settings](../experiments/protocol_06.json) specify the angles, solid bounds, target, limits and stop rule. Input coordinates use model metres. The layout illustration labels full-scale equivalents.
- [Evidence](../results/interventions/evidence.json) stores input and probe hashes, mesh metrics, solver seconds, peak residuals, minimum k and ε and inlet and outlet volume flows. Per-run CSVs contain the 66 matched IDs, xyz coordinates, velocity components in m/s, k in m²/s² and ε in m²/s³ at steps 500 and 600. For example, compare [baseline at 45°](../results/interventions/baseline_45.csv) with [podium at 45°](../results/interventions/podium_45.csv).
- [Changes](../results/interventions/changes.csv) contains all 396 paired speed differences. Positive means faster. A 1 in numerical_pass means that both runs passed numerical checks. The flags new_hotspot and excess_rise apply to locations outside the target.
- [Baseline shift](../results/interventions/baseline_shift.csv) compares 132 locations on the revised grid with the archived Case D runs. The old grid never supplies the baseline for an intervention score.
- [Summary](../results/interventions/summary.json) gives numerical checks, peak IDs, target reductions, all flagged locations and joint verdicts. A positive mean_reduction means slower flow. The [VTK comparison](../results/interventions/vtk_check.json) independently reconstructs final samples from hexahedron vertices using the [Case D reader](../district_vtk.py).
- All modifications are hypothetical. Original geometry, approach and probe data are [AIJ Case D, Tominaga, Kikumoto and Okaze, CC BY 4.0](../data/README.md).
