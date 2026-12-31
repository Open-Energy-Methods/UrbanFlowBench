# UrbanFlowBench

## When does steady RANS improve on a no-change prediction of pedestrian wind?

**[Read the research paper · PDF](paper/UrbanFlowBench-v1.0.0.pdf)** · [Manuscript with figures](paper/manuscript.md) · [Release and downloads](https://github.com/Open-Energy-Methods/UrbanFlowBench/releases/tag/v1.0.0) · [Reproduce the study](release/README.md)

UrbanFlowBench compares steady CFD with three AIJ wind-tunnel datasets. In the nine-position building array the model beat a prediction of zero change in **two of six** comparisons. Both involved the double-height centre at oblique angles. Mean absolute error fell by 41.1% at 22.5° and 41.4% at 45°. One of the other four runs failed numerical checks.

The eight-page working paper is the main v1.0.0 report. It presents the methods, results, discussion, limitations and references. The incident-flow tests remain unsuccessful, so the comparisons are exploratory. [Cite the software](CITATION.cff) and [credit the original data](release/ATTRIBUTION.md).

## Explore the results · v0.9

**[Download the interactive dashboard and PDF](https://github.com/Open-Energy-Methods/UrbanFlowBench/raw/refs/heads/main/docs/UrbanFlowBench-v0.9.zip)** · [Read the two-page report](docs/UrbanFlowBench-report.pdf) · [Text version](docs/ENGINEERING_REPORT.md) · [Rebuild and verify](docs/RESULTS_09.md)

Extract the ZIP and open **UrbanFlowBench.html** in a browser. No installation, server or internet connection is needed for the maps, CSV exports or report. The source links open GitHub.

Start with the podium at 22.5°. At probe 58, speed rose from 0.473 to 2.973 m/s while the mean at the four frontage probes fell 28.8%. Switch to the canopy or windbreak to compare the same point. All 16 views include a probe table, units and the relevant failed checks.

## Which comparisons hold up?

**v0.8 · Sensitivity checks.** The podium gave the lowest mean wind speed at the target frontage even after dropping any one probe. It also produced the largest local speed increase elsewhere at both wind angles. No layout passed every check.

[Robustness results](docs/RESULTS_08.md) · [Retrospective protocol](docs/PROTOCOL_08.md) · [Reproduction](docs/RESULTS_08.md#reproduce-the-results) · [Roadmap to v1.0](docs/PLAN.md)

![Probe sensitivity of target speed and maximum local increases across 62 outside locations](results/uncertainty/tradeoffs.svg)

In Case C both taller-centre CFD wins survived every single-location omission. One equal-height comparison changed sign. The [Case A ranking](results/uncertainty/case_a_ranks.csv) changed by region. These findings support specific comparisons only.

The [release guide](release/README.md) connects each figure and table to its inputs. The [study plan](docs/PLAN.md) records the stopping rules.

## Wind climate and comfort

**v0.7 · How often would the wind exceed 5 m/s?** Three synthetic climates with the same speed and direction totals gave **1%, 6% and 11%** exceedance. The difference came from which direction carried the faster winds.

[Wind weighting and coverage](docs/RESULTS_07.md) · [Frozen protocol](docs/PROTOCOL_07.md) · [Reproduction](docs/RESULTS_07.md#reproduce-the-results) · [Roadmap to v1.0](docs/PLAN.md)

![Three synthetic wind pairings and the 700 hours without a matching Case D direction](results/climate/pairing.svg)

The two simulated directions leave 700 of 1,000 synthetic hours unresolved at each probe. **Annual comfort grades are withheld.**

## Case D · changes around the tower

**v0.6 · Can a sheltered frontage shift wind exposure elsewhere?** The modelled podium reduced mean speed at four target probes by 28.8% and 33.1% for the two wind directions. Elsewhere, 14 of 62 locations per angle exceeded the study’s limit on local increases. None of the three interventions met every screening criterion.

[Intervention results](docs/RESULTS_06.md) · [Frozen protocol](docs/PROTOCOL_06.md) · [Reproduction](docs/REPRODUCE_06.md) · [Roadmap to v1.0](docs/PLAN.md)

![Canopy, windbreak and podium speed changes at two angles. Rings indicate a new hotspot or excessive local increase outside the target.](results/interventions/changes.svg)

All eight OpenFOAM runs passed the numerical checks. The interventions are hypothetical. The two directions and coarse mesh support an exploratory comparison only.

## Case D · tower in a low-rise district

**v0.5 · Case D complete.** In a wind-tunnel district with a tower and 82 low buildings, the model reproduced the streamwise flow direction at **28 of 33** split-fibre locations. It underestimated mean thermistor speed at all three angles. All three district runs and two of three empty controls passed their numerical checks.

[District results](docs/RESULTS_05.md) · [Frozen method](docs/PROTOCOL_05.md) · [Reproduction](docs/REPRODUCE_05.md) · [Roadmap to v1.0](docs/PLAN.md)

![Pedestrian speed around the high-rise at three wind angles, with tunnel and CFD results and signed differences](results/district/speeds.svg)

At 45° the model and thermistor identified the same fastest sampled location. The measured scalar speed was 6.366 m/s and the magnitude of the mean CFD velocity was 5.584 m/s. The [instrument comparison](docs/RESULTS_05.md#where-the-instruments-overlap) shows why the distinction matters. Inlet drift, coarse resolution and measurement differences limit predictive use.

## Case C · building arrays

**v0.4 · Case C complete.** The model beat a prediction of no change in **two of six** comparisons. Both involved a centre building twice as tall as its neighbours, at 22.5° and 45°. In those two configurations it reduced the mean absolute error in the speed change by about 41%.

[Case C results](docs/RESULTS_04.md) · [Frozen method](docs/PROTOCOL_04.md) · [Reproduce the study](docs/REPRODUCE_04.md) · [Roadmap to v1.0](docs/PLAN.md)

![Measured and modelled speed changes from the open centre at 120 locations for each height and wind direction](results/array/changes.svg)

The twelve OpenFOAM runs cover nine building configurations and three empty controls. Eleven passed the numerical checks. The equal-height run at 0° failed the velocity stability limit. Across all 1,080 readings, mean absolute discrepancy was 0.469 m/s. The tunnel measured mean scalar speed while the simulation supplied the magnitude of mean velocity. Substantial drift in the empty controls still blocks predictive use.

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
| [D · urban high-rise](results/coverage.json) | 33 hot-wire records and 198 thermistor readings after missing-value masking | [Instrument comparisons complete](docs/RESULTS_05.md) |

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
python district_report.py
python district_plot.py
python intervention_report.py
python intervention_plot.py
python climate_report.py
python climate_plot.py
python uncertainty_report.py
python uncertainty_plot.py
python viewer.py
~~~

The tests verify the seven CSVs against Zenodo checksums, audit coverage, and recompute the drift results from archived samples. Run `python audit.py` to recreate the Case A note's data and map. Run `python compare.py` to rebuild the drift plot. CI runs these offline checks. The [Linux instructions](docs/REPRODUCE_021.md) cover a single reference replay with hardware logging and the six v0.2.1 CFD runs.

## What this does not show

This benchmark explores four steady RANS models and their sensitivity to the mesh and solver settings in Case A. The empty-domain checks have yet to qualify an incident flow. Case C and D results are exploratory. Annual comfort estimates and design recommendations remain open. The steady model targets mean flow. Peak gusts, wind safety, code compliance and engineering sign-off are outside scope.

## Licence and contributions

Original code uses the [MIT licence](LICENSE). AIJ datasets and their derived measurement summaries retain [CC BY 4.0 attribution](data/README.md). AI tools contributed to the study design, implementation, automated runs, analysis and documentation. Independent review of the modelling choices is pending.
