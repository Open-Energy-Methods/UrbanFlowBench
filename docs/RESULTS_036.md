# Case A · Does moving the inlet preserve the approach flow?

**None of the six runs passed.** With a symmetry top, moving the inlet farther upstream reduced the largest error in turbulent kinetic energy k at the building station from 36.39% to 32.28%. The limit was 20%. At roof height the deficit actually grew, from 16.81% to 26.76%. Adding a smooth ceiling changed the maximum k error by at most 0.051 percentage points at fixed inlet distance. All three ceiling runs failed the transverse velocity residual check.

[Protocol committed before solving](https://github.com/Open-Energy-Methods/UrbanFlowBench/commit/4174431c55a4ee2e4b34a618b3e51707fb82ce68) · [All checks and locations](../results/development/summary.json) · [Station profiles](../results/development/profiles.csv) · [Reproduce](REPRODUCE_036.md)

![Six screens show velocity within the tunnel limit, persistent turbulence errors and much smaller differences at equal inlet distance](../results/development/comparison.svg)

## What changed

We ran six empty domains for 1,600 iterations each with serial OpenCFD v1912 patch 200626. The [stress18 prescription](RESULTS_033.md) and 0.18 mm floor roughness length were fixed. Moving the inlet 320 mm either side of the previous location adds or removes eight streamwise cells. The outlet remains at x = 1.64 m. The 54, 62 and 70 streamwise cells give 48,708, 55,924 and 63,140 cells with the same 11 lateral and 82 vertical divisions. The intended building centre remains at x = 0. No building was present.

At each distance we compared the original symmetry plane with a stationary smooth wall at the same 0.96 m height. The wall used no slip and standard k, ε and turbulent viscosity wall functions. The numerical ceiling is higher than the 0.9 m experimental tunnel and the top cell centre is 16.88 mm from it. The inlet profile still extends to the ceiling. This tests one boundary treatment on the existing mesh. It does not resolve the experimental ceiling layer, replace the upstream hardware or establish mesh independence.

## Maximum errors (%)

| Run | U drift | k drift | ε drift | U vs tunnel | k vs tunnel |
| --- | ---: | ---: | ---: | ---: | ---: |
| sym52 | 8.32 | 36.67 | 78.40 | 6.55 | 36.39 |
| sym84 | 9.23 | 34.71 | 77.36 | 5.76 | 32.86 |
| sym116 | 10.10 | 35.52 | 76.67 | 5.19 | 32.28 |
| wall52 | 9.26 | 36.66 | 78.39 | 6.43 | 36.38 |
| wall84 | 10.35 | 34.64 | 77.29 | 5.48 | 32.83 |
| wall116 | 11.38 | 35.45 | 76.53 | 5.56 | 32.23 |

Drift is the maximum absolute departure from the prescribed local value across 423 cells per run. Limits are 5% for streamwise velocity U, 10% for k and 15% for dissipation ε. The tunnel columns compare the centre plane with the measured approach profile at 17 heights. The limits are 10% and 20%. The same profile informed the inlet, so this is a reconstruction check.

All six cases exceeded every drift limit. The largest U drift occurred near the outlet at x = 1.62 m and z = 53.71 mm. The largest ε drift occurred just before the centre at x = −0.02 m and z = 10 mm. The largest k drift shifted from x = −0.02 m and z = 18.89 mm in the short cases to x = 1.62 m and z = 121.12 mm in the other four. The [summary](../results/development/summary.json) gives the full coordinates.

## Centre errors (%)

| Run | U at 20 mm | k at 20 mm | U at 160 mm | k at 160 mm |
| --- | ---: | ---: | ---: | ---: |
| sym52 | -0.53 | -36.39 | +0.71 | -16.81 |
| sym84 | +0.08 | -32.86 | +1.23 | -22.92 |
| sym116 | +1.08 | -31.70 | +1.73 | -26.76 |
| wall52 | -0.41 | -36.38 | +0.78 | -16.81 |
| wall84 | +0.35 | -32.83 | +1.40 | -22.89 |
| wall116 | +1.52 | -31.62 | +2.01 | -26.71 |

Errors here are signed relative to the measured values at the same height. Increasing the approach length reduces the deficit at 20 mm while increasing it at roof height. The worst k tunnel error is at 20 mm in the short and reference cases and at 40 mm in the long cases. A lower maximum therefore conceals a deterioration elsewhere.

## Paired changes (percentage points)

| First minus second | U drift | k drift | ε drift | U vs tunnel | k vs tunnel |
| --- | ---: | ---: | ---: | ---: | ---: |
| sym52 − sym84 | -0.916 | +1.961 | +1.039 | +0.790 | +3.530 |
| sym116 − sym84 | +0.864 | +0.811 | -0.684 | -0.575 | -0.585 |
| wall52 − wall84 | -1.088 | +2.024 | +1.091 | +0.942 | +3.552 |
| wall52 − sym52 | +0.946 | -0.009 | -0.013 | -0.129 | -0.011 |
| wall84 − sym84 | +1.118 | -0.072 | -0.064 | -0.281 | -0.033 |
| wall116 − wall84 | +1.025 | +0.818 | -0.760 | +0.077 | -0.602 |
| wall116 − sym116 | +1.279 | -0.065 | -0.140 | +0.372 | -0.050 |

Each entry is a difference of maximum absolute errors. A positive change is worse. No pair improves all five metrics together. In the symmetry cases the longest domain improves both tunnel maxima relative to sym84, while U and k drift increase by 0.864 and 0.811 percentage points. At each distance the wall raises U drift. Interpret all wall comparisons as diagnostics given their residual failures.

## Equal travel distance (%)

| Run | U at x = 0 | k at x = 0 | ε at x = 0 | U matched | k matched | ε matched |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| sym52 | 0.9356 | 8.269 | 21.31 | 5.664e-05 | 2.456e-05 | 3.873e-05 |
| sym116 | 1.043 | 5.022 | 12.15 | 2.741e-05 | 1.193e-05 | 1.872e-05 |
| wall52 | 1.055 | 8.23 | 21.29 | 0.000228 | 9.914e-05 | 0.0001559 |
| wall116 | 1.216 | 4.994 | 12.12 | 0.0001212 | 5.273e-05 | 8.281e-05 |

For each ceiling separately, the reference is the centre of its 0.84 m run. The first three columns compare each alternative at x = 0. The last three instead compare the short case at x = +0.32 m and the long case at x = −0.32 m. These positions are all 0.84 m downstream of their respective inlets. Each entry is the maximum absolute difference relative to the reference at the same height.

**The differences largely follow the distance travelled from the inlet.** For the numerically passing symmetry cases, differences in k of 8.27% and 5.02% at the building station fall below 0.000025% when travel distance is matched. In this control the distance to the outlet differs by 320 mm from the reference, so the residual differences include any effect of the changed outlet proximity. The result is specific to these aligned grids and this empty flow. Separate experimental station profiles remain unavailable.

## Numerical checks

| Run | Solver (s) | Peak residual | Max abs(Uy) (m/s) | Flux mismatch | Change (%) | Numerics |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| sym52 | 238.3 | 0.000803 (Uy) | 2.54e-07 | 3.41e-14 | 4.81e-08 | Pass |
| sym84 | 272.0 | 0.000819 (Uy) | 2.54e-07 | 1.48e-13 | 6.82e-08 | Pass |
| sym116 | 295.1 | 0.000774 (Uy) | 2.54e-07 | 6.61e-13 | 1e-07 | Pass |
| wall52 | 229.7 | 0.00208 (Uy) | 1.75e-05 | 1.75e-10 | 2.29e-10 | Fail |
| wall84 | 262.3 | 0.00362 (Uy) | 1.75e-05 | 4.62e-10 | 5.4e-11 | Fail |
| wall116 | 291.2 | 0.00198 (Uy) | 1.75e-05 | 5.47e-11 | 0 | Fail |

The residual column is the largest initial residual over the final 50 iterations. The limit is 0.001. The flux and stationarity limits are 10⁻⁵ relative and 1% of the prescribed value respectively. A zero change means equal values at the saved precision. Every mesh passed basic checkMesh checks with peak aspect ratio 68.73. No solver logged a bounding message. The three wall cases exceeded only the Uy residual limit among numerical checks. Their small absolute lateral velocities do not override the frozen criterion. Solver seconds are elapsed times on the execution host with six simultaneous serial processes.

The sym84 replay matched the original stress18 dictionaries, all 472 overlapping cells for U, k and ε at both saved checkpoints, final inlet and outlet flow rates, and the 50-step residual record exactly. An alternate calculation from the raw mesh and fields recovered all 918 station values to within 7.75 × 10⁻¹³ relative and the 18 drift maxima to within 5.14 × 10⁻¹³ percentage points. Top normal volume flux was zero in every case. These checks cover arithmetic and reproducibility.

## Decision

Stop this matrix. Keep the existing inlet decision, model selection hold and independent C/D reservation. Moving the inlet shifts the point on the developing profile that we sample. Neither the tested lengths nor the smooth ceiling solved the k deficit. The next useful evidence would be separate upstream measurements and the tunnel roughness layout. The [previous station comparison](RESULTS_035.md) explains why an average alone cannot determine how the real flow developed.
