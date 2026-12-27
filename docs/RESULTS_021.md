# Can shear-based dissipation preserve the measured approach flow?

**Neither candidate qualifies.** Estimating ε from the velocity gradient brought the near-floor production proxy closer to dissipation at the inlet. Both candidate profiles still lost more than a quarter of their prescribed turbulent kinetic energy (k) at one downstream location. Stop this round of inlet tuning. Keep predictive building calculations on hold.

[Protocol committed before the solves](https://github.com/Open-Energy-Methods/UrbanFlowBench/commit/b221f62e1fde2628e896cd8c93d080355d1ee780) · [Decision and grid changes](../results/sensitivity/decision.json) · [Reproduction](REPRODUCE_021.md)

![Signed k errors at the future building location and peak U, k and dissipation drift for three medium-grid profiles](../results/sensitivity/profiles.svg)

## What changes at the building location?

At 10 mm, the five-point fit raises k from 0.309 to 0.317 m²/s² against a target of 0.400. At roof height, 160 mm, it moves k from 0.656 to 0.600 against 0.652. Both shear estimates undershoot k at **all 17 heights**. Looking only at the peak error would hide the deterioration aloft.

The same measured U and k profiles define the inlet and the comparison target. These comparisons test how well the simulation reproduces its prescribed approach flow. Independent building-flow evaluation remains open.

## All seven cases

Six new runs join the [unchanged v0.2 measured reference](RESULTS_02.md). Only shear3 and shear5 were eligible. The drift columns give the maximum absolute departure from each run’s own prescription over nine vertical profiles. The reconstruction columns use local observations at x = y = 0. Values are percentages except for the maximum initial residual over the final 50 iterations. **Bold** denotes failure. The [original limits](PROTOCOL_02.md) apply before rounding.

| Case | U drift | k drift | ε drift | U reconstruction | k reconstruction | Residual |
|---|---:|---:|---:|---:|---:|---:|
| Limit | 5 | 10 | 15 | 10 | 20 | 1.00e−3 |
| coarse | **17.77** | **22.57** | **51.74** | 5.38 | **22.49** | 0.000672 |
| medium | **17.88** | **23.14** | **52.84** | 5.34 | **22.75** | 8.82e-06 |
| fine | **17.95** | **23.03** | **53.30** | 5.33 | **22.87** | 5.46e-05 |
| shear3 | **13.65** | **27.09** | **54.06** | 5.80 | **21.38** | 3.76e-05 |
| shear5 | **13.68** | **27.09** | **44.44** | 5.95 | **20.77** | **0.00168** |
| smooth | **15.78** | **33.30** | **45.22** | 6.92 | **25.41** | **0.0027** |
| rough | **11.85** | **23.76** | **70.61** | 5.53 | 14.26 | **0.0018** |

All meshes passed basic checkMesh checks. The solver completed all 1,600 iterations in each case with positive k and ε at both checkpoints. No turbulence bounding messages appeared. Across the seven runs the largest relative net flow imbalance was below 5.4 × 10⁻¹² and the largest sampled change between iterations 1,400 and 1,600 was below 0.000018% of the prescribed value.

The initial residual of the lateral velocity component exceeded 0.001 in shear5 and both wall variants. Peak absolute lateral speed in those three runs was below 3.2 × 10⁻⁷ m/s at the final checkpoint. This gives scale to the residual, but the frozen criterion still fails. Their physical discrepancies also exceed the limits independently of that check.

### Does the background grid explain the failure?

The three length-scale cases use the same physical box, patch models and vertical grading ratios. Native cell positions vary. The comparison below therefore uses bilinear interpolation at the same [17 physical heights](../results/sensitivity/plane.csv), with each absolute difference divided by the observation at that height.

| Change in cells | Largest U change | Mean U change | Largest k change | Mean k change |
|---|---:|---:|---:|---:|
| 25,668 → 55,924 | 0.318% at 10 mm | 0.049% | 0.266% at 10 mm | 0.067% |
| 55,924 → 112,996 | 0.258% at 10 mm | 0.025% | 0.118% at 10 mm | 0.041% |

Moving from 55,924 to 112,996 cells leaves a 22.87% k deficit at 10 mm. The small changes across these grids make further background refinement alone a poor next step for this discrepancy. Peak aspect ratios rise from 65.33 to 68.73 to 71.08 with only 9, 11 and 13 lateral cells. This study cannot establish mesh independence for a wake or resolve model-form uncertainty.

### What does the inlet shear explain?

The dataset provides no ε. The two fits use the slope of U against log height, then convert it to dU/dz. The [gradient table](../results/sensitivity/gradients.csv) shows why the window matters. At roof height the adjacent slopes are 6.45 and 2.20 s⁻¹, while the three- and five-point fits give 5.54 and 6.30 s⁻¹. At 10 mm the corresponding ε estimates are 3.73 and 4.24 m²/s³, well below the length-scale value of 10.04.

For simple shear, take P = Cμ k² (dU/dz)² / ε. Imposing P = ε gives ε = √Cμ k |dU/dz|. Using that same fitted slope to check the hypothesis would force agreement. Instead the diagnostic differentiates the actual prescribed or transported U with a local quadratic through three native levels, using one-sided stencils at the band edges.

| Medium-grid inlet | Median P/ε at 10–40 mm, inlet | Median P/ε at 10–40 mm, upstream of x = 0 | Median absolute departure from unity, inlet, 10–300 mm |
|---|---:|---:|---:|
| Length scale | 0.164 | 0.832 | 0.752 |
| shear3 | 1.047 | 0.691 | 0.076 |
| shear5 | 0.959 | 0.681 | 0.180 |

The inlet balance improves under this diagnostic. By x = −20 mm, both shear cases show a near-floor median ratio below 0.70. Their largest k deficits occur at the outlet-adjacent column, x = 1.62 m and z = 18.89 mm. The [production table](../results/sensitivity/production.csv) also covers the roof band and the full height range. This proxy omits advection, diffusion, other strain components and the wall-function treatment. It cannot identify a unique cause of the drift. Above the highest measurement the extended slope is an assumption even though U is held constant.

### Can changing the wall rescue the profile?

The smooth and rough diagnostics change only the ground roughness length to 0.05 and 0.20 mm, respectively, keeping the five-point inlet fixed at its 0.10 mm assumption. The peak k discrepancy at the building centre spans 25.41% to 14.26%. The rough case clears both reconstruction limits while failing all three drift limits and the residual check. None of these trials establishes the actual tunnel roughness. Obtain evidence of the floor treatment and upstream development before prescribing another value.

## Decision and scope

The fixed matrix is complete within the three-working-day limit. Preserve the negative result. A [future exploratory Case A comparison](PLAN.md) can pair empty and occupied domains under two contrasting inflows after checking the experimental coordinates. Show sensitivity to both inflows before interpreting building effects. Keep Cases C and D reserved. No production, design or comfort conclusions follow.

The new runs used serial OpenCFD v1912 patch 200626 processes running concurrently on a Debian 13 execution environment reporting an AMD EPYC 9V74, nine available logical CPUs and 9,967 MiB of visible memory. Solver wall times ranged from 112 to 478 seconds. These timings describe this host. A [local replay](REPRODUCE_021.md#one-run-on-a-second-machine) can record a separate machine’s evidence.
