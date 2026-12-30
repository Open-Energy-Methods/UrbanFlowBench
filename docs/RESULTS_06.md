# Can the tower shelter one street without speeding up the wind elsewhere?

**None of the three variants met all criteria.** The podium lowered mean speed along the tower’s north side by 28.8% at 22.5° and 33.1% at 45°. It also lowered the highest sampled speed outside that area. Yet at 14 other locations per angle, speed rose by more than the study limit. The largest increase was 2.500 m/s at a previously sheltered location.

[Protocol committed before solving](https://github.com/Open-Energy-Methods/UrbanFlowBench/commit/0eb27a2a91273aa2884fa1a24030df7b081d40b3) · [Decision rule](PROTOCOL_06.md) · [All 396 differences](../results/interventions/changes.csv) · [Reproduction](REPRODUCE_06.md)

## Three changes, tested separately

![Plans and side views showing the canopy, freestanding windbreak and podium relative to the four north-side probes.](../results/interventions/layouts.svg)

The two largest measured maxima in the [original Case D district](RESULTS_05.md) occurred at 22.5° and 45°. At each angle we ran the unmodified district and each intervention on the same background grid. At each of the 66 shared locations we sampled the magnitude of the modelled mean velocity vector at 5 mm above the tunnel floor, equivalent to 2 m at full scale.

The target consists of IDs 25, 31, 35 and 39. The other 62 probes test whether improvements there came at a cost elsewhere. We excluded the 12 locations without thermistor observations across all layouts. No measurements exist for the modified geometries.

## Where the wind changed

![Paired changes at both angles. The podium slows flow at the four target probes but accelerates it close to the east side of the tower.](../results/interventions/changes.svg)

Each row below compares the variant with its own angle’s matched baseline. Speeds are in m/s. Negative percentage changes mean slower flow. The target mean had to fall by at least 10% and the target peak could not rise.

| Layout | Wind | Target mean before → after | Change | Target peak before → after | Target criteria |
|---|---:|---:|---:|---:|---|
| Canopy | 22.5° | 4.650 → 4.764 | +2.5% | 5.474 → 5.563 | Fail |
| Canopy | 45° | 4.775 → 4.522 | −5.3% | 5.619 → 5.089 | Fail |
| Windbreak | 22.5° | 4.650 → 4.397 | −5.4% | 5.474 → 5.469 | Fail |
| Windbreak | 45° | 4.775 → 4.436 | −7.1% | 5.619 → 5.524 | Fail |
| Podium | 22.5° | 4.650 → 3.309 | −28.8% | 5.474 → 3.923 | Pass |
| Podium | 45° | 4.775 → 3.196 | −33.1% | 5.619 → 3.994 | Pass |

### What happened at the other 62 locations?

The [frozen study limits](PROTOCOL_06.md) use the measured approach speed of 3.833 m/s. A rise above 0.3833 m/s anywhere outside the target fails the comparison. A second check flags any probe that goes from below 4.79125 m/s to at least that speed. These are exploratory screening choices. They carry no regulatory or comfort classification.

| Layout | Wind | Outside peak before → after | Largest local rise | Probe ID | Rises over limit | New hotspots |
|---|---:|---:|---:|---:|---:|---:|
| Canopy | 22.5° | 4.878 → 4.872 | +0.6069 | 68 | 5 | 0 |
| Canopy | 45° | 5.588 → 5.582 | +0.3796 | 48 | 0 | 1 |
| Windbreak | 22.5° | 4.878 → 4.873 | +0.4759 | 7 | 1 | 0 |
| Windbreak | 45° | 5.588 → 5.584 | +0.3827 | 7 | 0 | 0 |
| Podium | 22.5° | 4.878 → 3.804 | +2.4998 | 58 | 14 | 0 |
| Podium | 45° | 5.588 → 4.776 | +1.9316 | 57 | 14 | 0 |

- **Podium.** At 22.5°, ID 58 east of the tower rose from 0.473 to 2.973 m/s. At 45°, nearby ID 57 rose from 1.939 to 3.871 m/s. Neither crossed the hotspot threshold. Looking only at the peak or counting hotspots would have missed both increases.
- **Canopy.** At 45°, ID 59 crossed the hotspot threshold from 4.744 to 4.854 m/s even though the increase was only 0.110 m/s. The two outside checks catch different effects.
- **Windbreak.** At 45°, the outside rise at ID 7 passed by less than 0.001 m/s. That margin is too small to interpret as robust given the baseline sensitivity below. The target reduction still missed 10% at both angles.

The [machine-readable decisions](../results/interventions/summary.json) list every flagged ID. Each layout had to meet all criteria at both angles. None advances under that rule.

## Checks and limitations

**Eight of eight runs passed the numerical checks.** All meshes passed checkMesh, face-order and volume verification. The matched baseline has 135,516 cells. The canopy, windbreak and podium remove 15, 6 and 325 fluid cells respectively. The interpolation cells and weights at all 66 probes remain identical. Each serial OpenCFD v1912 solve took 600 SIMPLE iterations, approximately 339–357 seconds on the shared execution host.

The [solver evidence](../results/interventions/evidence.json) and [summary](../results/interventions/summary.json) give these worst values across the matrix.

| Quantity | Worst value | Limit |
|---|---:|---:|
| Initial residual, last 50 iterations | 3.85 × 10⁻⁵ | 0.001 |
| Relative flux imbalance | 1.18 × 10⁻⁸ | 0.00001 |
| Normalized velocity change, steps 500–600 | 0.000118 | 0.01 |
| Normalized k change, steps 500–600 | 0.0000419 | 0.01 |

An [independent extraction from VTK](../results/interventions/vtk_check.json) reconstructed 528 final probe values. Maximum velocity and k differences were below 4.16 × 10⁻⁶ m/s and 3.72 × 10⁻⁶ m²/s². This checks extraction from the same solution.

**The grid matters.** The new mesh resolves the additions with extra cell boundaries. At 22.5° and 45° the mean absolute changes from the [original unmodified baseline](../results/interventions/baseline_shift.csv) were 0.016 and 0.018 m/s. The largest local shifts were 0.048 and 0.098 m/s. These are sensitivity observations, not uncertainty bounds. The canopy and windbreak are each only one cell thick, the maximum cell aspect ratio is 224.54, and the sparse measurements leave unsampled space between probes. The original inflow drift and instrument discrepancies remain unresolved.

## Decision

Close the eight-run comparison. The podium illustrates why a mean reduction at a chosen frontage needs a check of the surrounding streets. These results support directional exploration only. They do not establish annual comfort, safety or a construction recommendation. The [next milestone](PLAN.md) tests climate weighting and comfort calculations with known distributions. Annual estimates remain conditional on sufficient evidence.

The geometry and probe positions derive from [AIJ Case D, Tominaga, Kikumoto and Okaze, CC BY 4.0](../data/README.md).
