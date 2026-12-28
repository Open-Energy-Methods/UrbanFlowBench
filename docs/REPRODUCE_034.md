# Reproduce the parallel-flow and transport audit

From the repository root with Python 3.12 and the standard library, run

~~~sh
python -m unittest discover -s tests -v
python balance_report.py
python balance_plot.py
git diff --exit-code -- results/balance/
~~~

The offline checks use [the archived stencils](../results/balance/) and [frozen settings](../experiments/protocol_034.json). CI also regenerates every earlier comparison. No solver is required for this step.

## Re-extract the stencil from serial fields

Use the original six case directories with time 1600 retained, or follow [the v0.3.3 solver instructions](REPRODUCE_033.md#six-fresh-empty-domain-solves) to create them. Set the shell variable `work` to the parent of the case directories as in those instructions.

~~~sh
set -e
out=$(mktemp -d)
python balance_data.py "$work" --archive "$out"
python balance_report.py --archive "$out"
python balance_plot.py --archive "$out"
diff -qr results/balance "$out"
~~~

The extractor checks input fingerprints, complete logs, coefficients, viscosity, face orientation and agreement at overlapping published probes. It expects the original serial ASCII layout. Exact comparison is intended for the archived fields. A fresh solve can differ in the last digits and trigger the overlap check. Investigate differences against the v0.3.3 data before using another realization.

## Evidence layout

Each file uses zero-based indices in the 62 × 11 × 82 mesh. Each run contributes 380 cells and 425 unique internal faces, including neighbours of the 94 evaluation cells. The two central columns are ix = 20 and 21 with iy = 5. The extraction verifies the owner and neighbour indices for each face against the mesh.

- `*_cells.csv` contains U, V, W (m/s), k (m²/s²), ε (m²/s³) and νₜ (m²/s).
- `*_faces.csv` identifies the cell on the lower-index side and the axis (0, 1, 2 for x, y, z). Positive φ is volume flow in m³/s towards the next index.
- `summary.json` contains the shear comparison, analytical controls, parallel inlets by subdivision factor and final budgets by run. The shear prescription uses the historical key `equilibrium`. Each band includes its actual faces and cell count. `mean_sink` is the volume-averaged destruction rate in m²/s³ for k or m²/s⁴ for ε. Other equation terms are dimensionless fractions of integrated destruction. Multiply by 100 for percentages. Subtract the `adv_*` or `up_*` values in the balance. The results table shows those contributions after subtraction.
- `budget.svg` is generated from the JSON. The stress fits use equal weight at each legible measurement height.

See [the findings and limitations](RESULTS_034.md) for interpretation.
