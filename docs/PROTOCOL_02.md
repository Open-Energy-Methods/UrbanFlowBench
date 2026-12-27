# v0.2 | Empty-domain decision protocol

Freeze [machine-readable settings](../experiments/protocol.json) before running the five cases. These are engineering screening criteria chosen for this project. They carry no interpretation as experimental uncertainty or code compliance.

## Question

Can a standard k–ε calculation deliver the Case A approach profile at the intended building location while preserving its inlet? Keep the building absent. Use the full 2.48 × 1.68 × 0.96 m background box with symmetry at the top and lateral boundaries, the v0.1 rough-wall functions and a single graded hexahedral block. No empty patches. On this coarse grid a spanwise uniform solution is expected. Repeat these checks with any subsequent mesh or closure before treating it as production-ready.

## Candidates

Use fixed inlet profiles and initialise the interior with the same profiles. Use SI units. The equilibrium control uses the v0.1 log law with z₀ = 0.1 mm. For the other four, interpolate the 24 Case A approach values of U and k linearly in height. Clamp above the last level. Below 5 mm use the log law anchored to the lowest measured U and hold k constant. These extensions are assumptions. Use no Case A building response or Case C/D measurements.

No ε measurements are supplied. Prescribe ε = f Cμ^(3/4) k^(3/2) / [κ (z + z₀)] with Cμ = 0.09, κ = 0.41 and z₀ = 0.1 mm. Vary f from 1 to 0.5 and 2 as sensitivity tests. In the rougher run double only the ground wall roughness length. This isolates the wall response to a deliberate mismatch. Only the equilibrium and measured baseline are selection candidates.

## Acceptance

1. Require checkMesh OK, finite positive turbulence fields, no solver failure, and a complete run. The maximum initial residual of each solved field over the last 50 iterations must be ≤ 0.001. The final absolute inlet/outlet imbalance divided by inflow must be ≤ 10⁻⁵. At the sampled points the largest change from 1400 to 1600 iterations must be ≤ 1% of the prescribed local value for each field.
2. Sample the first, nearest upstream of x = 0, and last streamwise columns at the first, centre and last lateral cell centres. Include every native height from 10 to 300 mm inclusive. For each field take the maximum absolute relative departure from its prescribed profile over those points. Limits are 5% for U, 10% for k and 15% for ε.
3. At x = 0 interpolate linearly from both adjoining columns, at the span centre. Interpolate vertically to all measured levels from 10 to 300 mm inclusive. Require maximum absolute error relative to each local measurement ≤ 10% for U and ≤ 20% for k. The same observations inform the inlet, so this is a reconstruction check.
4. Require every gate. If both baselines pass, select the smaller sum of the two maximum tunnel errors divided by their respective limits. Prefer equilibrium on an exact tie. If neither passes, block predictive building runs and retain the failures. Report later diagnostic runs separately. The sensitivity cases cannot replace a failed baseline.
