# UrbanFlowBench

How well does a steady RANS baseline studied on an isolated building reproduce pedestrian wind speeds among neighbouring buildings?

**v0.4 · Case C complete.** The model beat a prediction of no change in **two of six** comparisons. Both involved a centre building twice as tall as its neighbours, at 22.5° and 45°. In those two configurations it reduced the mean absolute error in the speed change by about 41%.

[Case C results](docs/RESULTS_04.md) · [Frozen method](docs/PROTOCOL_04.md) · [Reproduce the study](docs/REPRODUCE_04.md) · [Roadmap to v1.0](docs/PLAN.md)

![Measured and modelled speed changes from the open centre at 120 locations for each height and wind direction](results/array/changes.svg)

The twelve OpenFOAM runs cover nine building configurations and three empty controls. Eleven passed the numerical checks. The equal-height run at 0° failed the velocity stability limit. Across all 1,080 readings, mean absolute discrepancy was 0.469 m/s. The tunnel measured mean scalar speed while the simulation supplied the magnitude of mean velocity. Substantial drift in the empty controls still blocks predictive use.

**Next is v0.5, the Case D district.** Check the geometry, coordinate frame and instruments before scoring. The Case A inlet search is closed.

## Case A background

The [seven neutral-layer tests](docs/RESULTS_037.md) showed that a local wall correction could pass its own checks while the approach profile remained outside the limits. Even the best constant k would miss the measured extremes by 24.60% at a 20% limit.

The [inlet distance and ceiling tests](docs/RESULTS_036.md) showed that much of the difference between simulated profiles disappeared when compared at the same distance from the inlet.

The [inlet study](docs/RESULTS_033.md) found persistent turbulence errors. The [transport audit](docs/RESULTS_034.md) showed why the approach flow changes downstream. The [three-station comparison](docs/RESULTS_035.md) showed how averaging can hide that development.

The [previous SST study](docs/RESULTS_032.md) found that a numerically settled solution still predicted the wrong wake direction. No model qualified for predictive use.

Previous studies cover the [pilot](docs/PILOT.md), [3D inlet checks](docs/RESULTS_02.md), [grid and dissipation study](docs/RESULTS_021.md), [12-run building and inlet comparison](docs/RESULTS_03.md) and [four-model wake study](docs/RESULTS_031.md).

## Wind-tunnel evidence

![Measured signed streamwise velocity ratio, with repeated locations circled](docs/measurements.svg)

At 10 mm above the tunnel floor the streamwise flow reverses at some points downstream. A speed-only comparison would hide this reversal. The plot and Case A score both use the measured approach speed at roof height, U_H = 4.491 m/s, as denominator. The map shows the sampled side of the building and uses its base centre as the origin.

| Case | Measurements included | Role |
|---|---|---|
| [A · isolated block](docs/CASE_A.md) | 24 approach heights and 186 spatial readings at 181 locations. The k check covers all 210 rows. | Closure comparison complete |
| [C · 3 × 3 blocks](results/coverage.json) | 1,080 scalar readings over three centre heights and three directions | [Exploratory comparison complete](docs/RESULTS_04.md) |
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
python stress_report.py
python stress_plot.py
python balance_report.py
python balance_plot.py
python stations_report.py
python stations_plot.py
python development_report.py
python development_plot.py
python neutral_report.py
python neutral_plot.py
python array_report.py
python array_plot.py
~~~

The tests verify the seven CSVs against Zenodo checksums, audit coverage, and recompute the drift results from archived samples. Run `python audit.py` to recreate the Case A note's data and map. Run `python compare.py` to rebuild the drift plot. CI runs these offline checks. The [Linux instructions](docs/REPRODUCE_021.md) cover a single reference replay with hardware logging and the six v0.2.1 CFD runs.

## What this does not show

This benchmark explores four steady RANS models and their sensitivity to the mesh and solver settings in Case A. The empty-domain checks have yet to qualify an incident flow. The Case C results are exploratory. Annual comfort estimates and design recommendations remain open. The steady model targets mean flow. Peak gusts, wind safety, code compliance and engineering sign-off are outside scope.

## Licence and contributions

Original code uses the [MIT licence](LICENSE). AIJ datasets and their derived measurement summaries retain [CC BY 4.0 attribution](data/README.md). AI tools contributed to the study design, implementation, automated runs, analysis and documentation. Independent review of the modelling choices is pending.
