# v0.3.1 | Sensitivity of the Case A wake

The [v0.3 result](RESULTS_03.md) is known. Does excess reverse flow at the last two near-ground centreline stations persist under targeted refinement and changes in turbulence treatment? This is a follow-up diagnostic. Keep C and D reserved, retain failures, and select no model.

## Fixed inputs

Run the [eight cases](../experiments/protocol_031.json) on the same building-aligned grid. Pair each occupied case with its empty counterpart. Retain the v0.3 medium grid laterally, upstream and below roof level. Increase streamwise cells across the roof from 7 to 13. Use two graded bands downstream and two above the roof with the specified lengths in metres, cell counts and end/start spacing ratios. This tensor-product refinement extends into adjacent regions. Compare standard k–ε against the archived measured-inlet medium case at identical physical points. Report the fine reference separately for context.

Use the original measured U, k and length-scale ε, floor roughness length 0.1 mm, smooth building and v0.3 numerics. Compare standard, realizable and RNG k–ε and k–ω SST. For SST set inlet and initial ω = ε/(0.09 k), apply omegaWallFunction and the same convection scheme and solver settings to ω. Record the change of dissipation variable and wall treatment. Preserve ν = 1.5 × 10⁻⁵ m²/s and U_H = 4.491 m/s. Report both width and height Reynolds numbers.

## Checks and reporting

Use the [v0.3 protocol](PROTOCOL_03.md) for all 1,000 steps, 800 and 1,000 checkpoints, residuals, positivity (ω for SST), flux, stationarity, interpolation, locations, regions and normalization. Keep any run failing numerical checks explicitly diagnostic. Inspect bounding messages. Report empty U, k and native dissipation-variable drift at nine columns and reconstruction at 17 heights. Use earlier drift limits as context only. No inlet is qualified by this exercise.

Report raw and paired velocities, regional errors, negative U counts and profiles at the v0.3 stations. Quantify spread as the pointwise range over the four model configurations divided by U_H. Report mean and peak for occupied U and for occupied minus empty U. This is conditional sensitivity, without probability or uncertainty coverage. Report the comparable standard-model medium to refined absolute changes.

On the roof and downstream ground sample signed tangential wall stress at y = 0, positive in the direction of forward near-wall flow. Use the planar no-slip finite-volume estimate (ν + ν_t,wall) U_cell / d from actual boundary faces, first-cell distance d and adjacent streamwise velocity. This is kinematic fluid traction on the wall. Check that the coefficient is positive. Archive both checkpoints and bracket every sign change between adjacent face centres. Distinguish near-wall separation (+ to −) and return (− to +), and flag reversals already present at the first face. Never extrapolate, infer a shear measurement from the tunnel probes or treat a computed bracket as a validated reattachment length.
