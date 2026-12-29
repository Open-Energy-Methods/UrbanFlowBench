# UrbanFlowBench master plan v0.3.7

This is the working roadmap for the repository. Plan versions and software milestones are separate.

| Milestone | Evidence required | Status |
|---|---|---|
| v0.1 | Seven verified CSVs, Case A geometry, solver tutorial, inlet and empty-domain sensitivity | [Pilot complete](PILOT.md). The prescribed k profile misses the experiment. |
| v0.2 | Compare measured and equilibrium inlet options. Test empty-domain transport on the intended 3D mesh, document rough-wall compatibility, and commit acceptance criteria before production. | [Five runs complete](RESULTS_02.md). Neither baseline passed. |
| v0.2.1 | Check grid sensitivity and inlet–wall compatibility under a new protocol. Repeat the empty-domain gates before adding the building. | [Fixed matrix complete](RESULTS_021.md). Neither shear inlet passed. |
| v0.3 | Exploratory Case A with matched empty domains and explicit inflow sensitivity. Document three mesh levels before any model ranking. | [Twelve runs complete](RESULTS_03.md). Predictive use stays blocked. |
| v0.3.1 | Compare four turbulence treatments with matched empty domains and targeted refinement. Inspect wall shear and model spread. | [Eight runs complete](RESULTS_031.md). SST building checks failed and inlet drift persists. |
| v0.3.2 | Isolate SST relaxation and velocity convection, refine the lower grid and examine two equilibrium controls. | [Eight new runs](RESULTS_032.md). First-order upwind settles SST but misses the wake direction. |
| v0.3.3 | Reconstruct the approach-flow evidence and test stress-based dissipation against the original empty-domain screen. | [Six runs complete](RESULTS_033.md). No inlet qualified. |
| v0.3.4 | Test the parallel-flow assumptions and reconstruct k and ε transport from archived cells and faces. | [Audit complete](RESULTS_034.md). Horizontal transport persists across all six cases. |
| v0.3.5 | Match the three incident-profile stations and separate spatial development from averaging effects. | [Comparison complete](RESULTS_035.md). Averaging leaves the turbulence deficit unresolved. |
| v0.3.6 | Cross three inlet distances with two upper boundaries and compare profiles at equal distance from the inlet. | [Six solves complete](RESULTS_036.md). None passed all checks. |
| v0.3.7 | Verify neutral-layer source and wall consistency, then check transfer to stress18. | [Seven solves complete](RESULTS_037.md). The local wall correction passed its checks. No inlet qualified. |
| v0.4 | Score Case C without retuning. Include poor predictions and a reproducible technical note. | Pending |
| v0.5 | Evaluate Case D by instrument and direction. Report inflow, measurement, mesh and model uncertainty separately. | Pending |
| v0.6–v0.7 | Compare two interventions at adverse directions, then add a directional wind climate for annual screening. | Conditional on transfer results |
| v0.8–v1.0 | Separate pressure benchmark, ventilation, solar and thermal screening, then an integrated report. | Deferred |

Case A is **80 mm wide, 80 mm deep and 160 mm high**. A single block spans 1 × 1 × 2 in width, depth and height units. The [reference STL](../results/caseA.stl) and the fitted block mesh share the verified coordinates. The archived [Case A note](CASE_A.md) documents repeated points.

Each milestone includes a short technical note, exact commands, limitations and a decision. A failed gate stays visible and blocks dependent claims. Timing estimates for a laptop remain open until runs on that machine.

## Decision after the fixed matrix

The [v0.2.1 protocol](PROTOCOL_021.md) stops the present search after six solves or three working days, whichever comes first. The six solves are complete. Further roughness tuning against these observations would compromise interpretation.

The [paired building study](RESULTS_03.md) found persistent excess reverse flow. The [four-model comparison](RESULTS_031.md) reproduced the sign error in the three passing pairs and resolved the [Reynolds-number convention](CASE_A.md#reynolds-number-and-probe-height). The occupied minus empty difference measures sensitivity but cannot remove the effect of incoming turbulence on the wake.

The [SST diagnostics](RESULTS_032.md) showed that a numerically settled solution can still predict the wrong flow direction. Keep first-order upwind as a diagnostic only. End this matrix here.

The [incident stress study](RESULTS_033.md) found that changing dissipation and roughness did not preserve the approach flow. End this inlet matrix. Separate station profiles, floor layout and an independent turbulence length scale would help isolate the upstream conditions. Until then retain the experimental reconstruction limits and keep predictive use blocked. Cases C and D stay reserved.

The [transport audit](RESULTS_034.md) rules out exact parallel preservation of the observed stress under the assumed boundaries. The [three-station study](RESULTS_035.md) shows that the simulated mean can closely match the centre while the flow develops substantially. Keep the existing gates. Seek separate experimental profiles and the turbulence averaging procedure before assessing measured spatial development.

The [distance and ceiling study](RESULTS_036.md) showed that matching the distance from the inlet nearly eliminated the difference between the simulated profiles for the same top condition. Moving the inlet traded errors at different heights. Close this matrix and keep transfer on hold.

The [neutral-layer comparison](RESULTS_037.md) found that a strictly constant k profile cannot meet the measured range under the existing threshold. Retain the analytical control and the failed screens. Further work needs a defensible height-varying profile and separate evidence on upstream development.

## Before the first production simulation

1. Reproduce the measurement audit. Inspect the original measurement diagrams and confirm the coordinate mapping. Record the solver distribution, version, operating system and memory available.
2. Retain the completed tutorial and pilot as baseline checks. Measure cost again on the target machine and keep pilot and production runs separate.
3. Commit profile heights, drift limits, normalization, residual limits, monitor windows, mass imbalance limits and mesh acceptance rules before production. An unresolved drift failure blocks predictive claims. Report pilot failures.
4. Check empty-domain profiles upstream, at the future building and downstream. Test mean velocity, k and the appropriate dissipation variable for each model against its prescribed inlet. Separately compare the incoming velocity and turbulence with measured approach profiles.

## Selection and transfer

- Case A. Compare standard, realizable and RNG k-epsilon with k-omega SST, subject to compatible inlet and ground treatment. Use the exploratory grid and model comparisons to design a fresh qualification run and refinement check. Report localized changes at the wake, roof and near-ground probes.
- Proposed ranking. Use location-weighted mean absolute error in signed U divided by measured approach speed at building height. Show wake and side-region errors separately. Also report V, W and k. Case A results are already known. Freeze the ranking and tie policy before new runs and disclose that prior evidence. Selection differs from fitting model coefficients.
- Freeze the chosen closure, numerical schemes, meshing rules, inlet construction and scoring protocol in a tagged commit before evaluating C. Match each case's measured inflow and geometry. Log any later changes and retain the original scores.
- Case C. Compare like quantities at pedestrian height. Document scalar speed versus magnitude of the mean velocity vector and state any approximation. Publish the first short comparison report even if the transfer fails.
- Case D. Extend to multiple wind directions after checking runtime. Keep E optional and leave non-isothermal J for later.

## Design question

Screen two layout interventions at the most adverse directions identified for the baseline. Check for new hotspots outside the target area. A limited direction study supports directional conclusions only. Annual comfort estimates require appropriate directional coverage, a joint wind speed and direction distribution and a documented criterion. Defer facade pressure, solar and thermal work until the wind comparison is reproducible.
