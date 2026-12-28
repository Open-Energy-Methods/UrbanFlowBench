# v0.3.3 · Can measured incident shear stress constrain an inlet?

The [earlier negative results](RESULTS_032.md) are known. Test one new inlet against the unchanged [v0.2 screen](PROTOCOL_02.md) in the empty box. Compare the [six runs](../experiments/protocol_033.json) and stop. No building response, Case C or Case D data enter any prescription or score.

## Evidence fixed before the solves

[Meng and Hibi, Table 1, p. 57](https://doi.org/10.5359/jawe.1998.76_55) report incident Reynolds shear stress per unit density, τ = −mean(u′w′), alongside mean velocity and fluctuations. The [transcription](../experiments/meng_hibi_tau.csv) uses z = 0.08 m × z/b. Omit the obscured value at z/b = 2.875 and interpolate across it. Linear interpolation between the other 23 heights, with end values held outside that range, defines τ. The paper reports three-station averages. Treating them as inlet values is an assumption. They do not measure wall stress or ε.

Use the measured U, k and extensions of v0.2 throughout. Let S be the positive gradient estimate from the [five-point fit](PROTOCOL_021.md), including its endpoint extensions. Use standard k–ε with Cμ = 0.09. In simple shear the model gives τ_model = Cμ k² S / ε. Compare three ways to set inlet and initial ε.

- **shear** uses √Cμ k S. It sets model production equal to dissipation. The 0.10 mm run repeats shear5.
- **stress** uses Cμ k² S / τ. It enforces the measured stress under the assumed gradient and linear eddy viscosity.
- **production** uses τ S. This approximates dissipation by the inferred experimental production. It need not reproduce τ in the model.

Hold the inlet and the slope calculation fixed within each pair. Change only the ground roughness length from the existing 0.10 mm to the 0.18 mm modelling choice reported for this benchmark by [Ampatzidis et al. (2022), p. 4](https://doi.org/10.1016/j.jweia.2022.105078). Neither value is a measured floor property.

## Qualification

Only **stress18** is eligible. It uses both the newly transcribed stress and an independently published ground setting. The other five runs are controls. No fallback or threshold change. Use the original 62 × 11 × 82 mesh, v1912 simpleFoam, 1,600 iterations, 1,400 checkpoint, nine columns, 17 approach heights and [numerical limits](../experiments/protocol.json). Require every check, including the native ε drift. Report all outcomes, worst locations, bounds, matched roughness contrasts and agreement with the earlier shear5 replay. Even a pass requires a separate check on the building-aligned empty mesh.

At each measurement height compare τ to √Cμ k and report the resulting prescribed ε ratios. Flag the interpolated row. These are assumption checks only. At the centre plane report U and k against the profile that informed the inlet. No independent validation or transfer claim.
