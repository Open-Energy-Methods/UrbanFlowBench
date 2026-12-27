# Reproduce the grid and dissipation study

## Offline checks

From the repository root with Python 3.12 and the standard library, run the following.

~~~sh
python -m unittest discover -s tests -v
python transport.py
python sensitivity_report.py
python sensitivity_plot.py
git diff --exit-code -- results/transport/ results/sensitivity/
~~~

The tests regenerate all seven sets of dictionaries and initial fields and compare their SHA-256 digests with the solver inputs. They also check interpolation, differentiation, the selection rule and the archived evidence. The report reads the [original medium run](../results/transport/measured/) directly and requires that its recomputed score match v0.2 exactly. CI runs the offline checks only. A reproducible failure of a flow criterion is an expected scientific outcome.

## One run on a second machine

Use the [Linux installation and environment settings](REPRODUCE_02.md#new-cfd-runs) for OpenCFD v1912 patch 200626. Check that blockMesh, checkMesh and simpleFoam are on PATH. The following command solves the original measured medium case in a fresh directory, records local hardware and compares both checkpoints with the archive.

~~~sh
python replay.py runs/my-reference
cat runs/my-reference/replay.json
~~~

The directory must be new. It remains local under the ignored runs directory. The report records the OS, kernel, CPU model, CPU affinity count, visible memory, Python version, solver build, solver seconds, checks and maximum absolute sample differences. For a VM, these describe the guest. The command exits unsuccessfully if the input hashes, solver build or gate outcomes differ. Inspect the differences even if all three match. Matching decisions do not imply identical fields. The original run fails both drift and reconstruction. Reproducing those failures is expected.

## Repeat the six new solves

With the same environment, allow about 1 GB of free space. Each calculation uses a single serial solver process. The loop below runs them sequentially. The committed results came from overlapping processes, so timings will differ. A separate output folder protects the committed evidence.

~~~sh
work=$(mktemp -d)
for name in fine coarse shear3 shear5 smooth rough
do
    python sensitivity.py "$work" "$name" || exit 1
done
python sensitivity_report.py --extract "$work" --archive "$work/scored"
python sensitivity_plot.py --archive "$work/scored"
diff -u results/sensitivity/decision.json "$work/scored/decision.json"
~~~

The comparison uses the committed v0.2 medium reference in both cases. A nonzero diff can reflect floating-point or solver differences. Inspect the residual maxima, input hashes, worst locations and pass flags before drawing conclusions.

## Evidence layout

[Run settings](../experiments/protocol_021.json) give streamwise and lateral counts followed by the counts in the three vertical bands. See the [domain bounds and units](REPRODUCE_02.md#evidence-layout). All indices start at zero. Use `grid_for(Case.from_name(name))` from sensitivity_report.py for the sampling grid. The first, middle and last lateral columns and three longitudinal columns give nine profiles per run.

| Grid | Dimensions | Native levels in 10–300 mm | Drift probes | Total cells sampled per checkpoint |
|---|---|---:|---:|---:|
| Coarse | 46 × 9 × 62 | 36 | 324 | 362 |
| Medium | 62 × 11 × 82 | 47 | 423 | 472 |
| Fine | 82 × 13 × 106 | 61 | 549 | 612 |

- Each [run folder](../results/sensitivity/) contains run.json and samples.csv. Extra cells permit interpolation at x = y = 0. Extraction checks sampled coordinates against face connectivity, validates the inlet against the prescription and inspects the full solver logs and checkpoint fields. The full fields and logs stay in the local case directories.
- [plane.csv](../results/sensitivity/plane.csv) lists U and k at the 17 shared heights in metres. [gradients.csv](../results/sensitivity/gradients.csv) compares local secants and fitted gradients in s⁻¹, then three inlet ε estimates in m²/s³.
- [production.csv](../results/sensitivity/production.csv) gives centreline statistics for the inlet, first column, last column upstream of x = 0 and outlet-adjacent column. Bands cover 10–40, 140–180 and 10–300 mm. P and ε use m²/s³. Ratios are computed per height before aggregation, with equal weight per native level.
- [decision.json](../results/sensitivity/decision.json) stores unrounded scores, the inlet decision and absolute grid changes divided by the local measurement. CSV summaries are rounded for display.
