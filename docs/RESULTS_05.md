# Case D · Pedestrian wind around a tower

**At 45° the model identified the fastest sampled location and underestimated the speed there.** The highest sampled speed occurred at ID 35 in both the tunnel and CFD. The thermistor read 6.366 m/s there and the model gave 5.584 m/s. Across the three directions, mean absolute differences from thermistor readings were 0.905–1.037 m/s. The split-fibre comparison at 0° reveals five local errors in flow direction that a speed map alone cannot show.

[Freeze commit](https://github.com/Open-Energy-Methods/UrbanFlowBench/commit/79943abfe083da0120f3b0427938363da533aeb4) · [Protocol](PROTOCOL_05.md) · [Reproduction](REPRODUCE_05.md) · [Summary](../results/district/summary.json) · [Source and attribution](../data/README.md)

## What was measured?

![District plan and coverage at zero degrees. Both sensors overlap north of the tower, and twelve positions lack readings.](../results/district/layout.svg)

AIJ Case D is a regular wind-tunnel district at 1:400. A 250 mm tower stands among 82 low buildings, each 25 mm tall. The measurement height of 5 mm represents 2 m at full scale. The positive wind angle turns from +x towards +y. Case C uses the opposite convention.

The original surface has 576 repeated triangles and reversed winding on all 83 roofs. The [geometry audit](../district.py) recovered each rectangular building from its connected vertices and checked the faces, dimensions and non-overlap. The mesh uses those [83 boxes](../results/district/buildings.csv) directly, preserving the original coordinates.

The two instruments share a grid of 78 possible locations. Thermistor readings are available at 66 points for each wind angle. At 0°, these 66 values form 33 exact mirror pairs. Both locations contribute to the spatial comparison, but counting them as 66 independent observations would overstate the evidence. The split-fibre probe supplies 33 complete velocity and turbulence records at 0° only. Missing values stay missing.

## Thermistor comparison

![Measured scalar speed, magnitude of modelled mean velocity and their signed difference at each observed point for all three angles.](../results/district/speeds.svg)

The thermistor measures mean scalar speed Vs. The CFD proxy M is the magnitude of the mean velocity vector. Bias is M − Vs. Errors are in m/s. Uref is the measured approach speed at probe height, 3.833 m/s. The uniform baseline assigns that speed to every location.

| Wind | MAE | Bias | RMSE | MAE / Uref | Uniform MAE | Below M / above RMS |
|---|---:|---:|---:|---:|---:|---:|
| 0° | 0.905 | -0.842 | 1.118 | 23.61% | 1.367 | 6 / 56 |
| 22.5° | 1.037 | -0.989 | 1.201 | 27.07% | 1.169 | 5 / 57 |
| 45° | 0.980 | -0.904 | 1.204 | 25.58% | 1.218 | 10 / 52 |

The model beat the uniform reference on MAE at every angle. It also underestimated mean scalar speed at every angle. At 22.5° the highest thermistor reading was at ID 39, one probe spacing (25 mm) from the model maximum at ID 35. These local maxima describe sampled points only. The 0° empty control failed one numerical criterion, as shown below.

The last column counts measured speeds below M or above √(M² + 2k). With exact moments for the same flow and an ideal omnidirectional sensor, the mean speed lies between these bounds. Across [198 thermistor readings](../results/district/thermistor.csv), 21 fell below the model's lower bound and 165 exceeded its upper bound. The mismatch between scalar and vector averaging alone cannot account for this result under those assumptions.

## Where the instruments overlap

![Split-fibre and modelled horizontal velocity vectors at the 33 common locations. The chart below compares all three mean speeds.](../results/district/wire.svg)

At the same 33 points at 0°, average thermistor speed was **2.650 m/s**. The average magnitude of the measured mean velocity was **1.974 m/s**, compared with **1.808 m/s** from CFD. The gap between the two measured quantities was larger than the difference between the two vector magnitudes averaged over those points.

Even when calculated from the measured split-fibre components and k, the ideal bounds missed 23 of the 33 thermistor readings. One was below the lower bound and 22 were above the upper bound. Treat these as distinct measurement series. The available summaries cannot establish instrument response or sampling differences as the cause.

### Split-fibre errors at 0°

| Quantity | MAE | Bias | RMSE | MAE / Uref |
|---|---:|---:|---:|---:|
| U | 0.525 | -0.422 | 0.621 | 13.70% |
| V | 0.436 | +0.213 | 0.540 | 11.38% |
| W | 0.142 | -0.030 | 0.174 | 3.69% |
| M | 0.491 | -0.167 | 0.619 | 12.82% |
| k | 0.720 | -0.365 | 0.988 | — |

Velocities are in m/s and k in m²/s². M uses all three components. The sign of U agreed at **28 of 33 points**, with no ties. At IDs 6, 7, 59, 69 and 77 the measured U was positive and the computed U was negative. At ID 77 the computed value was almost zero (−0.00045 m/s), while the measured value was +1.258 m/s. The strict sign count includes this point.

The supplied split-fibre speed column agreed with the magnitude reconstructed from the measured U, V and W to within 0.00050 m/s. Reconstructing k from half the sum of the three squared rms fluctuations gave a maximum difference of 0.00059 m²/s² or less. See [the matched observations and model values](../results/district/wire.csv).

## Numerical checks

Each of the six serial OpenCFD v1912 runs stopped at 600 SIMPLE iterations. The district has 128,367 cells and its empty control has 136,170. Both use the same background grid. All meshes passed checkMesh and the cell, boundary and volume checks. There are five cells across the tower and four below the surrounding roofs. The maximum cell aspect ratio is 112.27. Grid independence remains untested.

The limits below are 0.001 for peak initial residual, 0.00001 for relative flux imbalance and 0.01 for each normalized checkpoint change. Changes use all 78 locations at steps 500 and 600. The velocity change is the norm of the vector difference. The flow and positivity checks use both checkpoints. See [solver evidence](../results/district/evidence.json).

| Run | Peak residual | Flux imbalance | ΔU / Uref | Δk / Uref² | Result |
|---|---:|---:|---:|---:|---|
| District 0° | 0.000348 | 3.17e-08 | 4.88e-05 | 4.23e-05 | Pass |
| District 22.5° | 3.91e-05 | 1.22e-08 | 0.000171 | 7.02e-05 | Pass |
| District 45° | 1.79e-05 | 4.31e-09 | 4.96e-05 | 2.58e-05 | Pass |
| Empty 0° | 0.00225 | 1.38e-08 | 9.59e-05 | 1.43e-05 | Fail |
| Empty 22.5° | 1.12e-05 | 3.94e-09 | 2.19e-05 | 4.7e-07 | Pass |
| Empty 45° | 5.82e-06 | 1.2e-09 | 4.39e-06 | 1.43e-07 | Pass |

**All three district runs passed.** The 0° empty control exceeded the residual limit for lateral velocity (0.00225 against 0.001). Its checkpoint changes were small. The failure remains recorded. No runs were replaced. The six solves took 403–445 seconds each on the shared execution host.

The [independent VTK sampling check](../results/district/vtk_check.json) reconstructed cell centres from the exported vertices and interpolated U and k at iteration 600. Over 234 sample locations across the three angles, the largest velocity difference was 4.40 × 10⁻⁶ m/s or less and the largest k difference was below 2.81 × 10⁻⁶ m²/s². This verifies consistency between two extraction paths applied to the same numerical solution.

### Approach flow drift

At the empty-domain tower centre, the prescribed 3.833 m/s at 5 mm fell to 3.528, 3.564 and 3.644 m/s at 0°, 22.5° and 45°. The table gives maximum absolute relative changes across [three stations and nine heights](../results/district/drift.csv). The maxima can occur at different locations. The 0° values are diagnostic because the residual check failed.

| Wind | Speed | k | ε |
|---|---:|---:|---:|
| 0° | 18.01% | 67.43% | 126.89% |
| 22.5° | 19.01% | 67.32% | 126.32% |
| 45° | 21.22% | 63.95% | 120.97% |

## Decision

Close v0.5 with all six attempts. Keep the original direction convention, thresholds and scores. The checks do not isolate the contributions of inflow development, coarse spatial resolution, steady turbulence modelling and measurement response. These limits prevent a predictive wind comfort assessment.

The [next stage](PLAN.md) is a bounded comparison of geometry changes. Freeze a target zone, adverse directions and checks for newly exposed locations before evaluating the variants. Treat any differences as directional scenarios. Do not select a design for construction or extrapolate to annual comfort from these three directions.
