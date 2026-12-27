# Study design · draft for review

## Before the first production simulation

1. Reproduce the measurement audit. Inspect the original measurement diagrams and confirm the coordinate mapping. Record the solver distribution, version, operating system and memory available.
2. Run an OpenFOAM tutorial and generate one figure from its output. Record wall time, peak memory and cell count on a pilot case. Keep pilot and production runs separate.
3. Commit profile heights, drift limits, normalization, residual limits, monitor windows, mass imbalance limits and mesh acceptance rules before production. An unresolved drift failure blocks predictive claims. Report pilot failures.
4. Check empty-domain profiles upstream, at the future building and downstream. Test mean velocity, k and the appropriate dissipation variable for each model against its prescribed inlet. Separately compare the incoming velocity and turbulence with measured approach profiles.

## Selection and transfer

- Case A. Compare standard, realizable and RNG k-epsilon with k-omega SST, subject to compatible inlet and ground treatment. Plan three mesh levels for a baseline closure, then a common mesh comparison and refinement check for the selected closure. Report localized changes at the wake, roof and near-ground probes.
- Proposed ranking. Use location-weighted mean absolute error in signed U divided by measured approach speed at building height. Show wake and side-region errors separately. Also report V, W and k. Freeze the ranking and tie policy before viewing predictions. Selection differs from fitting model coefficients.
- Freeze the chosen closure, numerical schemes, meshing rules, inlet construction and scoring protocol in a tagged commit before evaluating C. Match each case's measured inflow and geometry. Log any later changes and retain the original scores.
- Case C. Compare like quantities at pedestrian height. Document scalar speed versus magnitude of the mean velocity vector and state any approximation. Publish the first short comparison report even if the transfer fails.
- Case D. Extend to multiple wind directions after checking runtime. Keep E optional and leave non-isothermal J for later.

## Design question

Screen two layout interventions at the most adverse directions identified for the baseline. Check for new hotspots outside the target area. A limited direction study supports directional conclusions only. Annual comfort estimates require appropriate directional coverage, a joint wind speed and direction distribution and a documented criterion. Defer facade pressure, solar and thermal work until the wind comparison is reproducible.
