# Case A • Why the wake matters

**The computed wake stays in reverse flow too far downstream.** All six building calculations predict negative streamwise velocity at the last two centreline stations 10 mm above the floor. The tunnel measurements are positive at both. The result persists across three grids and two inlet prescriptions. Neither inlet qualified in the earlier empty-domain studies, so the cause remains open.

[Frozen study protocol](https://github.com/Open-Energy-Methods/UrbanFlowBench/commit/57c97ee2942daeea466a8caac792642c38e1e519) · [Reproduce the matrix](REPRODUCE_03.md) · [All scores](../results/building/summary.json) · [Measurement credit and licence](../data/README.md)

![Fine-grid centreline velocities at the four measured wake stations and four roof stations](../results/building/profiles.svg)

## What the station data resolve

The back face is at x = 40 mm. At x = 100 mm the two tunnel readings average −0.695 m/s. At x = 160 mm they average +0.224 m/s. This brackets the observed return to forward flow at the sampled height. At x = 260 mm the measured mean is +1.387 m/s, while the fine-grid predictions are −0.234 and −0.525 m/s. Neither computed series brackets a return. The four samples cannot locate wall reattachment or establish what happens beyond the last point.

At 10 mm above the roof, U is positive at all four tunnel stations and in all six runs. The measured inlet gives 2.698 m/s at the roof centre on the fine grid, compared with 1.250 measured and 1.679 with the equilibrium inlet. Positive U at this height still allows a thinner separation region underneath. Wall shear would be needed to locate separation.

![Plan view of observed and extra computed reversals at 60 locations](../results/building/reversal.svg)

Both fine grids identify the four near-floor locations where the measured mean U is negative. The measured inlet adds ten more and the equilibrium inlet adds eleven. Across the full 181 locations, 14 have measured reverse flow. Both calculations miss one of these, with 13 and 16 additional reversals respectively. A speed magnitude would conceal those sign errors.

## Where the velocity errors occur

Entries are mean absolute errors of signed U, as percentages of the measured roof-height approach speed (4.491 m/s). Each coordinate has equal weight. At repeated coordinates the absolute errors are averaged before combining locations. The final column weights all 186 IDs equally instead. Region definitions were [fixed in advance](PROTOCOL_03.md) and can overlap. Links open the per-ID comparisons in SI units.

| Grid and inlet | All 181 | 10 mm (60) | Wake (44) | Side (40) | Roof (16) | By ID |
|---|---:|---:|---:|---:|---:|---:|
| [Coarse measured](../results/building/coarse_measured_paired.csv) | 11.50 | 18.75 | 17.65 | 12.78 | 7.44 | 11.76 |
| [Coarse equilibrium](../results/building/coarse_equilibrium_paired.csv) | 14.70 | 20.55 | 22.90 | 12.65 | 12.34 | 14.92 |
| [Medium measured](../results/building/medium_measured_paired.csv) | 10.75 | 17.35 | 17.28 | 11.30 | 6.48 | 11.03 |
| [Medium equilibrium](../results/building/medium_equilibrium_paired.csv) | 13.64 | 18.88 | 22.24 | 11.15 | 10.71 | 13.88 |
| [Fine measured](../results/building/fine_measured_paired.csv) | 10.20 | 16.17 | 16.72 | 10.41 | 6.13 | 10.47 |
| [Fine equilibrium](../results/building/fine_equilibrium_paired.csv) | 12.99 | 17.73 | 21.56 | 10.10 | 10.04 | 13.24 |

The fine-grid U biases are −7.78% and −11.77% of the reference speed in measured and equilibrium order. For V the corresponding absolute errors are 3.08% and 3.65%, and for W they are 3.56% and 4.29%. The k errors are 2.85% and 2.94% of the **squared** reference speed. Component-wise bias, RMSE, maxima and row-weighted scores for all regions are in the [summary](../results/building/summary.json).

## How much of the difference survives the empty-domain comparison?

For each case pair, subtract the empty-domain U at each coordinate from the occupied-domain U. Call this change the building response. The table compares absolute differences between cases as percentages of 4.491 m/s. The experimental scores above always use the occupied velocity directly.

| Contrast | Occupied mean | Occupied peak | Response mean | Response peak |
|---|---:|---:|---:|---:|
| Coarse to medium, measured | 1.11 | 8.99 | 1.21 | 8.95 |
| Medium to fine, measured | 0.90 | 3.96 | 0.82 | 3.63 |
| Coarse to medium, equilibrium | 1.56 | 9.45 | 1.81 | 9.47 |
| Medium to fine, equilibrium | 0.99 | 4.97 | 0.97 | 4.90 |
| Change inlet, coarse | 4.89 | 22.97 | 3.44 | 19.29 |
| Change inlet, medium | 4.77 | 23.14 | 3.44 | 19.49 |
| Change inlet, fine | 4.92 | 23.95 | 3.62 | 20.31 |

Changing inlet has a larger mean effect than the last refinement in these runs. Even after subtraction, the largest fine-grid difference reaches 20.31% at the rear roof edge (40, 0, 170 mm). Subtraction cannot correct the effect of incoming turbulence on the building flow. The maximum medium-to-fine occupied changes occur near the side at (0, −70, 10 mm). A small average grid change gives little assurance at an individual point.

## Empty-domain check on the new grids

Peak drift compares nine native profiles to their prescribed values. Reconstruction compares the empty centre plane to the [17 approach heights](../results/building/approach.csv). Both use local denominators and are percentages. These supplementary checks share the earlier limits for context. The new meshes and shorter iteration budget preclude replacing the original qualification runs.

| Inlet | U drift | k drift | ε drift | U reconstruction | k reconstruction |
|---|---:|---:|---:|---:|---:|
| Earlier limits | 5 | 10 | 15 | 10 | 20 |
| Coarse measured | 16.09 | 17.59 | 42.82 | 5.54 | 27.70 |
| Medium measured | 16.57 | 19.73 | 45.54 | 5.58 | 25.42 |
| Fine measured | 17.07 | 20.80 | 46.95 | 5.55 | 23.72 |
| Coarse equilibrium | 0.81 | 7.22 | 24.20 | 10.47 | 68.55 |
| Medium equilibrium | 0.87 | 7.26 | 24.40 | 10.45 | 68.56 |
| Fine equilibrium | 0.92 | 7.12 | 24.38 | 10.45 | 68.56 |

All 12 runs passed the v0.3 numerical checks. The largest initial residual over the last 50 iterations was below 0.000379. Maximum relative flux mismatch was below 9.3 × 10⁻⁹ and maximum normalized checkpoint change was below 0.043%. No bounding messages appeared. All six empty domains still exceed at least one earlier profile limit. The earlier failed decisions stand.

## Decision

Keep Case A exploratory. The shared wake discrepancy justifies testing near-wake resolution and turbulence treatment under a separate protocol. First resolve the incident-flow and Reynolds-number questions in the [physical frame note](PROTOCOL_03.md#physical-frame). The present matrix cannot attribute the discrepancy to a single cause or select a closure. Keep C and D reserved.
