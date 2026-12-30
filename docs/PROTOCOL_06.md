# Directional intervention study · v0.6

**Question.** Can a single geometry change lower modelled pedestrian wind on the north side of the Case D tower at both adverse angles without shifting the problem to another sampled location?

## Fixed scope

Use the [Case D district](RESULTS_05.md) and its measured approach profile. The two highest observed maxima of thermistor speed among the three available directions were at 45° and 22.5°. Both matched empty controls passed their numerical checks, although their profiles drifted. Select these directions before running any intervention. Eight solves total, one unmodified baseline and three single changes per angle. Stop at this matrix or three working days, whichever comes first. Retain failed runs. No tuning or replacement runs to improve an outcome.

Use [fixed geometry and limits](../experiments/protocol_06.json). In the source model, +x points right and +y points up on plan. North means +y, with no geographic orientation implied. Coordinates below are model millimetres. The 1:400 scale is retained.

| Layout | x interval | y interval | z interval | Interpretation |
|---|---|---|---|---|
| Baseline | — | — | — | Original 83 buildings |
| Canopy | −31.25 to 31.25 | 31.25 to 62.5 | 12.5 to 15.625 | Solid horizontal projection attached to the tower |
| Windbreak | −50 to −46.875 | 31.25 to 62.5 | 0 to 12.5 | Solid freestanding screen west of the target |
| Podium | −50 to 50 | −50 to 50 | 0 to 25 | Low-rise base united with the tower |

All additions use smooth no-slip walls. The canopy and screen are coarse, one cell thick, with no supports or porosity. This tests idealized massing. Structural feasibility, comfort compliance and wind safety are outside scope.

## Matched numerical comparison

Repeat the unmodified district because resolving the additions changes the grid. Use the same horizontal and vertical cell faces in all eight runs. Split the band from x = −50 to −31.25 mm at −46.875 mm, with one and two cells. Split y = 50 to 75 mm into two equal blocks. Below 25 mm use two cells to 12.5 mm, one to 15.625 mm and two to 25 mm. All other bands follow [Case D](PROTOCOL_05.md). Remove only solid cells. Verify volumes accounting for podium overlap, cell vertices, face order, checkMesh and interpolation stencils. Report the new baseline shift against v0.5 at the same probes as a sensitivity diagnostic. Only the new baseline enters design differences.

Retain the Case D OpenCFD v1912 standard k–ε method, boundary conditions, roughness, schemes and 600 SIMPLE steps. Use the same numerical checks at all 66 common observations per angle. Require positive k and ε, relative net flux imbalance ≤ 10⁻⁵ at iterations 500 and 600, and peak equation initial residual ≤ 0.001 over 551–600. At each probe require the norm of the velocity change divided by Uref and absolute k change divided by Uref² to be ≤ 0.01 between checkpoints. Uref = 3.833 m/s at 5 mm. Record every failure and exclude the affected pair from a positive screen verdict.

## Decision rule

Use the norm of trilinearly interpolated mean velocity at iteration 600, model height 5 mm. Pair by ID against the baseline for that angle. The 66 locations with thermistor observations are identical across directions. Exclude the 12 unobserved positions everywhere, including positions occupied by the podium. No intervention measurements exist.

- **Target.** IDs 25, 31, 35 and 39 at y = 62.5 mm with |x| ≤ 37.5 mm. Report the equally weighted mean and sampled maximum before and after. Require at least 10% reduction in the mean relative to the baseline mean and no increase in the target maximum.
- **Other 62 probes.** Report largest signed increase and its ID, all new hotspots and the peak at each layout. A new hotspot crosses from below 1.25 Uref to at least 1.25 Uref. Require zero new hotspots and no individual increase greater than 0.10 Uref, including points already above the hotspot threshold.
- **Both directions.** All criteria and numerical checks must pass at both angles for a variant to merit further study. Report raw differences even for failures. The 10% and 1.25 factors are study choices for screening. Neither is a regulatory or annual comfort threshold.

Hold all claims to directional CFD scenarios. A sparse probe set can miss peaks, and the [instrument discrepancies and drift](RESULTS_05.md) remain unresolved. Do not select a design for construction.
