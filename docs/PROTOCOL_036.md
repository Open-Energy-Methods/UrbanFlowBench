# v0.3.6 · Upstream distance and ceiling treatment

Freeze this [six-run factorial design](../experiments/protocol_036.json) before starting the new solves. The earlier stress18 result is known. The study is diagnostic. Keep the existing decisions, model selection hold and C/D reservation. Stop after the six cases. Retain failures and report any incomplete runs without substituting new settings.

## Two factors

Move the inlet from −0.84 m by ±0.32 m, one station spacing in the [preceding study](RESULTS_035.md). Keep the outlet at +1.64 m and x spacing at 40 mm. Use 54, 62 and 70 streamwise cells respectively for distances of 0.52, 0.84 and 1.16 m. Keep y, z, and the intended building station at x = 0 fixed. No building is present. The shorter distance is a sensitivity test only.

Cross each distance with the original symmetry plane and an impermeable smooth stationary wall at z = 0.96 m. The latter uses noSlip, zero normal pressure gradient, kqRWallFunction, epsilonWallFunction and nutkWallFunction. This tests the effect of adding a ceiling boundary layer with the same mesh. It does not reconstruct the tunnel dimensions or upstream hardware. Keep stress18 throughout, including initial fields, floor roughness, viscosity, turbulence model, schemes and 1600 serial SIMPLE iterations. Replay sym84 against the archived inputs, probes and residuals.

## Comparisons

Apply the unchanged [v0.2 limits and definitions](../experiments/protocol.json) at both checkpoints where applicable. Use the first, immediately upstream of centre and last cell columns at the original three lateral indices for drift and stationarity. Require mesh acceptance. Report all numerical checks and the worst U, k and ε drift and locations, plus maximum absolute tunnel errors for U and k at x = 0. No averaged score replaces the original criteria.

Also compare profiles at −320, 0 and +320 mm across the same 17 heights. At x = 0 show signed U and k errors at 20 and 160 mm. For each ceiling compare shorter and longer distances against 0.84 m. At each distance compare wall minus symmetry. Report changes in the five maximum errors in percentage points and distinguish a smaller error in one field from simultaneous improvement. All gates are required for a passing screen. No post hoc choice of a new inlet.

As a control, compare U, k and ε at the same distance of 0.84 m from each inlet, using x = +320, 0 and −320 mm respectively. Take maximum absolute percentage differences from the corresponding 0.84 m domain over the 17 heights. Compare with the differences at x = 0. This distinguishes effects that follow distance travelled from sensitivity to moving the outlet relative to the sampled flow. The outlet distance and total length also vary in this control. It cannot identify a unique cause or establish experimental validation.
