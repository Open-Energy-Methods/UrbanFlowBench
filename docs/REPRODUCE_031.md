# Reproduce the four-model wake study

## Offline

From the repository root use Python 3.12. The standard library suffices to check the archive and rebuild the tables and figures.

~~~sh
python -m unittest discover -s tests -v
python wake_report.py
python wake_plot.py
git diff --exit-code -- results/wake
~~~

The tests regenerate the input dictionaries, check their hashes, test the wall sign convention and rescore archived samples. GitHub CI runs these checks. Full field extraction requires fresh solves.

## Eight serial OpenFOAM cases

Use the [Linux environment](REPRODUCE_02.md#new-cfd-runs) for OpenCFD v1912 patch 200626. Set aside about 2 GB. Run each case in a new directory. The loop below runs sequentially. The published runs used eight overlapping processes on a Debian 13 execution host, so wall times will differ.

~~~sh
work=$(mktemp -d)
python -c 'from wake import CASES; print(*("_".join(c) for c in CASES), sep="\n")' > "$work/cases"
while read -r name
do
    python wake.py "$work" "$name" || exit 1
done < "$work/cases"
python wake_extract.py "$work" --archive "$work/scored"
python wake_report.py --archive "$work/scored"
python wake_plot.py --archive "$work/scored"
diff -u results/wake/summary.json "$work/scored/summary.json"
~~~

The medium and fine reference profiles come from the committed v0.3 archive. Inspect changes to residuals, numerical flags, wall sign changes and comparison metrics before interpreting any platform differences.

### Optional cross-check

With NumPy and SciPy installed, run the following command after extraction.

~~~sh
python scripts/check_case_a.py "$work" --wake --archive "$work/scored"
~~~

This second code path reconstructs cell centres from six face centres and samples raw U, V, W and k through SciPy. It selects wall faces by physical location and checks their x coordinates, wall distances, adjacent velocities and patch viscosities separately from the structured grid indexing. Both checks use the same numerical fields.

## Geometry and physics

The [fixed matrix](../experiments/protocol_031.json) preserves the 80 × 80 × 160 mm building and outer boundaries. The 66 × 35 × 36 grid has 83,160 cells empty and 81,886 occupied. It preserves the medium y grid and ground-to-roof levels. The roof has 13 streamwise cells instead of seven. Twenty-five cells cover the first 280 mm downstream and 12 cover the first 120 mm above the roof. Farther downstream and aloft, grading expands the mesh. The largest aspect ratio is 36.53. This coupled refinement changes more than one direction.

The OpenFOAM RAS names are kEpsilon, realizableKE, RNGkEpsilon and kOmegaSST. The first three use identical initial fields and boundary data. SST uses ω = ε/(0.09 k) in s⁻¹ for the interior and inlet, omegaWallFunction on both walls and the same numerical settings for ω as for ε. All use nutkAtmRoughWallFunction on the floor, nutkWallFunction on the building, kqRWallFunction for k and a fixed roughness length of 0.1 mm on the floor. No roughness was inferred from building data.

## Evidence and units

- Each [case CSV](../results/wake/) stores physical coordinates and two checkpoints. Each JSON stores solver build, timing, input fingerprints, mesh statistics, bounding-message count, residuals, flow balance and turbulence minima. The building wall-unit estimates use adjacent k as in [v0.3](REPRODUCE_03.md). They are diagnostics only.
- Each paired CSV retains 186 IDs and all five repeated locations. It contains observed, empty and occupied values, occupied minus empty response, and occupied minus observation error. Use m/s for velocity and m²/s² for k.
- The [summary](../results/wake/summary.json) uses fractions for error, checkpoint, flux and spread metrics. Drift and reconstruction keys ending in _pct use percent. The last drift variable is ω in SST and ε elsewhere. The approach table gives the [17 shared levels](../results/wake/approach.csv). The nine native profiles cover 10–300 mm at three x stations and three lateral columns.
- Wall input files retain distance in metres, adjacent U and boundary turbulent viscosity in m²/s. The [traction table](../results/wake/traction.csv) uses the sign of the fluid traction on the wall. For a stationary planar no-slip wall on this orthogonal grid, use (ν + ν_t,wall) U_cell / d in m²/s². The standalone v1912 function-object postprocessor failed with an I/O error on this host. These estimates come directly from the saved fields. They are sensitive to near-wall resolution and wall treatment.
- The [SST map](../results/wake/sst.svg) shows changes in signed U as absolute differences divided by U_H at the two measured planes.
- The [wall figure](../results/wake/shear.svg) shows individual wall faces through x = 500 mm. All changes to the outlet are retained in the summary. Separation is a positive-to-negative transition in x, return is negative-to-positive. Exact zero samples are reported separately. A first face already in reverse flow gives no upstream bracket.
