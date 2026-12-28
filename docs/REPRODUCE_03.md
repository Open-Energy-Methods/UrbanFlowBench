# Reproduce the Case A building comparison

## Offline scoring

Use Python 3.12 from the repository root. CI uses the standard library and the archived evidence. It does not launch OpenFOAM.

~~~sh
python -m unittest discover -s tests -v
python building_report.py
python building_plot.py
git diff --exit-code -- results/building/
~~~

## Fresh simulations

Initialise [OpenCFD v1912 patch 200626 on Linux](REPRODUCE_02.md#new-cfd-runs) with blockMesh, checkMesh and simpleFoam on PATH. Allow 1 GB of free storage. Each case must have a new directory. To check a single mesh first, run `python building.py runs/preview coarse_measured_building --mesh-only`. The following sequential loop recreates the [fixed matrix](../experiments/protocol_03.json) outside the archive.

~~~sh
work=$(mktemp -d)
python -c 'from building import CASES; print(*("_".join(c) for c in CASES), sep="\n")' > "$work/cases"
while read -r case_name
do
    python building.py "$work" "$case_name" || exit 1
done < "$work/cases"
python building_extract.py "$work" --archive "$work/scored"
python building_report.py --archive "$work/scored"
python building_plot.py --archive "$work/scored"
diff -u results/building/summary.json "$work/scored/summary.json"
~~~

The published runs used Debian 13, Python 3.12.16 and an execution host reporting AMD EPYC 9V74, nine available logical CPUs and 9,967 MiB visible memory. Up to eight serial processes overlapped. Solver times ranged from 53 to 246 seconds per case. Compare numerical differences and flags when platforms differ. These timings do not estimate laptop performance.

## Grid and sampling

| Grid | Cells across block | Width spacing (mm) | Empty cells | Fluid cells with block | Peak aspect ratio |
|---|---:|---:|---:|---:|---:|
| Coarse | 5 | 16.00 | 18,144 | 17,894 | 22.06 |
| Medium | 7 | 11.43 | 40,180 | 39,494 | 22.41 |
| Fine | 9 | 8.89 | 75,250 | 73,792 | 23.57 |

Each occupied blockMesh case removes exactly 0.001024 m³ from a 3.999744 m³ box. Grid edges match outside that block. The mesh checks verify every hexahedron against the expected vertices and both open boundary face orders. The 10 mm plane spans 60 unique points. The empty archive adds 17 approach probes to 181 spatial points, giving 196 unique coordinates because the 170 and 190 mm centre points overlap. Trilinear sampling rejects any stencil containing a solid cell. All 186 experimental IDs survive the join.

Building-wall diagnostics use the k-based wall coordinate Cμ^¼ √k d / ν from the adjacent cell and face-normal distance. Fine-grid ranges are 49–278 for the measured inlet and 47–232 for equilibrium. The coarse measured case reaches 367. These are wall-function meshes with limited near-wall resolution. The estimates do not verify equilibrium in separated flow. The separate OpenFOAM yPlus postprocessor encountered an I/O error on this host. The reported estimates are calculated directly from k.

## What is archived

- Each [case CSV](../results/building/) holds interpolated U, V, W and k at iterations 800 and 1,000. Coordinates are metres, velocities m/s and k m²/s². Case JSON records input hashes, mesh diagnostics, solver build, wall time, residual history, fluxes, turbulence minima and wall or drift statistics.
- Each paired CSV gives the original observation, empty and occupied values, occupied minus empty response, and occupied minus observation error by ID. The [summary](../results/building/summary.json) uses fractions. Multiply by 100 for the percentages in the [report](RESULTS_03.md). A passed numerical screen does not imply inlet qualification.
- Offline checks regenerate solver inputs and the analysis. Raw fields and logs remain local. Regenerating mesh verification, final fluxes, drift and turbulence minima requires the fresh runs.

## Optional second interpolation check

With NumPy and SciPy installed, run `python scripts/check_case_a.py "$work" --archive "$work/scored"`. This uses the actual six face centres of each rectangular cell to reconstruct coordinates and a separate interpolator. It checks all 18,096 scalar entries at both checkpoints. The largest absolute difference across the published entries was below 8 × 10⁻¹⁰ in their respective SI units. This checks extraction from the same fields, without independently validating the physics.
