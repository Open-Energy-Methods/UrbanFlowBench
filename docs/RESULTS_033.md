# Case A · Does measured shear stress improve the inlet?

**No inlet qualified.** The preselected stress18 case passed all numerical checks. At 20 mm above the floor it predicted 3.177 m/s against 3.175 measured, a difference of just 0.077%. At that same height, turbulent kinetic energy k was 0.293 against 0.437 m²/s², **32.86% low**. This exceeds the 20% limit. All six runs also exceeded the limits for changes in the prescribed profiles as they crossed the empty domain.

[Protocol frozen before solving](https://github.com/Open-Energy-Methods/UrbanFlowBench/commit/254a54500ab13203e76f965e414a0af1e43383f6) · [Decision and worst locations](../results/stress/decision.json) · [17-height profiles](../results/stress/profiles.csv) · [Reproduction](REPRODUCE_033.md)

![Six inlet screens and signed errors at the 17 measured heights](../results/stress/qualification.svg)

## What the experiment establishes

[Meng and Hibi (1998), sections 2.1–2.3 and Table 1](https://www.jstage.jst.go.jp/article/jawe1982/1998/76/1998_76_55/_pdf/-char/en) describe a 7 m test section, 1.1 m wide and 0.9 m high. They placed the model 4.6 m downstream of the entrance. The category IV boundary layer used 600 mm spires, a 100 mm fence and roughness elements of 60, 20 and 10 mm. Those dimensions describe upstream hardware. Converting any one of them directly into a floor roughness length would be unjustified.

The [AIJ overview, section 3.1](https://doi.org/10.1002/2475-8876.70083) describes a nominal power-law exponent of 0.27 and quotes a roof-height speed of 5.1 m/s. We retain **4.491 m/s** because the original Table 1 at z/b = 2, the [pinned CSV](../data/A/AF_caseA.csv) and the legacy workbook agree at that height. The paper's 6.75 m/s tunnel setting is distinct from the local roof-height value. The [width convention](CASE_A.md#reynolds-number-and-probe-height) gives Re ≈ 24,000.

The original incident profile averages three stations at x/b = −4, 0 and +4 without the building. In this coordinate system those stations lie at −320, 0 and +320 mm. The single profile cannot recover the three individual histories or uniquely prescribe conditions at the numerical inlet at −840 mm. Our idealized domain retains symmetry boundaries and a uniform rough-wall treatment. It omits the physical upstream devices and tunnel walls.

The original table additionally reports τ = −mean(u′w′), the kinematic Reynolds shear stress. Neither the [AIJ approach CSV nor the legacy Inflow sheet](../data/README.md#case-a-shear-stress) contains this column. The paper provides no measured ε profile here. We used 23 legible stress values and interpolated across the damaged 230 mm entry. All roughness and ε choices remain modelling assumptions.

## How the assumptions differ

Let S denote the five-point estimate of dU/dz. The [linear eddy-viscosity relation](https://doc.openfoam.com/2306/tools/processing/models/turbulence/ras/linear-evm/rtm/kEpsilon/) gives ν_t = Cμ k²/ε. Under simple shear, modelled stress is ν_t S. Setting production equal to ε then requires τ = √Cμ k. At 10 mm, the experiment gives τ = 0.021 m²/s² and k = 0.400 m²/s². With Cμ = 0.09 the equilibrium stress would be 0.120 m²/s², **5.71 times** the table value.

| Rule | How ε is set | ε at 10 mm (m²/s³) |
|---|---|---:|
| shear | Model local equilibrium, √Cμ k S | 4.236 |
| stress | Match τ under simple shear, Cμ k² S / τ | 24.205 |
| production | Use estimated experimental production, τ S | 0.741 |

The [24-height calculation](../results/stress/assumptions.csv) shows how the ratios vary with height. These formulas can agree only under the assumed local balance. The difference does not establish a measurement error. Stress matching at the inlet depends on the fitted gradient, and transport changes the local gradient, k and ε. As an additional diagnostic, the [centre-plane stress estimate](REPRODUCE_033.md#supplementary-stress-estimate) for stress18 reaches 0.0805 m²/s² at 10 mm. It was excluded from the qualification decision.

Each pair changes the ground roughness length from 0.10 to 0.18 mm, indicated by the suffix 10 or 18. The latter follows a [published Case A simulation](https://doi.org/10.1016/j.jweia.2022.105078). It is a modelling precedent. Neither value has been established as the effective roughness of the experimental floor. The inlet functions remain fixed within each pair.

## Frozen qualification results

Drift is the maximum absolute relative departure from the imposed profile over nine columns at native heights between 10 and 300 mm. Reconstruction is the maximum absolute relative difference from the 17 measured levels at x = y = 0. The observations also inform the inlet. Reconstruction alone cannot establish predictive accuracy.

| Run | U drift ≤ 5% | k drift ≤ 10% | ε drift ≤ 15% | U reconstruction ≤ 10% | k reconstruction ≤ 20% | Peak initial residual ≤ 0.001 |
|---|---:|---:|---:|---:|---:|---:|
| shear10 | 13.68% | 27.09% | 44.44% | 5.95% | 20.77% | **0.001683** |
| shear18 | 12.07% | 24.08% | 64.79% | 5.59% | 15.38% | **0.001532** |
| stress10 | 10.21% | 36.76% | 81.59% | 4.10% | 36.66% | 0.000415 |
| **stress18** | **9.23%** | **34.71%** | **77.36%** | **5.76%** | **32.86%** | 0.000819 |
| production10 | 17.02% | 19.15% | 770.97% | 8.76% | 8.28% | 0.00000921 |
| production18 | 15.01% | 14.65% | 953.41% | 8.04% | 8.03% | 0.00000987 |

- **stress18** had maximum U and k drift at x = 1.62 m, at heights of 53.71 and 121.12 mm respectively. Peak ε drift occurred just upstream of the centre at x = −20 mm and z = 10 mm.
- **shear18 and both production runs** met both centre reconstruction limits. All three failed the profile drift checks. The production18 ε drift of 953.41% corresponds to a change from 0.741 to 7.809 m²/s³ at z = 10 mm in the outlet-adjacent column. The small prescribed denominator amplifies the percentage.
- **Roughness sensitivity** varied with the ε model. Raising the ground setting reduced peak k drift by 3.01, 2.05 and 4.50 percentage points for shear, stress and production. Peak ε drift changed by +20.35, −4.23 and +182.44 points respectively. These are differences of maxima, which may occur in different cells.

## Verification and decision

All six 55,924-cell runs completed 1,600 iterations and passed checkMesh. The saved k and ε fields were positive at both checkpoints. No bounding messages appeared. Relative flux imbalance stayed below 10⁻¹¹ and sample changes stayed below 0.00001% of their imposed values. Both shear runs failed the Uy initial residual limit over the final 50 iterations. Four runs passed all numerical checks.

The shear10 replay matched the [earlier shear5](../results/sensitivity/shear5/) dictionary hashes, all 2,832 saved scalar values, residual window and boundary fluxes exactly. The [independent extraction code](../scripts/check_stress.py) verified the six sets of saved fields. Reconstructed centre profiles agreed within 3.2 × 10⁻¹⁰ in their respective SI units and estimated stress within 1.1 × 10⁻¹⁰ m²/s². These checks use the same simulations.

**Stop the six-run investigation.** No control can replace stress18. Before proposing another inlet, seek separate upstream and downstream profiles, a floor layout including the end of the roughness array, or an independent turbulence length scale. The present evidence cannot isolate wall treatment, upstream development and closure effects. Keep predictive building runs and transfer to C and D on hold.
