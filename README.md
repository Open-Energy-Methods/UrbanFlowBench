# UrbanFlowBench

Can a steady RANS model selected on one isolated building predict pedestrian wind speeds among neighbouring buildings?

**v0.3.5 · Does sampling at three stations explain the turbulence deficit?** At 20 mm above the floor, simulated turbulent kinetic energy in the main case was 32.86% below the tunnel reference at the centre and 33.65% below it using the three-station average. At roof height the average differed from the centre by only 0.98%, even though the end-to-end change reached 12.90% of the centre value.

[Three-station results](docs/RESULTS_035.md) · [Frozen scope](docs/PROTOCOL_035.md) · [Reproduce the analysis](docs/REPRODUCE_035.md) · [Study plan](docs/PLAN.md)

![Three simulated station values compared with the tunnel average at two heights](results/stations/comparison.svg)

This analysis reuses [six empty-domain solutions](docs/RESULTS_033.md). None preserved the prescribed profiles within the agreed limits. The [transport audit](docs/RESULTS_034.md) explains why spatial development matters. Only the tunnel average is available, so measured station-to-station changes remain unknown.

The [previous SST study](docs/RESULTS_032.md) found that a numerically settled solution still predicted the wrong wake direction. Model selection and independent evaluation on C and D remain on hold.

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
python stress_report.py
python stress_plot.py
python balance_report.py
python balance_plot.py
python stations_report.py
python stations_plot.py
~~~

The tests verify the seven CSVs against Zenodo checksums, audit coverage, and recompute the drift results from archived samples. Run `python audit.py` to recreate the Case A note's data and map. Run `python compare.py` to rebuild the drift plot. CI runs these offline checks. The [Linux instructions](docs/REPRODUCE_021.md) cover a single reference replay with hardware logging and the six v0.2.1 CFD runs.

## What this does not show

This benchmark explores four steady RANS models and their sensitivity to the mesh and solver settings in Case A. The empty-domain checks have yet to qualify an incident flow. Independent predictive evaluation, annual comfort estimates and design recommendations remain open. The steady model targets mean flow. Peak gusts, wind safety, code compliance and engineering sign-off are outside scope.

## Licence and contributions

Original code uses the [MIT licence](LICENSE). AIJ datasets and their derived measurement summaries retain [CC BY 4.0 attribution](data/README.md). AI tools contributed to the study design, implementation, automated runs, analysis and documentation. Independent review of the modelling choices is pending.
