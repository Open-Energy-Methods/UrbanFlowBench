# UrbanFlowBench

Can a steady RANS model selected on one isolated building predict pedestrian wind speeds among neighbouring buildings?

**v0.1 · Measurement audit and empty-domain pilot.** A finer mesh near the floor reduced the peak drift in turbulent dissipation from 17.40% to 8.25%. The inlet still underestimates measured turbulent kinetic energy at roof height by 68%. The next decision is how to represent the measured inflow before simulating a building.

![Effect of vertical spacing on turbulent dissipation drift](results/drift.svg)

[OpenFOAM pilot and run instructions](docs/PILOT.md) · [Study plan](docs/PLAN.md) · [Measurement sources](data/README.md)

## Wind-tunnel evidence

![Measured signed streamwise velocity ratio, with repeated locations circled](docs/measurements.svg)

At 10 mm above the tunnel floor the streamwise flow reverses at some points downstream. A speed-only comparison would hide this reversal. The plot and proposed Case A score both use the measured approach speed at roof height, U_H = 4.491 m/s, as denominator. The map shows the sampled side of the building and assumes its base centre is the origin.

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
~~~

The tests verify the seven CSVs against Zenodo checksums, audit coverage, and recompute the drift results from archived samples. Run `python audit.py` to recreate the Case A note's data and map. Run `python compare.py` to rebuild the drift plot. CI runs these offline checks. The [Linux instructions](docs/PILOT.md) reproduce the separate solver runs.

## What this does not show

This learning benchmark covers a tutorial and two-dimensional empty-domain tests. The building flow shown above comes from wind-tunnel measurements. Building CFD, independent predictive evaluation, annual comfort estimates and design recommendations remain open. The steady model targets mean flow. Peak gusts, wind safety, code compliance and engineering sign-off are outside scope.

## Licence and contributions

Original code uses the [MIT licence](LICENSE). AIJ datasets and their derived measurement summaries retain [CC BY 4.0 attribution](data/README.md). AI tools contributed to the study design, implementation, automated runs, analysis and documentation. Independent review of the modelling choices is pending.
