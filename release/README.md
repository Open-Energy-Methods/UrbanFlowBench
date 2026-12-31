# UrbanFlowBench 1.0.0 · release guide

The [research manuscript](../paper/UrbanFlowBench-v1.0.0.pdf) is the principal report. The Markdown [source](../paper/manuscript.md) is readable on GitHub. The [viewer package](../docs/UrbanFlowBench-v0.9.zip) and [brief](../docs/UrbanFlowBench-report.pdf) retain their tested v0.9 labels. This release adds synthesis and packaging to the [frozen evidence](https://github.com/Open-Energy-Methods/UrbanFlowBench/tree/8401f9e955b7dd9cc4534b2142c15fa5843f724a). It adds no simulations or new fitted parameters.

## Reproduce the analysis

From the repository root or the extracted release folder, use Python 3.12. The offline checks need only the standard library. Run the verification before and after the replay to detect changes.

~~~sh
python release/check.py
python -m unittest discover -s tests
python release/replay.py
python release/check.py
~~~

The [manifest](manifest.sha256) covers all files in the release tree except itself. The checker verifies each SHA-256 digest and the source digests for the eight AIJ files. In a checkout it also checks the Git index for omissions. In a source ZIP it ignores unrelated extra files. These digests check consistency with the distributed manifest. Obtain the release from the project repository.

The replay recalculates metrics and maps from archived samples. Browser and solver tests are separate. New OpenFOAM v1912 runs require external software and substantial computation. The full-volume fields and raw solver logs are not in the archive. For a solver rerun use the original instructions for [inflow](../docs/REPRODUCE_02.md), [Case A](../docs/REPRODUCE_03.md), [closures](../docs/REPRODUCE_031.md), [Case C](../docs/REPRODUCE_04.md), [Case D](../docs/REPRODUCE_05.md) and [interventions](../docs/REPRODUCE_06.md). The [viewer note](../docs/RESULTS_09.md) documents the Chrome tests and print workflow.

## Trace the paper

| Manuscript item | Archived evidence |
|---|---|
| Figure 1 · geometry | [Case A dimensions](../docs/PROTOCOL_03.md), [Case C array](../docs/PROTOCOL_04.md), [Case D geometry](../results/district/buildings.csv) |
| Table 1 · approach flow | [Empty-domain decisions](../results/transport/decision.json) |
| Figure 2 · wake | [Measured inlet](../results/building/fine_measured_paired.csv), [equilibrium](../results/building/fine_equilibrium_paired.csv) |
| Table 2 and Figure 3 · array | [Changes](../results/array/changes.csv), [omissions](../results/uncertainty/array_omissions.csv) |
| Instrument comparisons | [District summary](../results/district/summary.json), [matched instruments](../results/district/wire.csv) |
| Figure 4 and Table 3 · tower | [Intervention pairs](../results/interventions/changes.csv), [screen and margins](../results/uncertainty/outside_margins.csv) |
| Annual coverage | [Synthetic distributions](../results/climate/joint.csv), [bounds](../results/uncertainty/climate_pairs.csv) |

The [paper tests](../tests/test_manuscript.py) recalculate the three numeric tables and selected headline values. To rebuild the PDF and SVG figures, install ReportLab 4.4.10 in a separate Python environment. Use Liberation 2.1.5 fonts in /usr/share/fonts/truetype/liberation or set LIBERATION_FONTS to their directory. Font or library changes can alter the typesetting.

~~~sh
python -m pip install reportlab==4.4.10
python paper/build.py
~~~

## Citation and archive status

Sivaprasadan, A. (2026). *When does steady RANS improve on a no-change prediction of pedestrian wind?* UrbanFlowBench, working paper, v1.0.0. See the [versioned release](https://github.com/Open-Energy-Methods/UrbanFlowBench/releases/tag/v1.0.0), [software citation](../CITATION.cff) and [rights and attribution audit](ATTRIBUTION.md).

A GitHub tag and a repository DOI are separate records. This snapshot makes no assertion of a registered project DOI. The Zenodo identifiers in the manuscript refer to the three source datasets. Check the release page for any subsequent archival record. Do not reuse the dataset identifiers to cite this software.
