# Which approach flow should reach the building?

**Decision · Neither baseline qualifies.** Applying the tunnel profiles at the inlet improves the flow at the future building centre. The turbulence near the floor still changes appreciably along the empty tunnel. Introducing an obstacle now would confound that drift with building effects.

[Protocol committed before the solves](https://github.com/Open-Energy-Methods/UrbanFlowBench/commit/a2d51a58fa2b474124482e3dc6f3107a44b9a4e8) · [Decision data](../results/transport/decision.json) · [Reproduction](REPRODUCE_02.md)

![Wind tunnel measurements and two computed profiles at the building centre](../results/transport/plane.svg)

## What the centre-plane comparison reveals

At roof height (160 mm), a check of velocity alone would favour the equilibrium profile. It gives 4.496 m/s against 4.491 m/s measured. Its turbulent kinetic energy is just 0.208 m²/s² against 0.652 measured. The measured inlet produces 4.619 m/s and 0.656 m²/s² there.

At 10 mm the measured inlet gives 2.940 m/s against 2.935 measured, while k falls to 0.309 m²/s² against 0.400. This 22.75% shortfall is the largest k discrepancy for that case. Checking one height or one quantity would hide the failure. See the [17-height comparison](../results/transport/plane.csv).

The same approach measurements define the measured inlet and the comparison target. This checks how well the simulation reproduces its intended approach flow. Independent evaluation on C and D remains pending.

## Five runs on the same background grid

Each entry is a maximum absolute percentage error. The first three compare the solution with its own prescribed inlet at 423 points. The last two compare the computed profile at x = y = 0 with the measurements. The two comparisons use different denominators. Each field uses its local reference value at that height. The proposed building-response score in Case A still uses U_H.

| Inlet | U drift | k drift | ε drift | U vs tunnel | k vs tunnel |
|---|---:|---:|---:|---:|---:|
| Limit | 5 | 10 | 15 | 10 | 20 |
| Equilibrium | 1.67 | 1.17 | 8.25 | **10.45** | **68.55** |
| Measured U and k | **17.88** | **23.14** | **52.84** | 5.34 | **22.75** |
| Half inlet ε | **26.42** | **37.56** | **139.80** | **10.02** | **37.94** |
| Double inlet ε | **8.88** | **52.08** | **84.99** | 7.86 | **51.63** |
| Double wall roughness | **15.73** | **16.79** | **46.05** | 5.39 | 16.37 |

Bold values exceed the limits. Decisions use unrounded numbers. The last three runs are diagnostics only.

### What changed

- **Equilibrium control.** The log law transports well, including on this 3D grid. Its constant inlet k cannot reproduce the measured variation. The maximum k error occurs at 210 mm.
- **Dissipation.** The Case A file supplies no ε. Halving or doubling the assumed inlet ε worsened the peak k error at the centre plane. At 10 mm, the two runs bracket the measured k, yielding 0.456 and 0.202 m²/s². A single fitted multiplier at that height would leave the other heights unchecked.
- **Wall roughness.** Increasing wall z₀ from 0.1 to 0.2 mm with the inlet held fixed improved the centre-plane comparison. It still failed all three drift limits. The diagnostic does not establish a physical roughness for the tunnel.

### Numerical checks

Five serial OpenCFD v1912 runs, each 1,600 iterations, used 55,924 cells. All passed checkMesh and the [frozen numerical checks](PROTOCOL_02.md). Across the cases the largest initial residual over the last 50 iterations was 4.31 × 10⁻⁴ or less, net relative flow imbalance stayed below 2.3 × 10⁻¹² and sample change from iteration 1,400 to 1,600 stayed below 0.000012% of the prescribed value. No turbulence bounding messages appeared. Solver wall times were 207–232 seconds per case with concurrent runs on the execution host.

The 3D box has 11 lateral cells and symmetric sides. The peak absolute lateral velocity at the final checkpoint was below 1.5 × 10⁻⁶ m/s in every run. Spanwise uniformity is expected here. This coarse background grid has a peak aspect ratio of 68.73 near the floor. Mesh acceptance only establishes basic quality. A building mesh would require local refinement, an empty counterpart, and a resolution study.

## Next decision

Keep the geometry absent. First repeat the measured baseline on a finer background grid to separate spatial discretisation from inlet and wall effects. Then test a height-dependent dissipation prescription with a documented assumption for the unmeasured length scale. Review the tunnel floor and upstream development conditions before varying roughness further. Commit a separate protocol and keep this result unchanged. No inlet is approved for the predictive Case A study.
