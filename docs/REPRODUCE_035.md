# Reproduce the three-station comparison

## Offline

Run from the repository root with Python 3.12. All scripts use the standard library.

~~~sh
python -m unittest discover -s tests -v
python stations_report.py
python stations_plot.py
git diff --exit-code -- results/stations/
~~~

CI runs these checks without launching OpenFOAM. The [plan](../experiments/protocol_035.json) fixes the stations, steps, fields and heights. Each of the six native CSVs in [results/stations](../results/stations/) contains 288 rows, with six streamwise columns, one lateral index and 48 vertical levels. The last level brackets the 300 mm observation. Indices start at zero. Column pairs (12, 13), (20, 21), (28, 29) straddle the three planes by 20 mm on each side. The centreline is iy = 5.

The loader requires the ordered index set, finite positive values and exact agreement with 96 previously archived cells per run for both steps. The report interpolates in x then z and checks the centre maxima against the earlier decision. The tests also compare every centre value with the v0.3.3 profiles.

## From the original serial cases

Use the six v0.3.3 case folders with both time directories retained. Set the shell variable `work` to the parent of the six folders, as in the [original solver procedure](REPRODUCE_033.md#six-fresh-empty-domain-solves).

~~~sh
set -e
out=$(mktemp -d)
python stations_report.py --extract "$work" --archive "$out"
python stations_plot.py --archive "$out"
python stations_verify.py "$work" --archive "$out"
diff -qr results/stations "$out"
~~~

The extraction checks input hashes, model settings, mesh cell positions, inlet values and historical overlap. Exact equality is intended for the saved fields. A new realization may fail the overlap check because of last-digit differences. Inspect such differences against the earlier run before using a new realization.

The separate verification script reads the original mesh points and iteration 1600 scalar and velocity fields. It interpolates vertically in each column first and uses equal weights at the intervening face. It checks all 6 × 3 × 17 × 3 final samples. Its relative tolerance of 10⁻⁸ tests agreement between interpolation implementations only.

## Reading the outputs

- `profiles.csv` has 306 rows. Each reports the three final station values, their mean and, for U and k, the tunnel comparison. The iteration columns give the signed change with largest magnitude among stations for that row and its x location. Changes use the earlier step as denominator.
- `summary.json` retains signed extrema, magnitudes and locations. End-to-end and mean shifts use centre values as denominators. Tunnel errors and changes in those errors use the observed value. MAPE is the equally weighted mean absolute percentage error over heights.
- `comparison.svg` shows stress18 at 20 and 160 mm. See the [technical note](RESULTS_035.md) for all six outcomes and limitations.
