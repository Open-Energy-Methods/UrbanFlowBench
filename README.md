# UrbanFlowBench

Can a steady RANS model selected on one isolated building predict pedestrian wind speeds among neighbouring buildings?

**First milestone · Case A measurement audit.** The repository currently reproduces a wind-tunnel data check and a sample map. OpenFOAM simulations, comparisons with predictions and pedestrian comfort estimates are pending.

![Measured streamwise velocity ratio around half of the Case A building, with repeated points circled](docs/measurements.svg)

At 10 mm above the tunnel floor the streamwise velocity reverses at some points downstream. A comparison based on speed alone would hide this reversal. The plot uses signed mean U divided by the measured approach velocity at 10 mm. It shows only the sampled side of the building. The footprint assumes the centre of its base is the origin.

## Reproduce the audit

Run from the repository root with Python 3.12. All inputs are included. The Python standard library is sufficient.

~~~sh
python -m unittest discover -s tests -v
python audit.py --check
~~~

Run `python audit.py` to regenerate the [audit summary](docs/audit.json) and plot. The check command fails if the outputs differ. The two original CSVs retain their published byte sequences, including line endings.

## Evidence

- 24 approach heights, including a mean speed of 4.491 m/s at roof height.
- 186 measurement IDs at 181 distinct coordinates. Five locations have two observations each. Both survive in the source files.
- [Technical note](docs/CASE_A.md) covers the measurement definitions, repeated locations, and limitations.
- [Study design](docs/PLAN.md) separates model selection on A from evaluation on C and D.

## Sources and authorship

The [data attribution](data/README.md) lists the original researchers and licences. The measurement files are from AIJ, and the plot and summary are derived from those files. AI assistance was used to prepare the initial code, checks and documentation.
