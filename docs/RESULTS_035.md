# Case A · Does three-station averaging explain the turbulence deficit?

**No.** In stress18 at 20 mm, turbulent kinetic energy k was 32.86% below the tunnel reference using the centre plane and 33.65% below it using the three-station mean. Even the largest of the three simulated values was 31.70% low. Any nonnegative weighted average of those three k values must therefore miss the earlier 20% reference limit at this height.

[Protocol fixed before extraction](https://github.com/Open-Energy-Methods/UrbanFlowBench/commit/ed3ff4e0bfcb65fc8ac8b5b10088ef115dd56705) · [Profiles](../results/stations/profiles.csv) · [All metrics](../results/stations/summary.json) · [Reproduction](REPRODUCE_035.md)

![At 20 mm k increases downstream and at roof height it falls. Both means remain below the tunnel average.](../results/stations/comparison.svg)

## What was compared

The [earlier source audit](RESULTS_033.md#what-the-experiment-establishes) identifies the incident profile as an average over three empty-tunnel positions, x/b = −4, 0 and +4. With b = 80 mm, the corresponding numerical stations are x = −320, 0 and +320 mm at y = 0. We reused the six final empty-domain solutions. No building was present.

For each of 17 heights we took the arithmetic mean of the three local streamwise velocities, and separately of modelled k and ε. Equal weights and direct averaging of k are assumptions. The individual experimental profiles and detailed averaging procedure are unavailable. In particular, averaging local k can differ from computing k from averaged fluctuation amplitudes. The weighting bound above applies only to averages of the three simulated k values.

The [reference profile](../data/A/AF_caseA.csv) also informed the inlet. Agreement measures reconstruction of that target. The measured spatial change is unknown. The ε results describe simulation behaviour only.

## Where the average hides spatial changes

The preselected stress18 case gave the following values at iteration 1600. U is in m/s, k in m²/s² and ε in m²/s³. Each signed error uses the tunnel value at the same height as denominator.

| Height | Field | −320 mm | Centre | +320 mm | Mean | Tunnel | Centre error | Mean error |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 20 mm | U | 3.1582 | 3.1774 | 3.2092 | 3.1816 | 3.175 | +0.08% | +0.21% |
| 20 mm | k | 0.2780 | 0.2934 | 0.2985 | 0.2900 | 0.437 | −32.86% | −33.65% |
| 20 mm | ε | 2.4897 | 2.6399 | 2.7117 | 2.6138 | — | — | — |
| 160 mm | U | 4.5229 | 4.5464 | 4.5686 | 4.5460 | 4.491 | +1.23% | +1.22% |
| 160 mm | k | 0.5424 | 0.5026 | 0.4775 | 0.5075 | 0.652 | −22.92% | −22.16% |
| 160 mm | ε | 1.3948 | 1.1781 | 1.0350 | 1.2026 | — | — | — |

At roof height, k fell by **12.90% of its centre value** between the outer stations, while the mean was only 0.98% above the centre. Near the floor, the direction reversed. At 20 mm, k rose by 6.99% of its centre value and the mean lay 1.17% below it.

For upstream, centre and downstream values A, B and C, the mean minus the centre is (A − 2B + C)/3. A linear trend cancels exactly, even when C − A is large. Agreement between the mean and centre alone gives little evidence of a horizontally uniform flow.

| stress18 field | Largest end-to-end change | Height | Largest mean minus centre | Height |
|---|---:|---:|---:|---:|
| U | +1.89% | 60 mm | +0.13% | 20 mm |
| k | −13.02% | 140 mm | +1.37% | 100 mm |
| ε | −32.59% | 120 mm | +3.74% | 80 mm |

Both columns divide by B and retain the sign at the largest magnitude. The extrema can occur at different heights. The [transport audit](RESULTS_034.md) likewise found opposite signs of horizontal k advection in the lower and roof bands.

## All six runs

Maximum absolute percentage errors against the tunnel profile, with height in mm in parentheses. The earlier reference limits were 10% for U and 20% for k.

| Run | U centre | U mean | k centre | k mean |
|---|---:|---:|---:|---:|
| shear10 | 5.95 (40) | 5.85 (40) | 20.77 (10) | 20.47 (10) |
| shear18 | 5.59 (40) | 5.52 (40) | 15.38 (10) | 15.18 (10) |
| stress10 | 4.10 (60) | 4.12 (60) | 36.66 (10) | 37.27 (10) |
| **stress18** | **5.76 (10)** | **5.70 (10)** | **32.86 (20)** | **33.65 (20)** |
| production10 | 8.76 (20) | 8.61 (20) | 8.28 (250) | 7.88 (100) |
| production18 | 8.04 (40) | 7.92 (40) | 8.03 (250) | 7.71 (100) |

The next table averages absolute percentage errors equally over heights. Each shift is the largest pointwise change in signed error, in percentage points, from replacing the centre value with the mean.

| Run | U average error, centre → mean (%) | U shift (pp) | k average error, centre → mean (%) | k shift (pp) |
|---|---:|---:|---:|---:|
| shear10 | 1.95 → 1.93 | −0.111 | 9.15 → 9.07 | +0.359 |
| shear18 | 1.75 → 1.74 | −0.075 | 8.75 → 8.66 | +0.301 |
| stress10 | 1.48 → 1.49 | +0.051 | 24.55 → 24.12 | +0.958 |
| stress18 | 1.69 → 1.70 | +0.132 | 24.08 → 23.65 | +1.014 |
| production10 | 2.92 → 2.86 | −0.153 | 5.70 → 5.27 | −0.829 |
| production18 | 2.63 → 2.58 | −0.136 | 5.10 → 4.76 | −0.802 |

The mean reduced the height-averaged k error in all six runs, but increased the worst error for both stress cases. The change in sampling did not move any case across either reference limit. All six failed the earlier drift checks. The shear controls also failed the transverse velocity residual criterion.

## Checks and decision

The largest relative change between iterations 1400 and 1600 at any sampled station, field or height was 9.39 × 10⁻⁸% (shear18, ε, upstream at 300 mm). This checks the stability of the sampled values only. A second calculation using mesh vertices and reversed interpolation order reproduced all 918 final values within 6.23 × 10⁻¹³ relative difference.

Keep the [original decision](../results/stress/decision.json). Close the averaging question for these six cases. A useful next step is to seek the three separate incident profiles and information on how the tunnel turbulence statistics were combined. Without them the simulated station differences cannot be checked directly. Model selection and independent transfer to C and D remain on hold.
