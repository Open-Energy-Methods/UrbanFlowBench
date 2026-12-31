# Which wind comparisons survive a change in the evidence?

**The podium gives the lowest mean wind speed at the target frontage and the largest local increases elsewhere.** Both findings hold at 22.5° and 45°. Dropping any one of the four target probes preserves the podium’s lead there. The same check reverses the order of the canopy and windbreak in one case. No intervention passes the full screening rule.

[Retrospective protocol](PROTOCOL_08.md) · [Protocol commit](https://github.com/Open-Energy-Methods/UrbanFlowBench/commit/7631b707db80026979672a7fb9f00ef6027e8fa9) · [Input checksums](../experiments/protocol_08.json) · [Results for reuse](../results/uncertainty/summary.json)

![The canopy and windbreak exchange places when a target is omitted at 45 degrees. The podium keeps the lowest target mean and produces the two largest outside increases.](../results/uncertainty/tradeoffs.svg)

## Case D · What can we rank?

Compare the three layouts at the same probes. The top panel subtracts the second layout’s mean speed from the first. At 45° the canopy is 0.086 m/s faster than the windbreak with all four targets. Omit ID 25 and it becomes 0.260 m/s slower. The probe stays in the original result. The omission shows how much its inclusion matters.

| First minus second | All four at 22.5° | All four at 45° | Range including each omission | Lower mean throughout |
|---|---:|---:|---:|---|
| Canopy − windbreak | +0.368 | +0.086 | −0.260 to +0.598 | Neither |
| Canopy − podium | +1.455 | +1.326 | +0.968 to +1.742 | Podium |
| Windbreak − podium | +1.088 | +1.240 | +0.653 to +1.806 | Podium |

All differences are in m/s. Any common nonnegative weighting of the two angles that sums to one gives a difference between the two endpoints. The podium therefore retains its lower target mean under every such mixture, for all [tested probe sets](../results/uncertainty/target_pairs.csv). This says nothing about a third direction.

The bottom panel uses the original 62 outside locations for every layout. The podium raised speed locally by as much as 2.500 and 1.932 m/s, well beyond the 0.3833 m/s limit. The largest rise was smaller for the windbreak at 22.5° and for the canopy at 45°. Looking only at the four targets would miss this trade-off.

### How close was the outside check?

At 45° the windbreak passed the local rise criterion by **0.000645 m/s** at ID 7. A change to the background grid had moved the unmodified baseline by −0.03827 m/s at this same point. The canopy also passed this one criterion narrowly. Its margin was 0.003672 m/s at ID 48, where the baseline moved by +0.01557 m/s. Neither margin supports a confident physical distinction. The paired simulations share the new grid and their errors could partially cancel.

If each computed speed changes by at most e, a speed difference changes by at most 2e. The same bound holds for a difference of means and for the change in the largest of the local rises. Half the absolute margin therefore gives a sufficient threshold for preserving the sign under strictly smaller perturbations. For the windbreak at 45° that threshold is 0.000322634 m/s using the archived speeds. We have no evidence that the actual errors stay within it. The [six margins](../results/uncertainty/outside_margins.csv) retain the original pass or fail decisions for all criteria combined.

## Case C · Does a single location decide the comparison?

For each point, subtract the CFD absolute error in the speed change from the absolute error of predicting zero change. Positive mean advantage favours CFD. Repeat the calculation 120 times per case, each time removing a different location. These are point averages, with no area weighting.

| Centre and wind | Full advantage, m/s | Range after one omission, m/s | Strict leader |
|---|---:|---:|---|
| 1D, 0° | −0.4100 | −0.4190 to −0.3982 | Excluded, failed numerical check |
| 1D, 22.5° | −0.0062 | −0.0154 to +0.0062 | Depends on sample |
| 1D, 45° | −0.0432 | −0.0560 to −0.0344 | Zero change |
| 2D, 0° | −0.0391 | −0.0513 to −0.0302 | Zero change |
| 2D, 22.5° | +0.2643 | +0.2496 to +0.2766 | CFD |
| 2D, 45° | +0.2712 | +0.2551 to +0.2867 | CFD |

For the equal-height centre at 22.5°, omitting **59, 60 or 116** individually flips the result. At ID 60 the measured change was +0.020 m/s and the model predicted −1.481 m/s. Removing it changes the mean advantage from −0.0062 to +0.0062 m/s. The two taller-centre wins at oblique angles survive all 240 individual omissions. No claim follows about removing a whole street or changing the grid.

[All 720 omission results](../results/uncertainty/array_omissions.csv) · [Original changes](../results/array/changes.csv) · [Numerical checks](RESULTS_04.md)

## Case A · What changes the model ranking?

The two archived studies used different mesh families. Within each family compare the same 181 locations. The following contrasts measure changes in **predicted signed U** between calculations. The error rankings below them compare each calculation with the tunnel.

| Source | Matched comparison | Mean absolute difference, m/s | Largest local difference, m/s |
|---|---|---:|---:|
| Mesh | Medium to fine, measured inlet | 0.041 | 0.178 |
| Mesh | Medium to fine, equilibrium inlet | 0.044 | 0.223 |
| Inflow | Change inlet on fine mesh | 0.221 | 1.075 |
| Closure | Three passing pairs on the targeted wake mesh | 0.101–0.144 | 1.420 across pairs |

The inlet change moved the mean prediction more than the last mesh step in these runs. The measured inlet gave lower mean absolute error overall on all three grids. At the side probes the equilibrium inlet scored better on every grid. Neither inlet passed the earlier approach-flow checks.

On the targeted wake mesh, standard k–ε had the lowest mean absolute error overall (0.483 m/s), on the pedestrian plane and in the wake. RNG k–ε led at the side and above the roof. The failed SST run remains visible without a rank. The five regions overlap and the overall ranking depends on how the sampled locations represent the flow.

At the five twice-recorded coordinates, the primary score averages the two absolute errors at each coordinate. Selecting one reading per coordinate yields 32 combinations. Each of the 20 regional comparisons retained the same leader in all 32. Some regions contain no repeated locations. This checks sensitivity to the recorded alternatives only.

[Ten matched contrasts](../results/uncertainty/case_a_contrasts.csv) · [Regional rankings](../results/uncertainty/case_a_ranks.csv) · [Original grid study](RESULTS_03.md) · [Closure study](RESULTS_031.md)

## What remains unquantified?

| Source | Evidence and remaining limit |
|---|---|
| Mesh | The Case A contrasts and Case D baseline shifts show sensitivity. No grid convergence estimate exists for the modified layouts. |
| Closure | Three numerically passing closures disagree in Case A. Their spread cannot quantify closure error in the arrays or district. |
| Inflow | The empty-domain profiles drift. The archive cannot separate that effect from turbulence modelling in the occupied domains. |
| Measurement | At 33 common Case D locations at 0°, thermistor scalar speed averaged 0.676 m/s above the split-fibre mean vector magnitude. The mean absolute gap was 0.687 m/s. CFD mean absolute discrepancies were 0.905 and 0.491 m/s against those quantities respectively. They measure different statistics. Sensor uncertainty, sampling duration effects and spatial correlations remain unresolved. The [0° empty control failed](RESULTS_05.md). |
| Climate | All [198 variant comparisons](../results/uncertainty/climate_pairs.csv) have overlapping missing-direction intervals in the synthetic test. Fourteen headings are missing. There is no site climate or reference transfer, so no annual ranking follows. |

These sensitivity ranges are conditional on the archived cases. There is no joint error distribution or basis for a combined confidence interval. [Annual comfort estimates](RESULTS_07.md) and design recommendations remain withheld.

## Reproduce the results

Use Python 3.12 and the standard library from the repository root. The report checks 20 archived files against the frozen manifest. CI rebuilds the upstream results before this step.

~~~sh
python -m unittest discover -s tests -p test_uncertainty.py -v
python uncertainty_report.py
python uncertainty_plot.py
git diff --exit-code -- results/uncertainty/
~~~

Close v0.8 with these conditional findings. The [v0.9 viewer and engineering report](PLAN.md) should show the target and outside effects together and preserve the failed checks.
