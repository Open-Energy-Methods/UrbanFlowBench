# Case A · Does a consistent neutral log layer reproduce the tunnel profile?

**None of the seven cases qualified.** The wall correction removed the local dissipation mismatch. It did not solve the turbulence deficit. On the measured-inlet series, the worst tunnel error in turbulent kinetic energy k went from 32.86% to 35.21% with the adjusted destruction coefficient and then to 33.90% with the matched floor. All three of those runs passed the numerical checks.

[Protocol committed before solving](https://github.com/Open-Energy-Methods/UrbanFlowBench/commit/1b544c48504d7a6d55ec60e6e05911bb6ec553b9) · [Full metrics](../results/neutral/summary.json) · [Centre profiles](../results/neutral/profiles.csv) · [Reproduction](REPRODUCE_037.md)

![Centre-plane turbulent kinetic energy and the drift and reconstruction checks for all seven cases](../results/neutral/comparison.svg)

## What each run tests

The four log cases start from the original [equilibrium control](RESULTS_02.md). Each step carries forward the previous changes. The stress cases repeat the last two interventions with the [stress18 prescription](RESULTS_033.md) based on the measured approach profile.

| Run | Inlet and interior | Top | C₂ | Floor |
|---|---|---|---:|---|
| logBase | Log law | Symmetry | 1.92 | Original |
| logTop | Log law | Imposed shear | 1.92 | Original |
| logSource | Log law | Imposed shear | 1.871026 | Original |
| logMatched | Log law | Imposed shear | 1.871026 | Shifted |
| stressBase | stress18 | Symmetry | 1.92 | Original |
| stressSource | stress18 | Symmetry | 1.871026 | Original |
| stressMatched | stress18 | Symmetry | 1.871026 | Shifted |

The driven top supplies positive streamwise kinematic shear of 0.062278 m²/s² at 0.96 m, with zero normal velocity, zero gradients of pressure and k, and analytical ε. These changes form one boundary treatment. The stress series keeps symmetry because the tunnel data supply no upper traction. It therefore retains the [parallel-flow limitation](RESULTS_034.md). The sequence measures conditional effects. It cannot identify all interactions.

## Maximum errors (%)

| Run | U drift | k drift | ε drift | U vs tunnel | k vs tunnel |
| --- | ---: | ---: | ---: | ---: | ---: |
| logBase | 1.67 | 1.17 | 8.25 | 10.45 | 68.55 |
| logTop | 0.74 | 1.20 | 6.33 | 10.57 | 68.55 |
| logSource | 0.58 | 4.29 | 4.27 | 10.57 | 68.60 |
| logMatched | 0.69 | 2.43 | 6.16 | 10.56 | 68.60 |
| stressBase | 9.23 | 34.71 | 77.36 | 5.76 | 32.86 |
| stressSource | 9.06 | 37.21 | 77.77 | 6.02 | 35.21 |
| stressMatched | 8.73 | 36.63 | 76.92 | 7.00 | 33.90 |

The drift columns compare final U, k and ε with the inlet at 423 cells. Limits are 5%, 10% and 15%. Tunnel columns compare against the measured approach profile at the 17 centre-plane heights. Limits are 10% and 20%. The tunnel average informed the inlet, so this is a reconstruction test. The complete [summary](../results/neutral/summary.json) retains worst coordinates and individual verdicts.

All four log profiles passed the drift checks but failed both tunnel limits. The three driven-top cases also failed the Uy residual check. Every stress18 case passed the velocity reconstruction limit but failed the k comparison and all three drift limits.

## Centre errors (%)

| Run | U at 20 mm | k at 20 mm | U at 160 mm | k at 160 mm |
| --- | ---: | ---: | ---: | ---: |
| logBase | +2.26 | -52.75 | +0.12 | -68.08 |
| logTop | +2.01 | -52.74 | -0.02 | -68.08 |
| logSource | +2.03 | -54.28 | -0.01 | -68.18 |
| logMatched | +1.73 | -53.62 | +0.00 | -68.18 |
| stressBase | +0.08 | -32.86 | +1.23 | -22.92 |
| stressSource | +0.06 | -35.21 | +1.24 | -23.52 |
| stressMatched | -0.52 | -33.81 | +1.26 | -23.54 |

At roof height, logMatched gave 4.4912 m/s against 4.491 measured, yet k was 0.2075 against 0.652 m²/s². The roof speed sets the friction velocity, so the close speed match is expected. The worst k discrepancy for all four log runs occurs at 210 mm. For stressMatched the worst k discrepancy moved from 20 to 40 mm relative to stressBase.

## Changes in maximum errors (percentage points)

| First minus second | U drift | k drift | ε drift | U vs tunnel | k vs tunnel |
| --- | ---: | ---: | ---: | ---: | ---: |
| logTop − logBase | -0.936 | +0.036 | -1.917 | +0.116 | -0.003 |
| logSource − logTop | -0.161 | +3.087 | -2.065 | +0.001 | +0.049 |
| logMatched − logSource | +0.110 | -1.860 | +1.896 | -0.009 | +0.002 |
| stressSource − stressBase | -0.176 | +2.502 | +0.414 | +0.260 | +2.354 |
| stressMatched − stressSource | -0.331 | -0.585 | -0.854 | +0.976 | -1.314 |

Each row subtracts the earlier maximum absolute error from the later one. Positive means worse. The wall change improved all three stress-series drift metrics relative to stressSource, but the result still missed all three limits. No intervention improved all five metrics together.

## Why a constant k profile cannot pass this tunnel check

This is a **post hoc calculation**, separate from the frozen screens. The [17 observations](../data/A/AF_caseA.csv) range from 0.400 to 0.661 m²/s². Satisfying the 20% limit at the low value requires a constant k no greater than 0.480. At the high value it must be at least 0.5288. Those intervals do not overlap.

For extrema a and b, the best constant for the maximum relative error is 2ab/(a + b), obtained by equating the two endpoint errors. That gives k = 0.4984 m²/s² and a **minimum worst error of 24.60%**. The equilibrium inlet here gives only 0.2076. This bound applies to a strictly constant centre profile. It does not rule out a varying k profile or a different turbulence treatment. No fitted value was used in a solve.

## What changed in the equations

The [earlier balance audit](RESULTS_034.md) showed that a constant-stress log layer requires a compatible ε equation and a top boundary that supplies momentum. The analytical reference uses U at 160 mm of 4.491 m/s, z₀ = 0.1 mm, κ = 0.41 and friction velocity u★ = 0.249555 m/s. For this ideal high-Reynolds-number profile,

$$
U=\frac{u_*}{\kappa}\ln(1+z/z_0),\qquad k=\frac{u_*^2}{\sqrt{C_\mu}},\qquad \varepsilon=\frac{u_*^3}{\kappa(z+z_0)}.
$$

Production equals ε. Vertical turbulent diffusion of ε contributes κ²/(σ_ε √Cμ) times ε²/k. With C₁ = 1.44, Cμ = 0.09 and σ_ε = 1.3, the compatible destruction coefficient is

$$
C_2=C_1+\frac{\kappa^2}{\sigma_\varepsilon\sqrt{C_\mu}}=1.871025641.
$$

The source cases replace the standard 1.92 with this value throughout the domain. The change reduces destruction by 0.048974359 ε²/k at the same local state. No forcing was fitted to the tunnel errors. The derivation is specific to the high-Re log law. For stress18 the change is a transfer test with no guarantee of equilibrium.

### Analytical check before solving

Signed residuals below are percentages of each equation's own destruction integral. The [control](../neutral.py) reuses the v0.3.4 vertical operator with molecular viscosity set to zero. Subdivision changes the evaluation spacing only. Each error decreased on both refinements and finished within the frozen 0.1 percentage-point tolerance.

| Equation | Native | 2 subdivisions | 4 subdivisions | Exact |
|---|---:|---:|---:|---:|
| k, both | +0.6253 | +0.1554 | +0.0388 | 0 |
| ε, standard | −1.0214 | −2.1700 | −2.4556 | −2.5507 |
| ε, compatible | +1.5694 | +0.3907 | +0.0976 | 0 |

All seven CFD runs retained ν = 1.5 × 10⁻⁵ m²/s and the original 55,924-cell mesh. The high-Re reference is therefore an idealized control. It does not impose an exact discrete solution on OpenFOAM.

### Keeping the same momentum law at the floor

In the [v1912 implementation](REPRODUCE_037.md#implementation-references), the log-law wall stress uses ln(1 + y/z₀) while the ε wall function divides by κy. At the first cell centre y = 1.111 mm, this gives ε 9% above the shifted expression for z₀ = 0.1 mm and 16.2% above it for z₀ = 0.18 mm at the same local k. The matched cases use effective wall inputs

$$
\kappa_w=\kappa(1+z_0/y),\qquad
z_{0w}=\frac{y}{(1+y/z_0)^{\kappa_w/\kappa}-1}.
$$

This changes the ε and wall production denominators to κ(y + z₀). It preserves κ/ln(1 + y/z₀) at that first-cell distance, so identical U and k give identical drag. Actual shear can change as the solution changes. The resulting (κw, z₀w) pairs are (0.44690, 0.07847 mm) for the log runs and (0.47642, 0.12527 mm) for stress18. These are mesh-specific dictionary inputs. The physical roughness assumptions and inlet fields are unchanged. Both wall identities passed the pre-solve check within 10⁻¹⁰ relative error.

## Wall checks

| Run | Peak ε mismatch (%) | Mean shifted ε error (%) | Mean floor shear | Mean top shear |
| --- | ---: | ---: | ---: | ---: |
| logBase | 2.3e-05 | 9 | 0.062252 | 0 (symmetry) |
| logTop | 6.97e-05 | 9 | 0.061780 | 0.062278 |
| logSource | 1.58e-05 | 9 | 0.059751 | 0.062278 |
| logMatched | 3.22e-05 | 2.75e-07 | 0.061103 | 0.062278 |
| stressBase | 6.64e-09 | 16.2 | 0.079476 | 0 (symmetry) |
| stressSource | 1.08e-08 | 16.2 | 0.076470 | 0 (symmetry) |
| stressMatched | 7.22e-09 | -1.737e-12 | 0.079669 | 0 (symmetry) |

Shear is kinematic, in m²/s². The floor column is a positive drag magnitude reconstructed from the streamwise velocity difference and effective wall viscosity. The driven-top column uses the signed face minus cell velocity. Symmetry gives zero shear by definition. Peak ε mismatch compares saved first-cell ε to the configured local wall formula using the final k. The mean shifted error instead uses the physical κ(y + z₀) denominator throughout. These statistics cover 682 faces per boundary per run.

The matched floor removed the systematic 9% and 16.2% mismatches. Reconstructed momentum-law ratios agreed within 3 × 10⁻¹⁰ percent. The mean driven-top shear reproduced the imposed value in all three cases. Matching these local relationships did not force the floor and top tractions to be identical.

## Numerical checks

| Run | Solver (s) | Peak residual | Max abs(Uy) (m/s) | Flux mismatch | Change (%) | Numerics |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| logBase | 302.4 | 0.00043 (Uy) | 5.73e-07 | 2.24e-12 | 1.14e-05 | Pass |
| logTop | 308.6 | 0.0341 (Uy) | 1.23e-08 | 7.69e-12 | 1.61e-06 | Fail |
| logSource | 300.6 | 0.0214 (Uy) | 1.79e-08 | 1.79e-12 | 1.31e-05 | Fail |
| logMatched | 297.1 | 0.027 (Uy) | 8.04e-09 | 9.79e-12 | 1.78e-05 | Fail |
| stressBase | 285.4 | 0.000819 (Uy) | 2.54e-07 | 1.48e-13 | 6.82e-08 | Pass |
| stressSource | 284.5 | 0.000783 (Uy) | 2.54e-07 | 4.25e-13 | 7.94e-08 | Pass |
| stressMatched | 286.6 | 0.000538 (Uy) | 2.54e-07 | 4.63e-13 | 2.65e-08 | Pass |

The initial residual limit is 0.001 over the final 50 iterations. Flux mismatch is relative to the inlet with a 10⁻⁵ limit. Change is the largest difference between iterations 1400 and 1600 divided by the prescribed local value, with a 1% limit. Peak transverse velocity is reported for scale. Despite the small absolute velocities, all three driven-top cases exceeded the original Uy residual criterion. Their outcomes remain diagnostic. The other four passed the numerical checks.

Each case ran 1,600 iterations of serial OpenCFD v1912 patch 200626. Times are elapsed solver seconds for concurrent runs on the execution host. All seven passed basic mesh checks. Both baseline replays matched their original dictionary hashes, all 472 common cells at both checkpoints, final fluxes and the saved residual windows exactly. Recalculating from the full fields reproduced the 357 centre values within 1.25 × 10⁻¹² relative difference and all 21 drift maxima within 1.41 × 10⁻¹² percentage points.

## Decision

Close this matrix. Keep the original coefficients for the historical benchmark and retain the selection hold. The corrected formulation is useful as an analytical control. It does not justify replacing the Case A inlet. A further study should first establish whether independently supported, height-varying turbulence and upstream conditions can satisfy both the measured k and the incident shear. The [station averages](RESULTS_035.md) alone cannot establish that development. C and D remain reserved.
