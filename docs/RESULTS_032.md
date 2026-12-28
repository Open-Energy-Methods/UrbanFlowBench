# Why a settled SST solution can still miss the wake

**Changing velocity convection to first-order upwind brought both SST calculations within the numerical limits.** At 260 mm from the building centre, the simulated near-floor flow still pointed upstream at −0.31 m/s. The wind tunnel measured +1.39 m/s. Reducing equation relaxation alone failed to settle the solution.

[Protocol committed before the runs](https://github.com/Open-Energy-Methods/UrbanFlowBench/commit/6ccfdf25a4a030079d59e2019709d7d5df8837ed) · [Reproduce](REPRODUCE_032.md) · [Full scores](../results/diagnostics/summary.json) · [Measurement attribution](../data/README.md)

## Two tests of the failed SST calculation

The [v0.3.1 building run](RESULTS_031.md) failed the residual and checkpoint limits. Each new pair changes one setting, with an empty domain alongside the building. The relaxation test reduces U, k and ω equation factors from 0.7 to 0.4. The upwind test keeps 0.7 and changes only the convection scheme for velocity. Both keep pressure relaxation at 0.3.

![Peak changes between successive checkpoints alongside signed velocity at the last wake probe](../results/diagnostics/comparison.svg)

At the original off-centre probe (160, −70, 10) mm, signed U in m/s followed these paths. The original 200–600 values were recovered from saved fields after checking agreement with the published reference archive.

| SST setting | 200 | 400 | 600 | 800 | 1,000 |
|---|---:|---:|---:|---:|---:|
| Original · failed | −0.086 | 2.301 | 0.050 | 2.195 | 0.235 |
| Lower relaxation · failed | 1.657 | 0.293 | 0.346 | 0.639 | 1.328 |
| First-order upwind | 1.818 | 1.819 | 1.819 | 1.819 | 1.819 |

The largest final U change with lower relaxation moved to (260, −70, 10) mm. In the 10 and 100 mm planes, 34 and 31 of 60 points respectively exceeded 1% of U_H, compared with 48 and 41 in the original run. The upwind calculation had zero on both planes. The threshold covers all spatial locations and the other fields too. The snapshots describe SIMPLE iterations. They cannot establish a physical oscillation frequency.

First-order upwind adds numerical diffusion. The result demonstrates sensitivity to discretization. It gives no reason to adopt this scheme for predicting a separated wake.

## Does refining the lower grid shorten the wake?

For standard k–ε, doubling the number of vertical cells up to roof height from 14 to 28 moved the first floor cell centre from 5.71 to 2.86 mm. The horizontal and above-roof grids stayed fixed. The last wake velocity moved by +0.081 m/s. The computed direction still disagrees with the tunnel at both 160 and 260 mm.

The table gives signed U in m/s at y = 0 and z = 10 mm. Column headings are distances in mm from the building centre. The last two columns give location-weighted mean absolute U error as a percentage of U_H = 4.491 m/s for all 181 locations and the wake subset.

| Configuration | 60 | 100 | 160 | 260 | All (%) | Wake (%) |
|---|---:|---:|---:|---:|---:|---:|
| Tunnel | −0.652 | −0.695 | +0.224 | +1.387 | — | — |
| SST reference · failed | -0.951 | -1.908 | -1.739 | -0.434 | 14.96 | 26.33 |
| Standard reference | -0.865 | -1.603 | -1.381 | -0.354 | 10.76 | 17.17 |
| Lower relaxation · failed | -0.802 | -1.761 | -1.826 | -0.731 | 17.40 | 31.48 |
| Upwind | -0.967 | -1.602 | -1.449 | -0.310 | 10.21 | 16.50 |
| Finer lower grid | -0.972 | -1.542 | -1.276 | -0.272 | 10.06 | 17.07 |

Estimated centreline floor traction changes from negative to positive between the same two faces, x = 298.0 and 312.6 mm, on both standard grids at both checkpoints. These are computed wall signs. The tunnel probes are above the floor. The [building wall-unit estimate](REPRODUCE_031.md#evidence-and-units) spans 44.8–316.9 with median 139.2 on the original mesh and 39.2–317.3 with median 142.5 after refinement. Refinement changes wall-face weighting and the inlet discretization. This comparison cannot establish grid independence.

### Change relative to each reference

Take the absolute difference at each location, divide by U_H and report the mean and maximum as percentages. Response is occupied U minus U from its matched empty case. The first two comparisons include a failed SST reference, so numerical instability contributes to these differences.

| New case and per-ID data | Reference | Occupied mean / peak | Response mean / peak |
|---|---|---:|---:|
| [Lower relaxation](../results/diagnostics/relaxed_paired.csv) · failed | SST · failed | 4.41 / 55.50 | 4.41 / 55.50 |
| [First-order upwind](../results/diagnostics/upwind_paired.csv) | SST · failed | 10.14 / 87.63 | 10.10 / 87.59 |
| [Finer lower grid](../results/diagnostics/lower_paired.csv) | Standard k–ε | 1.11 / 5.52 | 0.71 / 4.04 |

## Separating inlet specification from downstream change

![Turbulent kinetic energy at the inlet and the building location for standard k–ε with two vertical grids](../results/diagnostics/profiles.svg)

At 10 mm on the finer grid, the measured inlet imposes k = 0.398 m²/s² after interpolation, close to the observed 0.400. By the building location in the empty box, it drops to 0.313. The gap therefore develops mostly between inlet and centre. With the equilibrium inlet on that grid, k starts at 0.208 and reaches 0.217. It changes much less but starts far below the observation. The [17-height table](../results/diagnostics/approach.csv) gives both U and k. This breakdown is a supplementary diagnostic.

Drift is maximum absolute departure from the prescribed inlet at nine columns. Reconstruction compares the empty centre profile with the 17 tunnel levels. Both use local denominators and percent units. D is ε for standard k–ε and ω for SST. Traction values in m²/s² refer to the first, central and last centreline floor faces.

| Empty case | U drift | k drift | D drift | U reconstruction | k reconstruction | Floor traction |
|---|---:|---:|---:|---:|---:|---|
| SST reference | 13.46 | 31.19 | 30.09 | 7.45 | 36.41 | 0.082 / 0.066 / 0.076 |
| Standard reference | 16.61 | 19.51 | 45.39 | 5.61 | 25.32 | 0.082 / 0.075 / 0.092 |
| Lower relaxation · failed | 13.46 | 31.19 | 30.09 | 7.45 | 36.41 | 0.082 / 0.066 / 0.076 |
| Upwind | 13.45 | 32.24 | 30.06 | 6.95 | 36.68 | 0.081 / 0.066 / 0.076 |
| Finer lower grid | 17.36 | 22.62 | 48.79 | 5.50 | 21.84 | 0.079 / 0.076 / 0.094 |
| Equilibrium | 0.88 | 7.31 | 24.45 | 10.45 | 68.55 | 0.063 / 0.063 / 0.064 |
| Equilibrium, finer | 1.03 | 3.98 | 17.74 | 10.45 | 68.56 | 0.063 / 0.063 / 0.063 |

The measured standard case improves from 25.32% to 21.84% peak k reconstruction error with refinement, while native k drift increases from 19.51% to 22.62%. Native heights differ between grids. The equilibrium controls preserve U and k within the earlier 5% and 10% drift limits, yet both exceed 15% ε drift and miss the 10% U and 20% k reconstruction limits. The ε limit does not apply to ω. No inlet passes the entire earlier screen. No roughness parameter was fitted.

## Numerical record

All eight new serial OpenCFD v1912 patch 200626 solves completed 1,000 steps. All passed checkMesh and the turbulence positivity checks. No bounding messages were recorded. The [frozen checks](PROTOCOL_03.md#matrix-fixed-before-solves) use the peak initial residual over the last 50 iterations, relative boundary flux mismatch and largest normalized change over U, V, W and k between steps 800 and 1,000.

| New run | Residual ≤ 0.001 | Flux ≤ 10⁻⁵ | Change (%) ≤ 1 | Verdict |
|---|---:|---:|---:|---|
| Lower relaxation empty | 0.00259 | 1.65e-09 | 0.00892 | **Fail** |
| Lower relaxation building | 0.0133 | 6.36e-07 | 51.8 | **Fail** |
| Upwind empty | 9.56e-06 | 2.68e-10 | 1.25e-08 | Pass |
| Upwind building | 9.65e-05 | 2.65e-09 | 0.0012 | Pass |
| Finer lower grid empty | 3.12e-05 | 1.4e-09 | 2.67e-07 | Pass |
| Finer lower grid building | 2.99e-05 | 2.5e-09 | 0.000453 | Pass |
| Equilibrium empty | 1.07e-08 | 4.93e-14 | 2.43e-08 | Pass |
| Equilibrium, finer empty | 2.63e-07 | 3.14e-13 | 5.41e-08 | Pass |

The lower-relaxation empty run failed its Uy residual. Its occupied partner failed the pressure, Uy and Uz residuals and the checkpoint criterion. Retain both failures.

The original grid has 83,160 cells empty and 81,886 occupied. The finer lower grid has 115,500 and 112,952 respectively. Peak aspect ratio rises from 36.53 to 44.15. Concurrent serial solves took 318–449 seconds each on a Debian 13 execution host reporting an AMD EPYC 9V74, nine available logical CPUs and 9,967 MiB visible memory.

A [separate extraction check](REPRODUCE_032.md#optional-raw-field-verification) reproduced 12,184 final-pair scalar samples to within 2.18 × 10⁻⁹ in the corresponding SI units. It checked 5,841 additional history and native values plus 972 wall records. The same interpolation check covered 1,086 recovered reference velocities. This verifies extraction from the same fields. It supplies no independent physical validation.

## Decision

Stop this matrix. The upwind result isolates sensitivity to numerical diffusion, and the finer standard grid leaves substantial wake and inlet errors. Both controls show why profile preservation and agreement with the tunnel must be checked separately. Review the upstream tunnel development and floor evidence before proposing a different inlet. Keep Cases C and D reserved.
