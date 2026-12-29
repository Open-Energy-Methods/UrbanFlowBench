# Case C · Does adding a centre building change pedestrian wind speeds?

**The model improved on predicting no change in two of six comparisons.** Both involved a centre building twice as tall as its neighbours, with wind at 22.5° or 45°. In each, the model reduced mean absolute error in the change by about 41%. In the other four comparisons, predicting no change gave smaller errors. One of those four failed its numerical check.

[Method frozen before solving](https://github.com/Open-Energy-Methods/UrbanFlowBench/commit/ba00485cd35bf1a4d47da784a2dd41202ce60f90) · [Protocol](PROTOCOL_04.md) · [Replay](REPRODUCE_04.md) · [All scores](../results/array/summary.json) · [Data credit](../data/README.md)

## What changed when the centre filled in?

The tunnel array has eight surrounding cubes of side D = 0.20 m. At each of 120 locations per wind direction, subtract the speed with an open centre (0D) from the speed with a D or 2D centre building. Positive means faster. Each comparison uses the same IDs and 20 mm sampling height. The arrows indicate the flow direction in the CSV frame.

![Measured and simulated changes on a common scale. Orange indicates faster flow, blue slower flow. The failed 1D case at zero degrees carries an asterisk.](../results/array/changes.svg)

| Centre | Wind | Tunnel mean change | CFD mean change | Change MAE | Zero-change MAE | Same sign / opposite / ties |
|---|---:|---:|---:|---:|---:|---:|
| 1D | 0°* | −0.007 | −0.060 | 0.578 | 0.168 | 70 / 47 / 3 |
| 1D | 22.5° | +0.013 | −0.041 | 0.287 | 0.281 | 84 / 36 / 0 |
| 1D | 45° | +0.135 | −0.141 | 0.436 | 0.393 | 72 / 44 / 4 |
| 2D | 0° | +0.152 | +0.062 | 0.442 | 0.403 | 92 / 27 / 1 |
| 2D | 22.5° | +0.461 | +0.347 | **0.379** | 0.643 | 97 / 23 / 0 |
| 2D | 45° | +0.420 | +0.219 | **0.384** | 0.655 | 96 / 24 / 0 |

All speeds and errors are in m/s. MAE averages absolute differences across points. The zero-change baseline uses the measured open-centre speed as its prediction for each occupied layout. Ties mean either change was exactly zero. *The 1D run at 0° failed the checkpoint limit below. [All 720 paired changes](../results/array/changes.csv)

The 2D case at 0° illustrates the limit of counting sign matches. The model got the direction of change right at 92 of 120 points, yet its errors in magnitude outweighed that advantage. At 45° the 1D model even reversed the sign of the spatial mean change. These means weight sampled points equally and do not represent area averages.

## Absolute speed and the instrument

A thermistor reports mean scalar speed Vs. Steady RANS supplies the magnitude M of the mean velocity vector. In all nine configurations M was lower on average. The pooled difference M − Vs was **−0.358 m/s**, with **0.469 m/s MAE** and **0.573 m/s RMSE** over 1,080 readings. The normalized MAE of 19.26% uses the fixed approach speed at 20 mm, 2.434 m/s. It is not a mean of pointwise percentage errors.

![Tunnel scalar speed and simulated vector magnitude for each height and wind direction](../results/array/comparison.svg)

| Centre | Wind | Bias | MAE | MAE / Uref | RMSE | Vs below M / above RMS |
|---|---:|---:|---:|---:|---:|---:|
| 0D | 0° | −0.383 | 0.486 | 19.97% | 0.617 | 29 / 63 |
| 0D | 22.5° | −0.235 | 0.422 | 17.33% | 0.520 | 41 / 58 |
| 0D | 45° | −0.192 | 0.414 | 16.99% | 0.501 | 38 / 48 |
| 1D | 0°* | −0.436 | 0.514 | 21.13% | 0.647 | 22 / 83 |
| 1D | 22.5° | −0.289 | 0.440 | 18.07% | 0.525 | 33 / 68 |
| 1D | 45° | −0.468 | 0.571 | 23.44% | 0.677 | 18 / 81 |
| 2D | 0° | −0.473 | 0.500 | 20.55% | 0.593 | 13 / 90 |
| 2D | 22.5° | −0.349 | 0.424 | 17.40% | 0.518 | 22 / 67 |
| 2D | 45° | −0.393 | 0.449 | 18.43% | 0.533 | 14 / 80 |

With exact modelled moments and an ideal omnidirectional sensor, mean speed lies between M and √(M² + 2k). Of the [1,080 measurements](../results/array/comparison.csv), 230 fell below M and 638 exceeded that upper bound. The distinction between scalar and vector averaging alone cannot account for those 868 discrepancies under the stated assumptions. Instrument response, measurement uncertainty and errors in the simulated moments remain unresolved.

## Numerical checks and incident flow

All twelve meshes passed checkMesh and the cell, volume and boundary addressing checks. The four meshes contain 61,380–64,152 cells. Six cells per D in plan and peak aspect ratio 60.71 make this a coarse exploratory comparison. Each serial OpenCFD v1912 run took 600 SIMPLE steps, about 100–133 seconds on the [execution host](REPRODUCE_04.md). No runs were replaced.

**Eleven of twelve passed all numerical limits.** In the [1D, 0° run](../results/array/1D_0.csv), the maximum initial residual over the last 50 iterations was 0.000297, below 0.001. Nevertheless the velocity vector at ID 129 (x = 0.30 m, y = 0.25 m) changed by 0.359 m/s between iterations 500 and 600. That is 14.74% of Uref against a 1% limit. The final field is retained for diagnosis. The two checkpoints cannot distinguish physical unsteadiness from a numerical transient.

The empty controls settled numerically while the inlet profile changed substantially. At the array centre and 20 mm height, speed rose from 2.434 m/s to 3.124–3.188 m/s. The table gives maximum absolute relative differences across three stations and eleven heights per angle. The maxima can occur at different locations.

| Wind | Speed | k | ε |
|---|---:|---:|---:|
| 0° | 33.69% | 51.87% | 78.00% |
| 22.5° | 34.17% | 53.20% | 78.76% |
| 45° | 35.86% | 55.73% | 80.24% |

[Empty profiles](../results/array/drift.csv) · [Numerical evidence](../results/array/evidence.json)

The approach data supply only streamwise fluctuations. The model assumes isotropy, a dissipation length scale and a roughness length. Drift, coarse spatial resolution and the scalar-speed mismatch prevent attribution to any one cause. The paired comparisons also share a baseline and neighbouring probes, so the 720 changes are not independent replicates.

## Decision

Close Case C at the planned twelve solves. Keep the two useful directional comparisons and the failures together. The results support an exploratory benchmark only. They do not establish transferable predictive accuracy, annual comfort or the suitability of a building design. Proceed to [Case D](PLAN.md) with an instrument and geometry audit before any district scoring. Keep Case C out of future tuning.
