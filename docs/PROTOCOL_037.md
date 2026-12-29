# v0.3.7 · Can a consistent neutral log layer preserve itself?

Freeze the [seven cases](../experiments/protocol_037.json) before the new solves. The two original baselines are known. Run an analytical control first, then the log-law and measured-inlet series. This is diagnostic work with the original empty domain, grid, molecular viscosity, solver, 1600 iterations, [gates](PROTOCOL_02.md) and 17 tunnel heights. Retain every outcome. No building cases, tuned parameters, new qualification rules or C/D evaluation.

## Derive the corrections before solving

Use the [earlier interior balance](RESULTS_034.md) with the original log-law friction velocity derived from roof speed and z₀ = 0.1 mm. At high Reynolds number G = ε, constant k, νₜ = κ u★ (z + z₀). Balance ε destruction against production and vertical diffusion by setting C₂ = C₁ + κ²/(σ_ε √Cμ). This modifies the destruction term everywhere. Do not prescribe a compensating force from experimental discrepancies.

The stock rough-wall momentum law uses log(1 + y/z₀), while epsilonWallFunction evaluates both ε and G with κ y at the first cell centre y. Define effective wall inputs κw = κ(1 + z₀/y) and z₀w = y / expm1[(κw/κ) log(1 + y/z₀)]. These implement κw y = κ(y + z₀) and preserve κw/log(1 + y/z₀w) at this wall distance. This mapping is specific to the uniform first layer. It does not change the prescribed inlet or identify a new physical surface roughness.

Check both wall identities at both physical roughness lengths within 10⁻¹⁰ relative. For stock and corrected C₂ verify the high-Re interior k and ε signed residuals against their analytic values using the v0.3.4 vertical operator with molecular viscosity set to zero. Require decreasing absolute errors over 1, 2 and 4 subdivisions and normalized errors below 0.001 on the finest grid. Stop if the control fails. The solver retains its actual molecular viscosity.

## Fixed comparisons

Each row gives inlet, top, C₂ correction and wall correction. The log sequence changes one condition per step. First replace top symmetry by imposed positive streamwise kinematic shear u★², zero normal velocity, zero gradient k, analytical ε at 0.96 m and zero gradient pressure. Then change C₂. Finally apply the wall mapping. For stress18 use its original 0.18 mm roughness and symmetry top throughout, since no measured top traction is available. Test C₂ and then the wall mapping there as a separate transfer diagnostic. No uniform equilibrium is assumed for stress18.

Replay both baselines against prior probes and residuals. Record all numerical checks, maximum drift in U, k and ε and errors against the tunnel average at x = 0. Report sequential differences in percentage points, the 20 and 160 mm comparisons, first-layer ε relative to the local wall formula, and floor and top shear for the log runs. Separate the analytical check, numerical profile preservation and experimental reconstruction. Stop after these seven solves and retain the existing selection hold.
