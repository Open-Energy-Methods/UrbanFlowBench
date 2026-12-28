# Case A wake sensitivity · v0.3.1

**Targeted refinement and three numerically stable k–ε configurations all leave the downstream flow pointing the wrong way.** At x = 260 mm, 10 mm above the floor, the tunnel measured +1.39 m/s. The three simulations gave −0.35 to −0.71 m/s. The fourth building run, k–ω SST, failed two numerical checks. The empty domains still show substantial profile drift. No model is selected.

[Protocol frozen before solving](https://github.com/Open-Energy-Methods/UrbanFlowBench/commit/66174411be7e4e45e4448f110a82c550f3126742) · [Run instructions](REPRODUCE_031.md) · [Full scores](../results/wake/summary.json) · [Data and attribution](../data/README.md)

## What changed

The [previous comparison](RESULTS_03.md) showed excess reverse flow under both inlets on three grids. Here each model has a matched empty and occupied run. We retained the measured U and k inlet, assumed length-scale dissipation and 0.1 mm floor roughness length. We added streamwise cells over the roof and downstream, and vertical cells above the roof. The lower vertical grid and lateral resolution stayed fixed. The [mesh and wall treatment](REPRODUCE_031.md#geometry-and-physics) differ from a uniformly refined grid. SST also changes the dissipation variable and its wall function.

The original [experiment](CASE_A.md#reynolds-number-and-probe-height) uses building width b for the Reynolds number. With U_H = 4.491 m/s and ν = 1.5 × 10⁻⁵ m²/s, Re_b = 23,952 and Re_H = 47,904. The length convention accounts for the earlier factor of two. All solver inputs retain the original viscosity.

## Numerical checks

Eight 1,000-step serial OpenCFD v1912 patch 200626 runs passed checkMesh and the turbulence positivity checks at both saved steps. No bounding messages appeared. The empty grid has 83,160 cells and the occupied grid 81,886. The cases ran concurrently on a Debian 13 execution host reporting an AMD EPYC 9V74, nine available logical CPUs and 9,967 MiB visible memory. Individual solver times ranged from 274 to 298 seconds.

Values below are **empty / occupied**. The residual is the largest initial residual over the last 50 iterations. Flux is relative imbalance. Change is the largest normalized difference at the 181 spatial points between steps 800 and 1,000 across U, V, W and k. The [original limits](PROTOCOL_03.md#matrix-fixed-before-solves) apply.

| Model | Residual ≤ 0.001 | Flux ≤ 10⁻⁵ | Change ≤ 1% | Numerics |
|---|---:|---:|---:|---|
| Standard k–ε | 4.74e−5 / 8.30e−5 | 3.07e−9 / 2.13e−9 | <0.001 / <0.001% | Pass / pass |
| Realizable k–ε | 2.42e−7 / 4.49e−5 | 2.67e−13 / 2.57e−10 | <0.001 / <0.001% | Pass / pass |
| RNG k–ε | 2.62e−5 / 5.84e−5 | 1.10e−9 / 4.35e−10 | <0.001 / 0.0024% | Pass / pass |
| k–ω SST | 1.03e−5 / **0.0543** | 2.94e−10 / 2.37e−6 | <0.001 / **43.64%** | Pass / **fail** |

### How a centreline check could miss the SST failure

The occupied SST residuals for pressure, Uy and Uz exceeded the limit. The largest U change occurred at (160, −70, 10) mm, from 2.195 to 0.235 m/s. At the same height every centreline U change was below 0.8% of U_H. Across the plane 48 of 60 locations exceeded 1%. The map is a supplementary check of the [stored velocities](../results/wake/kOmegaSST_building.csv). Two snapshots of a steady solver cannot establish physical unsteadiness.

![SST U changed strongly away from the centreline at both sampled heights](../results/wake/sst.svg)

## Does the approach flow survive?

These maxima are percentages. Drift compares nine columns at native heights between 10 and 300 mm against the inlet. Reconstruction compares the empty centre profile against the [17 measurements](../results/wake/approach.csv) used in specifying that inlet. The last column gives estimated centreline floor traction at the first face, x = 0 and the last face in m²/s².

| Model | U drift | k drift | ε or ω drift | U reconstruction | k reconstruction | Floor traction |
|---|---:|---:|---:|---:|---:|---|
| Standard k–ε | 16.61 | 19.51 | 45.39 | 5.61 | 25.32 | .082 / .075 / .092 |
| Realizable k–ε | 14.96 | 23.59 | 45.55 | 5.72 | 28.26 | .084 / .074 / .085 |
| RNG k–ε | 14.36 | 19.92 | 45.80 | 5.61 | 23.97 | .082 / .075 / .084 |
| k–ω SST | 13.46 | 31.19 | 30.09 (ω) | 7.45 | 36.41 | .082 / .066 / .076 |

All four exceed the earlier 5% U and 10% k drift limits. All three ε drifts exceed 15%. The SST ω drift is a separate quantity. Each U reconstruction falls below 10%, while every k reconstruction exceeds 20%. The changing floor stress and drifting profiles leave inlet and wall compatibility unresolved. These comparisons cannot identify the tunnel roughness or isolate its contribution to the errors.

## Where the predicted direction is wrong

Mean signed U in m/s at y = 0 and z = 10 mm. Positions are measured from the building centre. The rear wall is at x = 40 mm. Links retain both readings at repeated sites and the corresponding empty values.

| Series | 60 mm | 100 mm | 160 mm | 260 mm |
|---|---:|---:|---:|---:|
| Tunnel | −0.652 | −0.695 | +0.224 | +1.387 |
| [Standard k–ε](../results/wake/kEpsilon_paired.csv) | −0.865 | −1.603 | −1.381 | −0.354 |
| [Realizable k–ε](../results/wake/realizableKE_paired.csv) | −0.724 | −1.551 | −1.613 | −0.707 |
| [RNG k–ε](../results/wake/RNGkEpsilon_paired.csv) | −0.840 | −1.736 | −1.715 | −0.645 |
| [SST · failed](../results/wake/kOmegaSST_paired.csv) | −0.951 | −1.908 | −1.739 | −0.434 |

Only the tunnel brackets a return to positive U, between 100 and 160 mm. No return can be located beyond the last probe using these four stations.

### Regional error

Mean absolute error in signed U as a percentage of U_H. Average the absolute errors at repeated coordinates before weighting each location equally. Regions overlap. The tunnel has 14 locations with negative mean U among 181. Every calculation misses one. Extra reversals count predicted negatives where the measured mean is nonnegative.

| Model | All | 10 mm plane | Wake | Side | Roof | Predicted negatives | Extra reversals |
|---|---:|---:|---:|---:|---:|---:|---:|
| Standard k–ε | 10.76 | 17.45 | 17.17 | 10.84 | 8.55 | 26 | 13 |
| Realizable k–ε | 12.01 | 19.22 | 21.42 | 10.81 | 6.44 | 31 | 18 |
| RNG k–ε | 12.02 | 18.54 | 21.47 | 10.65 | 5.28 | 30 | 17 |
| SST · failed | 14.96 | 19.82 | 26.33 | 11.29 | 9.94 | 37 | 24 |

The archived standard k–ε results with this inlet gave 10.75% across all locations on the medium grid and 10.20% on the fine grid. A small change in the overall score can hide large local changes. See the [complete regional results](../results/wake/summary.json) for row weighting, bias, V, W, k, profile values and sign counts.

## How much changes with the model and grid?

For each point take the range across configurations or the absolute difference between grids. Normalize by U_H. The response is occupied minus matched empty U. The first row includes the failed run as specified. The second row is a post hoc sensitivity check restricted to pairs passing numerical checks. Each grid comparison uses standard k–ε with the same inlet.

| Comparison | Occupied mean | Occupied peak | Response mean | Response peak |
|---|---:|---:|---:|---:|
| All four, including failed SST | 9.05% | 88.77% | 9.04% | 87.80% |
| Three passing pairs only | 4.11% | 31.61% | 3.96% | 31.07% |
| Medium to targeted | 1.14% | 14.23% | 1.14% | 14.20% |
| Fine to targeted, for context | 1.55% | 14.33% | 1.48% | 14.27% |

Both model ranges peak at the roof centre, 10 mm above the roof. The three passing models span 1.764 to 3.184 m/s there, against 1.250 m/s measured. Including SST adds a negative value of −0.803 m/s. The four-model range mixes numerical drift with model sensitivity. Even the restricted range depends on this mesh and inlet. Neither range estimates predictive uncertainty.

## What happens at the wall?

![Computed traction direction on the centreline roof and downstream floor at both checkpoints](../results/wake/shear.svg)

The [signed traction estimates](../results/wake/traction.csv) use the adjacent velocity, wall viscosity and normal distance. Adjacent cell centres sit 3.45 mm above the roof and 5.71 mm above the floor. All brackets below use face-centre x coordinates in mm, rounded to one decimal. The signs match at steps 800 and 1,000. The first downstream floor face is already in reverse flow in every case.

| Model | Roof separation | Roof return | Downstream floor return |
|---|---|---|---|
| Standard k–ε | Forward throughout | — | 298.0 to 312.6 |
| Realizable k–ε | Forward throughout | — | 329.7 to 351.2 |
| RNG k–ε | −30.8 to −24.6 | 18.5 to 24.6 | 312.6 to 329.7 |
| SST · failed | −30.8 to −24.6 | Still reversed at last face | 283.7 to 298.0 |

RNG predicts reverse flow next to the roof while all four sampled velocities 10 mm above it are positive. Probe height matters. The [original 5 mm observations](CASE_A.md#reynolds-number-and-probe-height), 10 mm archive and estimated wall stress are three distinct quantities. The face brackets cannot validate a reattachment length.

## Verification and decision

A [second extraction path](REPRODUCE_031.md#optional-cross-check) agreed with all 12,064 scalar samples within 2.50 × 10⁻⁹ in the corresponding SI units. It also checked 944 face records against the raw mesh and fields. Both paths use the same solves. The result verifies extraction only.

Keep C and D reserved. Before ranking models, determine whether the inlet and floor can preserve the measured approach profiles. For SST, separately freeze a numerical investigation with off-centre monitoring, using the present failed run as the reference. Keep the 1% checkpoint limit. A stable centreline or a small flux imbalance alone would miss this failure.
