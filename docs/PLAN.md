# UrbanFlowBench · path to v1.0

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
| v0.3.8 | Close Case A and freeze the exploratory comparison before any Case C solve or scoring. | [Method frozen](PROTOCOL_04.md) |

**Current status.** [v1.0.0 release package](../release/README.md). The research manuscript, offline replay, manifest and attribution audit use the v0.9 evidence. The [GitHub release](https://github.com/Open-Energy-Methods/UrbanFlowBench/releases/tag/v1.0.0) and a verified archival DOI are separate milestones. No project DOI is asserted in this snapshot. Annual grades and design recommendations remain withheld.

## What counts as finished

v1.0 is a reproducible pedestrian wind benchmark. A reader must be able to trace a reported result to its inputs, rerun the analysis, identify the failures and understand which conclusions survive. Successful prediction is a separate question.

Case A (80 × 80 × 160 mm) exposed excessive wake reversal, sensitivity to numerics and persistent approach-flow drift. The [four closures](RESULTS_031.md) produced no qualified winner. [Local wall corrections](RESULTS_037.md) did not resolve the turbulence deficit. The best possible constant k still misses the measured extremes by 24.60% against the original 20% limit. Close Case A here. Retain the original measured-profile standard k–ε baseline as a fixed reference for exploratory transfer. Its known failures continue to block predictive use. No new inlet tuning or retroactive threshold changes.

## Remaining work and stopping rules

Working days are planning caps, not elapsed-time promises. Stop each study at its fixed matrix or time cap, whichever comes first. Archive partial results and explicit blockers. Move nonessential refinements to the backlog. A missing deliverable stays marked incomplete. A failed scientific test counts as a result. Each stage ends with a technical note, exact commands, limitations and a decision.

| Stage | Budget | Deliverable and exit condition |
|---|---:|---|
| v0.3.8 | 1 day | Record this decision and freeze [Case C](PROTOCOL_04.md). |
| v0.4 | 3–5 days | [Complete](RESULTS_04.md). Nine block arrays and three controls, directional maps, paired centre-height changes and scalar-speed limitations. |
| v0.5 | 4–6 days | [Complete](RESULTS_05.md). Three district angles and three empty controls, 198 thermistor readings, 33 split-fibre records and a separate VTK sampling check. |
| v0.6 | 2–3 days | [Complete](RESULTS_06.md). Three interventions, two directions and matched baselines. All 396 paired changes and hotspot checks are archived. |
| v0.7 | 3–4 days | [Complete](RESULTS_07.md). Joint speed and direction weighting verified on three synthetic climates. All 264 layout and probe pairs have incomplete directional coverage. |
| v0.8 | 2–3 days | [Complete](RESULTS_08.md). Separate mesh, closure, inflow, measurement and climate checks, 720 Case C omissions and paired layout rankings. |
| v0.9 | 3–5 days | [Complete](RESULTS_09.md). Sixteen offline views, probe CSV downloads, shared engineering report, browser checks and printable PDF. |
| v1.0 | 2–3 days | Clean-checkout replay, manuscript, release manifest, licence and attribution audit, tagged release and archival DOI. Verify public links before calling the release archived. |

Only a correctness or reproducibility defect reopens a closed analysis. Keep the original result, document the correction and version the replacement. Case E, buoyancy, facade pressure, ventilation, solar and thermal work stay outside v1.0.
