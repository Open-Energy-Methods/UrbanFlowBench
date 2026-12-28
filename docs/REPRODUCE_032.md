# Reproduce the Case A diagnostics

## Check the archive

Use Python 3.12 from the repository root. The offline checks use the standard library.

~~~sh
python -m unittest discover -s tests -v
python diagnostics_report.py
python diagnostics_plot.py
git diff --exit-code -- results/diagnostics
~~~

CI regenerates the dictionaries in temporary directories, compares input fingerprints, checks sample coverage, scores the stored fields and reproduces both figures. A failed numerical test remains visible in the report. CI checks whether those outcomes reproduce. It does not execute OpenFOAM.

## Run the [eight cases](PROTOCOL_032.md)

Use serial OpenCFD v1912 patch 200626 with blockMesh, checkMesh and simpleFoam on PATH. The [Linux setup](REPRODUCE_02.md#new-cfd-runs) gives the Debian package names. Allow around 2 GB of free space. This sequential example uses a fresh directory. The study ran the same commands in overlapping processes. Each case refuses to overwrite an existing folder.

~~~sh
set -e
work=$(mktemp -d)
python -c 'from diagnostics import CASES; print(*CASES, sep="\n")' > "$work/cases"
while read -r name
do
    python diagnostics.py "$work" "$name"
done < "$work/cases"
python diagnostics_extract.py "$work" --archive "$work/scored"
python diagnostics_report.py --archive "$work/scored"
python diagnostics_plot.py --archive "$work/scored"
diff -u results/diagnostics/summary.json "$work/scored/summary.json"
~~~

The scorer always reads the four reference runs from the committed [v0.3.1 archive](../results/wake/). The two extra reference histories at steps 200, 400 and 600 live in [the new archive](../results/diagnostics/). They were recovered from the original saved solutions after matching each original case JSON, final probe CSV and wall CSV byte for byte. To repeat that provenance check with the original v0.3.1 run directories, use `python diagnostics_extract.py runs/v031 --recover-references --archive "$work/reference"`. This optional command requires the original timing metadata. A fresh solve will have different timings.

For a cross-platform replay compare gate decisions, residuals, peak changes, wall signs and velocities before interpreting differences. The per-case metadata includes elapsed time, which varies between runs.

### Optional raw-field verification

With NumPy and SciPy installed, run the following command using the same work directory.

~~~sh
python scripts/check_case_a.py "$work" --diagnostics --archive "$work/scored"
~~~

The checker reconstructs cell centres from face centroids and samples the original solution with SciPy. It checks U, V, W and k at 800 and 1,000, U at 200, 400 and 600 for occupied domains, and final native U, k and ε or ω by nearest cell in empty domains. It identifies roof and floor faces geometrically and checks distance, x, owner U and wall viscosity. This second implementation checks data extraction from a shared simulation.

## Reconstruct the evidence

All files are in the [diagnostics archive](../results/diagnostics/). Coordinates use metres. U, V and W are in m/s, k and kinematic traction in m²/s², ε in m²/s³ and ω in s⁻¹.

| File | Contents |
|---|---|
| Case JSON | Solver build, wall time, mesh summary, input hashes, bounding-message count, final residual window and flow balance, turbulence minima and wall-unit estimates or drift maxima |
| Case CSV | U, V, W and k at steps 800 and 1,000 for 181 spatial locations. Empty domains also include the approach points, with two shared locations counted once. |
| `*_early.csv` | U at steps 200, 400 and 600 for all occupied measurement locations |
| `*_native.csv` | Final fields at nine empty-domain columns from 10 to 300 mm. The dissipation column is ω for SST and ε for standard k–ε. |
| `*_wall.csv` | Centreline face inputs for both final checkpoints. See the [wall estimator](REPRODUCE_031.md#evidence-and-units). |
| `*_paired.csv` | 186 IDs with measurements, empty and occupied values, occupied minus empty response, and occupied minus measured residual for each field |
| [approach.csv](../results/diagnostics/approach.csv) | Measured, discretely imposed and reconstructed U and k at 17 heights. The imposed values interpolate the prescribed inlet face centres to the measurement heights. |
| [summary.json](../results/diagnostics/summary.json) | Recomputed comparisons including the old references. Percent values have a _pct suffix. Other normalized errors and changes use fractions. The 10 and 100 keys denote plane heights in mm. |

Flow is along +x. The building centre is at x = y = 0. Signed U errors use a reference speed of 4.491 m/s. Average absolute errors within a shared coordinate before averaging over locations. Use the same velocity scale for V and W and its square for k. See the [comparison definitions](PROTOCOL_03.md#comparison) for the wake extent.

For drift, the first x column, last column upstream of zero and final column are sampled at the first, central and last lateral positions. The 14-cell lower grid has 26 native levels in the scoring band and the 28-cell grid has 39. Peak drift can therefore occur at different heights. For an equal-height comparison use the same 17 centreline measurements. The SST inlet uses the [existing conversion](REPRODUCE_031.md#geometry-and-physics). The equilibrium control specifies constant k and an analytic log-law U. Both retain the original 0.1 mm roughness length.
