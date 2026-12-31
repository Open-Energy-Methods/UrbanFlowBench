# v0.9 · Pedestrian wind explorer and engineering report

[Download the offline package](https://github.com/Open-Energy-Methods/UrbanFlowBench/raw/refs/heads/main/docs/UrbanFlowBench-v0.9.zip) · [PDF](UrbanFlowBench-report.pdf) · [Text report](ENGINEERING_REPORT.md) · [Source data](../data/README.md)

Extract the ZIP and open **UrbanFlowBench.html** in a browser with JavaScript enabled. The HTML embeds all the plotted measurements and simulation results. Only the links to the repository and the original datasets require internet access.

## Try three comparisons

1. **Interventions.** Start at 22.5° with the podium. Squares mark the four frontage probes. The circle around ID 58 identifies the largest outside rise. Switch layouts to follow that same probe, or use the ID link in the screen to jump to each layout’s largest outside rise.
2. **Array.** Choose the equal-height centre at 22.5°. Compare ID 60 with the overall result. Then select 0° to see the numerical failure. The table still exposes those observations.
3. **Isolated building.** Choose IDs 57/119. Compare the positive measured U with the negative computed U. The map averages readings at a repeated coordinate. The original error study averages their absolute errors instead.

Use the map, the probe selector, the table or the arrow keys on a focused marker. Export downloads one CSV for the selected configuration and angle with all three map quantities. The report always covers the complete study. Select **Engineering report** to print it. The PDF snapshot uses A4 paper.

## Scope of the display

| Study | Views | Locations per view | Quantity and limits |
|---|---:|---:|---|
| A · isolated building | 1 | 60 | Signed U at 10 mm on the fine measured-inlet grid. 65 readings at 60 coordinates. Inflow qualification failed. |
| C · centre building | 6 | 120 | Change from open centre at 20 mm. Two heights and three angles. The equal-height 0° run failed stability. |
| D · original district | 3 | 66 | CFD vector magnitude versus thermistor scalar speed at 5 mm. The 0° empty control failed. |
| D · interventions | 6 | 66 | Three layouts against matched baselines at two angles. All eight solves passed numerical checks. All three layouts failed the combined design screen. |

The 1,374 plotted rows include repeated positions across views. Marker colours represent discrete samples. The plan view uses model dimensions, shows the sampled area and leaves unsampled locations blank. The original district and intervention grids differ. The layout hatch shows the addition in plan. The canopy is overhead. Model-scale coordinates are shown in millimetres and exported in metres. Speeds are in m/s. Case C angles point towards −y from +x, and Case D angles towards +y.

The [sensitivity results](RESULTS_08.md) limit the scope of any ranking. The [synthetic climate examples](RESULTS_07.md) establish the calculation only. No site estimate, safety decision or construction recommendation follows. No new flow solutions were run for v0.9.

## Rebuild and verify

The [input manifest](../web/inputs.json) pins 16 files to [v0.8 evidence](https://github.com/Open-Energy-Methods/UrbanFlowBench/commit/95d8dcf71109b4582b0071e2b700cbfa078db1fe). The builder checks their SHA-256 values before using them. The viewer and report share this source. Edit [viewer.py](../viewer.py), [engineering.py](../engineering.py) or the [web templates](../web) and regenerate the HTML and Markdown with Python 3.12.

~~~sh
python viewer.py
python -m unittest discover -s tests -p test_viewer.py -v
git diff --exit-code -- docs/UrbanFlowBench.html docs/ENGINEERING_REPORT.md
~~~

The [browser check](../web/check_browser.py) uses a separate test environment with Chrome. It checks all 16 configurations and 48 map states, compares the exported numeric rows, exercises keyboard selection, checks widths of 320, 390 and 1,360 pixels and prints the two-page report. CI retains its previews for seven days. The reviewed PDF and ZIP are committed separately so their availability is independent of CI retention.

~~~sh
python -m pip install playwright==1.52.0 pypdf==5.5.0
python web/check_browser.py /tmp/urbanflow-preview
~~~

The [reviewed print run](https://github.com/Open-Energy-Methods/UrbanFlowBench/actions/runs/52923605691) used the same HTML as this package. Chrome can vary PDF metadata, fonts and timestamps. After inspecting a replacement print, copy the approved PDF to docs/UrbanFlowBench-report.pdf and run the following commands. The tests compare the extracted contents of the ZIP with both published files.

~~~sh
python web/package_viewer.py
python -m unittest discover -s tests -v
~~~

The [next stage](PLAN.md) is v1.0 release preparation and archiving.
