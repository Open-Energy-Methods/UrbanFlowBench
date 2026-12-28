# Case A · Can the incident flow remain parallel?

**The incident shear profile conflicts with exact parallel flow under the modelled boundaries.** In the empty domain at the building station, the stress18 solution still relies on horizontal transport to balance both turbulence equations. A solution can settle in time while continuing to change with distance. This explains why solver convergence alone cannot qualify the inlet.

[Scope fixed before reconstruction](https://github.com/Open-Energy-Methods/UrbanFlowBench/commit/8b843a4cf6b79b08a99eb5e7b232ff1ed01f6038) · [Protocol](PROTOCOL_034.md) · [All terms and bands](../results/balance/summary.json) · [Reproduction](REPRODUCE_034.md)

![Measured shear and parallel-flow constraints alongside the reconstructed turbulence balances](../results/balance/budget.svg)

This retrospective diagnostic uses the six [v0.3.3 empty-domain runs](RESULTS_033.md). The earlier outcomes were known. The calculation changes no parameters or qualification limits. The reported stress and turbulence profiles are averages over three tunnel stations. Their separate histories and measurement uncertainties are unavailable.

## 1. What momentum conservation requires

Assume a steady, neutral, incompressible flow with U = U(z), zero crossflow, no body force and no horizontal variation of the turbulence. The streamwise momentum equation reduces to

$$
\frac{d\tau_{tot}}{dz}=\frac{\partial p_{kin}}{\partial x},
\qquad \tau_{tot}=\nu\frac{dU}{dz}-\overline{u'w'}.
$$

Under these assumptions the pressure gradient is constant. The inlet imposes zero normal pressure gradient and the outlet fixes the kinematic pressure at zero. An exactly parallel solution extending through these boundaries would therefore require constant shear. The symmetry top at H = 0.96 m requires zero shear there, so that constant would have to be zero. A rough floor carrying nonzero stress cannot coexist with those conditions in exact parallel equilibrium. The finite CFD domain allows spatial development and a nonuniform pressure gradient.

For scale, relax the top condition and fit a free constant. Then separately allow a uniform pressure gradient and enforce zero shear at the top, giving τ = a(H − z). The comparisons use equal weights for the 16 legible [Reynolds stresses](../experiments/meng_hibi_tau.csv) from 10 to 300 mm plus ν times the five-point slope estimate. The damaged 230 mm entry is omitted.

| Total shear, m²/s² | 10 mm | 160 mm | RMS difference over 16 heights |
|---|---:|---:|---:|
| Tunnel estimate | 0.02153 | 0.14209 | — |
| Constant | 0.11378 | 0.11378 | 0.04260 |
| Linear with zero at the top | 0.12590 | 0.10602 | 0.05252 |

The two fits describe constraints, with no change to the CFD pressure conditions. The measured rise through the lower layer is incompatible with either idealization taken literally. This does not establish how the tunnel flow evolved, how much each boundary contributed to the CFD drift or whether a finite domain could meet the existing tolerances.

## 2. A check with an analytical solution

Use the [standard k–ε equations](https://doc.openfoam.com/2212/tools/processing/models/turbulence/ras/linear-evm/rtm/kEpsilon/) and coefficients checked against the v1912 run logs. For the high-Reynolds-number control only, set molecular viscosity to zero, u★ = 0.3 m/s, z₀ = 0.1 mm, U = (u★/κ) ln(1 + z/z₀), k = u★²/√Cμ and ε = u★³/[κ(z + z₀)]. This local interior solution assumes constant stress. It does not satisfy the symmetry top.

Production equals ε. Vertical turbulent diffusion of ε divided by ε²/k is κ²/(σ_ε √Cμ). Balancing the ε equation requires

$$
\kappa=\sqrt{\sigma_\varepsilon(C_2-C_1)\sqrt{C_\mu}}=0.432666
$$

for Cμ = 0.09, C₁ = 1.44, C₂ = 1.92 and σ_ε = 1.3. See also the [neutral boundary-layer derivation](https://pmc.ncbi.nlm.nih.gov/articles/PMC7371766/). With the project's log-law κ of 0.41 the ideal ε residual is −2.551% of destruction. The experimental inlet has varying k and estimated ε, so this number cannot be attributed directly to its drift.

| Signed residual as % of destruction | Native | 2 subdivisions | 4 subdivisions | Exact |
|---|---:|---:|---:|---:|
| k, both controls | +0.625 | +0.155 | +0.039 | 0 |
| ε, compatible κ | +1.585 | +0.395 | +0.099 | 0 |
| ε, κ = 0.41 | −1.021 | −2.170 | −2.456 | −2.551 |

The errors fall by about four each time the vertical spacing halves. These are checks on the interior operator. No wall constants were adjusted.

## 3. If the prescribed profiles stayed unchanged downstream

For each inlet, keep the original ε rule and differentiate the prescribed U on the evaluation grid. Set advection and horizontal diffusion to zero. Use ν = 1.5 × 10⁻⁵ m²/s, νₜ = Cμ k²/ε, G = νₜ(dU/dz)² and effective diffusivity ν + νₜ/σ with σₖ = 1 and σ_ε = 1.3. The two source and destruction pairs are (G, ε) and (C₁Gε/k, C₂ε²/k).

For each equation define R = production − destruction + diffusion − advection. The signed percentage is 100 Σ(VR)/Σ(V destruction). The absolute percentage uses Σ(V|R|) in the numerator. The latter exposes cancellation between heights. Values above 100% are possible.

| Inlet | Signed k, native → 2 → 4 (%) | Signed ε, native → 2 → 4 (%) | Absolute k / ε at 4 (%) |
|---|---:|---:|---:|
| Shear | −5.8 → −3.2 → −1.2 | +16.5 → +17.1 → +18.1 | 155.6 / 203.7 |
| Stress | −70.1 → −69.1 → −68.4 | −83.8 → −84.1 → −84.0 | 106.3 / 93.2 |
| Production | +174.1 → +180.1 → +185.0 | +176.2 → +181.6 → +185.1 | 517.8 / 987.1 |

The stress prescription leaves a substantial deficit in both equations across subdivisions. Even the small signed k result for the shear rule hides large local differences. The inlet functions interpolate piecewise data. Changes in slope concentrate second derivatives near knots, and the absolute integrals remain resolution sensitive. These diagnostics cannot rank the inlets or demonstrate CFD grid convergence. Each pair of floor roughnesses shares an inlet function.

## 4. What balances the saved flow at the building station?

The reconstruction uses 47 native heights and two centreline columns at x = ±20 mm, with no building present. Each entry below is a signed contribution in percent of the corresponding destruction integral. Add each row to −100% for destruction. Advection appears with its **minus sign already applied**. Horizontal includes both x and y. Rounding can affect the sum.

| stress18 band | Equation | Production | Horizontal diffusion | Vertical diffusion | −Horizontal advection | −Vertical advection |
|---|---|---:|---:|---:|---:|---:|
| Full | k | 80.42 | +0.12 | −3.98 | +22.97 | +0.47 |
| Full | ε | 63.69 | +0.07 | +20.61 | +15.99 | −0.35 |
| Lower | k | 89.01 | −0.01 | +13.63 | −2.79 | +0.15 |
| Lower | ε | 68.16 | 0.00 | +33.67 | −1.43 | −0.40 |
| Roof | k | 75.59 | +0.23 | −14.59 | +37.77 | +1.01 |
| Roof | ε | 56.68 | +0.19 | −3.88 | +46.95 | +0.05 |

For k, production supplies 80.42% of dissipation while net diffusion removes another 3.87%. The remaining 23.44% comes from the signed advection term. Near the floor, vertical diffusion supplies k and horizontal advection has the opposite sign. The full-band balance cannot be used to assign the earlier 20 mm point error to a single cause.

Selection by cell centre gives actual integration faces of 8.889–296.469 mm (full, 94 cells), 8.889–40.000 mm (lower, 22) and 137.750–183.856 mm (roof, 12). The one-dimensional subdivisions retain the same faces.

| Full band | k production (%) | −Horizontal advection, k / ε (%) | Absolute residual, linear k / ε (%) | Absolute residual, upwind k / ε (%) |
|---|---:|---:|---:|---:|
| shear10 | 89.96 | 17.85 / 11.08 | 0.005 / <0.001 | 0.223 / 0.068 |
| shear18 | 90.38 | 16.60 / 8.48 | 0.003 / <0.001 | 0.196 / 0.042 |
| stress10 | 79.45 | 24.32 / 19.72 | 0.005 / 0.001 | 0.630 / 0.565 |
| stress18 | 80.42 | 22.97 / 15.99 | 0.003 / 0.001 | 0.643 / 0.495 |
| production10 | 99.76 | 13.49 / 3.72 | 0.055 / 0.017 | 0.697 / 0.324 |
| production18 | 99.61 | 12.26 / 2.18 | 0.032 / 0.034 | 0.626 / 0.307 |

In each pair, the larger roughness length reduces the full-band horizontal contribution. The term persists under all three rules. Both shear controls failed the earlier transverse velocity residual criterion. All six failed profile preservation.

The [operator](../balance.py) uses the full deviatoric strain contraction for G, saved νₜ, face-normal diffusion and outward volume flux times the face-to-cell scalar difference. The maximum cell flux mismatch |Σφ|/Σ|φ| was 8.25 × 10⁻¹². Linear and upwind reconstructions use the same fields. The original solver used bounded limitedLinear 1. These estimates are neither the discrete solver residuals nor bounds on CFD error.

## Decision

Close the parallel-flow audit. Keep model selection and transfer to C and D blocked. A useful next test would compare spatial development over the three equivalent station positions in the existing empty-domain solutions. Retain the original drift verdict and report the three-station average separately. Only separate experimental profiles could check the station-to-station change directly.
