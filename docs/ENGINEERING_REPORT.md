# Shelter at the tower, faster wind nearby

The podium reduced mean speed at four frontage probes by 28.8% and 33.1%. At both angles it also produced the largest increase elsewhere. None of the three layouts met every criterion. These results support further testing only.

## 01   Directional comparison

Eight steady OpenFOAM runs compare three hypothetical additions with matched baselines at two angles in AIJ Case D. Each run samples 66 locations at 5 mm model height, equivalent to 2 m full scale. All eight passed the numerical checks. The modified geometries have no tunnel measurements.

| Layout | Wind | Target mean Δ | Max rise (m/s) | Over limit | New hotspots | Screen |
|---|---|---|---|---|---|---|
| Canopy | 22.5° | +2.5% | +0.6069 | 5 | 0 | Fail |
| Canopy | 45° | -5.3% | +0.3796 | 0 | 1 | Fail |
| Windbreak | 22.5° | -5.4% | +0.4759 | 1 | 0 | Fail |
| Windbreak | 45° | -7.1% | +0.3827 | 0 | 0 | Fail |
| Podium | 22.5° | -28.8% | +2.4998 | 14 | 0 | Fail |
| Podium | 45° | -33.1% | +1.9316 | 14 | 0 | Fail |

The mean at IDs 25, 31, 35 and 39 must fall at least 10% without increasing their peak. At the other 62 probes the rise must stay at or below 0.3833 m/s and no new probe may reach 4.79125 m/s from below. Both directions must pass. These are exploratory study limits.

## 02   How sensitive is the ranking?

Even after removing any one frontage probe, the podium retained a mean advantage of at least 0.653 m/s over both alternatives. At 45° the canopy was 0.086 m/s faster than the windbreak. Omitting ID 25 made it 0.260 m/s slower. Keep the four-probe result and examine individual locations before changing the layout.

## 03   What would resolve the trade-off?

Measure the modified layouts at the frontage and around IDs 58 and 57, where the podium produced its largest local rises. Check intermediate locations, refine the thin structures and repeat the comparison across more directions. The original inflow drift and sampling gaps remain unresolved.

[Matched samples](https://github.com/Open-Energy-Methods/UrbanFlowBench/blob/95d8dcf71109b4582b0071e2b700cbfa078db1fe/results/interventions/changes.csv) · [Study criteria](https://github.com/Open-Energy-Methods/UrbanFlowBench/blob/95d8dcf71109b4582b0071e2b700cbfa078db1fe/docs/PROTOCOL_06.md) · [Sensitivity analysis](https://github.com/Open-Energy-Methods/UrbanFlowBench/blob/95d8dcf71109b4582b0071e2b700cbfa078db1fe/docs/RESULTS_08.md)

# How far does the benchmark transfer?

## 04   Isolated building · Case A

On the fine grid with the measured inlet, streamwise velocity 260 mm downstream of the building centre at 10 mm height was -0.234 m/s. The two tunnel readings averaged +1.3865 m/s. The calculation retained reverse flow too far downstream. Standard k–ε had the lowest overall error among the three passing closures, while RNG k–ε led at the side and roof. SST failed numerical checks. No inlet qualified for prediction.

## 05   Building array · Case C

Compare the change from an open centre at 120 locations per configuration, 20 mm above the floor. D is the 0.20 m neighbour height. Positive advantage means CFD gave a smaller mean absolute error (MAE) than assuming zero change. All table values except height, angle and status are in m/s.

| Centre | Wind | CFD MAE | Zero MAE | Advantage | Lead after omissions |
|---|---|---|---|---|---|
| 1D | 0° | 0.578 | 0.168 | -0.410 | Failed numerics |
| 1D | 22.5° | 0.287 | 0.281 | -0.006 | Depends on probe |
| 1D | 45° | 0.436 | 0.393 | -0.043 | Zero change |
| 2D | 0° | 0.442 | 0.403 | -0.039 | Zero change |
| 2D | 22.5° | 0.379 | 0.643 | +0.264 | CFD |
| 2D | 45° | 0.384 | 0.655 | +0.271 | CFD |

The two 2D wins at oblique angles survived every single-probe omission. In the 1D case at 22.5°, removing ID 59, 60 or 116 individually reversed the outcome. The 1D run at 0° failed the velocity stability check.

## 06   District measurements and annual limits

Across 66 readings per angle in Case D, mean absolute discrepancy ranged from 0.905 to 1.037 m/s. A thermistor measures mean scalar speed, while CFD supplies the magnitude of mean velocity. At 33 common points at 0° the two measured quantities differed by 0.676 m/s on average. The 0° empty control failed its residual check.

The three synthetic climates gave 1%, 6% and 11% exceedance above 5 m/s with identical speed and direction totals. Only the pairing changed. The two intervention directions leave 700 of 1,000 synthetic hours unresolved. All 198 paired intervals overlap. No site climate, annual grade, safety assessment or construction recommendation is available.

[Case A](https://github.com/Open-Energy-Methods/UrbanFlowBench/blob/95d8dcf71109b4582b0071e2b700cbfa078db1fe/docs/RESULTS_03.md) · [Case C](https://github.com/Open-Energy-Methods/UrbanFlowBench/blob/95d8dcf71109b4582b0071e2b700cbfa078db1fe/docs/RESULTS_04.md) · [Case D](https://github.com/Open-Energy-Methods/UrbanFlowBench/blob/95d8dcf71109b4582b0071e2b700cbfa078db1fe/docs/RESULTS_05.md) · [Climate](https://github.com/Open-Energy-Methods/UrbanFlowBench/blob/95d8dcf71109b4582b0071e2b700cbfa078db1fe/docs/RESULTS_07.md) · [Data credits and CC BY 4.0](https://github.com/Open-Energy-Methods/UrbanFlowBench/blob/95d8dcf71109b4582b0071e2b700cbfa078db1fe/data/README.md)

Derived from AIJ wind-tunnel data by Ishihara, Hibi, Nonomura, Tominaga, Kikumoto and Okaze. Analysis and reporting used AI assistance. Independent review is pending.
