# v0.8 · Which comparisons survive?

This is a retrospective sensitivity analysis. Earlier results were visible when these rules were chosen. Freeze the [input manifest](../experiments/protocol_08.json) and these checks before computing the new comparisons. Use archived samples only. Keep failed cases visible and exclude them from rankings. Preserve the earlier study decisions.

## A · grid, inlet, closure and repeated observations

Use [v0.3](RESULTS_03.md) and [v0.3.1](RESULTS_031.md) separately. Keep the five original regions. Rank by mean absolute error in signed streamwise U, in m/s, lower first. Average errors within each coordinate and give each coordinate equal weight. For each of the five twice-recorded locations choose one reading, independently, to enumerate 32 alternatives. Count the best scores and report score ranges. These alternatives probe weighting sensitivity only.

For each matched grid step, each inlet contrast and each pair of passing closures, compute mean and maximum absolute differences in predicted U across 181 locations. Compare the three passing closures on the same wake mesh. Report any change of leader across regions or repeated-reading choices. Do not mix the two mesh families or infer grid convergence.

## C · influence of sampled locations

At each height and angle compute the mean paired advantage in m/s, |observed change| minus |predicted change − observed change|, over 120 locations. Positive favours CFD over zero change. Recompute omitting each single location in turn. A strict lead survives this check only if the complete mean and all 120 omissions have the same nonzero sign and the numerical pair passed. Report the full range. This is a deterministic check on sampled locations, with no assumption that neighbouring probes are statistically independent.

## D · measured quantities, design trade-offs and coverage

- At the 33 common points at 0°, compare thermistor scalar speed with the norm of split-fibre mean velocity. Report signed and absolute gaps, and CFD discrepancy against each quantity. Keep the unqualified 0° empty control visible. Do not infer sensor accuracy.
- Recheck the matched v0.6 layout decisions. For each pair of variants take first minus second in mean target speed at each of the two angles. Use all four targets, then omit each single target from both layouts in turn. Negative favours the first. A strict ordering survives every common convex mixture of the two angles and these omissions only if the endpoint differences all have the same strict sign. Compare maximum outside rises separately at both angles using the original 62 outside IDs. No points change groups.
- For each intervention and angle, report the signed margin to the outside rise limit, positive on the passing side. Compare that margin with the observed original-to-matched baseline shift at the worst probe. For a common absolute perturbation cap e on each speed, any difference of two speeds or two target means can move by at most 2e. Report half the absolute margin as a sufficient stability radius for strictly smaller perturbations. This is a sensitivity threshold, never an estimated error.
- At each common probe compare the three variant pairs using the v0.7 middle synthetic climate. Require disjoint missing-direction intervals for a strict ordering. Count overlaps. Keep annual claims withheld.

## Stop

Close after this matrix. Report unresolved uncertainty sources separately. Never add unlike sensitivities in quadrature, transfer error magnitudes between cases, infer annual performance, or recommend a design. The next deliverable is the v0.9 viewer and engineering report.
