# Reproduce the Case A inlet qualification

## Offline results

Use Python 3.12 from the repository root. The standard library suffices.

~~~sh
python -m unittest discover -s tests -v
python stress_report.py
python stress_plot.py
git diff --exit-code -- results/stress/
~~~

The tests regenerate input dictionaries, verify their hashes against the run records and check the interpolation, stress formulas, stencil, decision rule and figure. The report reads the [frozen settings](../experiments/protocol_033.json), the [transcribed data](../data/README.md#case-a-shear-stress) and the [v0.2 limits](../experiments/protocol.json). CI checks offline reproducibility. It does not launch a solver.

## Six fresh empty-domain solves

Use the [v0.2 Linux setup](REPRODUCE_02.md#new-cfd-runs) with serial OpenCFD v1912 patch 200626. Set aside about 2 GB. The commands below run sequentially in a fresh directory. Published cases ran concurrently, one process per case, and took 281–296 seconds each on the execution host. Timing and final digits may vary.

~~~sh
set -e
work=$(mktemp -d)
python -c 'from stress import RUNS; print(*RUNS, sep="\n")' > "$work/cases"
while read -r name
do
    python stress.py "$work" "$name"
done < "$work/cases"
python stress_report.py --extract "$work" --archive "$work/scored"
python stress_plot.py --archive "$work/scored"
diff -u results/stress/decision.json "$work/scored/decision.json"
~~~

The extractor checks regenerated input hashes, model identity, mesh and field coverage, imposed profiles, turbulence positivity, full iteration sequence and solver completion. Scoring uses the original [transport code](../transport.py). A nonzero diff warrants inspection of maxima, residuals and gate decisions. Each new decision file compares its shear10 run against the original shear5 evidence.

### Optional raw-field verification

With NumPy and SciPy installed, run the following command after extraction.

~~~sh
python scripts/check_stress.py "$work" --archive "$work/scored"
~~~

The checker derives the three physical axes from polyMesh face centres. It groups floating-point copies of a plane only if they agree with the plane median within 2 × 10⁻¹¹ m. It looks up actual field values by location, compares all 16,992 archived scalar samples and 1,800 centre-stencil values, interpolates the 102 profile points with SciPy and recomputes the stress with NumPy gradients.

## Evidence layout

- Six subdirectories of [results/stress](../results/stress/) each contain run.json, samples.csv and centre.csv. See [the v0.2 layout](REPRODUCE_02.md#evidence-layout) for field units, indices, solver records and the 472 sampled cells per checkpoint. Of those, 423 enter the native drift and stationarity checks.
- [assumptions.csv](../results/stress/assumptions.csv) stores the fitted gradient in s⁻¹, τ and k in m²/s², three ε values in m²/s³ and their ratios at all 24 approach heights. For the equilibrium formula, τ is √Cμ k. Above 600 mm the fitted log slope and last tabulated τ are held at their endpoint values, even though U is clamped. The same endpoint rule for slope and τ applies below 5 mm. There U follows the previous log extrapolation. These extensions are assumptions.
- [profiles.csv](../results/stress/profiles.csv) stores measured and reconstructed profiles, signed local errors in percent, τ input and a supplemental centre-plane stress estimate. Positive errors indicate overprediction. [decision.json](../results/stress/decision.json) includes absolute maxima, locations, numerical tests, roughness contrasts, replay agreement and the qualification decision.

### Supplementary stress estimate

For the final step, centre.csv records the two columns at x = ±0.02 m, y = 0, including one extra level on either side of the interpolation stencil. Each row gives cell indices, U and W in m/s and turbulent viscosity ν_t in m²/s. Estimate −mean(u′w′) as ν_t (∂U/∂z + ∂W/∂x). Use the local quadratic derivative on three nonuniform heights, a two-column difference for W, then average the two products and interpolate in z. This is a post-processing approximation to modelled turbulent shear stress. It excludes molecular stress and does not evaluate wall traction. It adds no acceptance criterion.
