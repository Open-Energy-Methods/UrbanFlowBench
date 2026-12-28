# UrbanFlowBench

Can a steady RANS model selected on one isolated building predict pedestrian wind speeds among neighbouring buildings?

**v0.3.2 · The SST solver settled with first-order upwind and still predicted the wrong flow direction.** At the last wake probe, the wind tunnel measured +1.39 m/s and the upwind run predicted −0.31 m/s. Lowering equation relaxation alone left a 51.79% change in streamwise velocity between the last two checkpoints, relative to the roof-height approach speed.

![Velocity stability across iterations compared with the measured downstream flow](results/diagnostics/comparison.svg)

[Results and inlet profiles](docs/RESULTS_032.md) · [Frozen protocol](docs/PROTOCOL_032.md) · [Reproduce the eight runs](docs/REPRODUCE_032.md) · [Study plan](docs/PLAN.md)

The upwind scheme adds numerical diffusion. Its numerical pass leaves the wake error and incoming turbulence unresolved. Model selection and transfer to C and D remain on hold.

Previous studies cover the [pilot](docs/PILOT.md), [3D inlet checks](docs/RESULTS_02.md), [grid and dissipation study](docs/RESULTS_021.md), [12-run building and inlet comparison](docs/RESULTS_03.md) and [four-model wake study](docs/RESULTS_031.md).

## Wind-tunnel evidence

![Measured signed streamwise velocity ratio, with repeated locations circled](docs/measurements.svg)

At 10 mm above the tunnel floor the streamwise flow reverses at some points downstream. A speed-only comparison would hide this reversal. The plot and Case A score both use the measured approach speed at roof height, U_H = 4.491 m/s, as denominator. The map shows the sampled side of the building and uses its base centre as the origin.

| Case | Measurements included | Role |
|---|---|---|
| [A · isolated block](docs/CASE_A.md) | 24 approach heights and 186 spatial readings at 181 locations. The k check covers all 210 rows. | Model selection |
| [C · 3 × 3 blocks](results/coverage.json) | 1,080 scalar readings over three centre heights and three directions | Reserved for evaluation |
| [D · urban high-rise](results/coverage.json) | 33 hot-wire records and 198 thermistor readings after missing-value masking | Reserved for evaluation |

## Reproduce the checks

Python 3.12 and the standard library suffice for the offline tests. Run from the repository root.

~~~sh
python -m unittest discover -s tests -v
python audit.py --check
python transport.py
python transport_plot.py
python sensitivity_report.py
python sensitivity_plot.py
python building_report.py
python building_plot.py
python wake_report.py
python wake_plot.py
python diagnostics_report.py
python diagnostics_plot.py
~~~

The tests verify the seven CSVs against Zenodo checksums, audit coverage, and recompute the drift results from archived samples. Run `python audit.py` to recreate the Case A note's data and map. Run `python compare.py` to rebuild the drift plot. CI runs these offline checks. The [Linux instructions](docs/REPRODUCE_021.md) cover a single reference replay with hardware logging and the six v0.2.1 CFD runs.

## What this does not show

This benchmark explores four steady RANS models and their sensitivity to the mesh and solver settings in Case A. The empty-domain checks have yet to qualify an incident flow. Independent predictive evaluation, annual comfort estimates and design recommendations remain open. The steady model targets mean flow. Peak gusts, wind safety, code compliance and engineering sign-off are outside scope.

## Licence and contributions

Original code uses the [MIT licence](LICENSE). AIJ datasets and their derived measurement summaries retain [CC BY 4.0 attribution](data/README.md). AI tools contributed to the study design, implementation, automated runs, analysis and documentation. Independent review of the modelling choices is pending.
