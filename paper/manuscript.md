# When does steady RANS improve on a no-change prediction of pedestrian wind?

Abhijith Sivaprasadan

UrbanFlowBench · Research manuscript · 31 December 2026 · Version 1.0.0

## Abstract

A change in building geometry can slow the wind along one frontage while accelerating it elsewhere. This study asks whether a fixed steady Reynolds-averaged Navier–Stokes (RANS) model predicts changes in pedestrian wind speed more accurately than assuming the geometry has no effect. Three Architectural Institute of Japan wind-tunnel datasets provide an isolated building, a nine-position array and a tower district. Neither candidate inlet met the approach-flow criteria for the isolated building. The measured-profile method was therefore carried forward for exploratory comparisons. In the array, the model reduced mean absolute error by 41.1% and 41.4% for a double-height centre building at 22.5° and 45°, respectively. Both leads survived omission of each location in turn. The remaining four comparisons favoured zero change on the full sample, including one numerically unstable run. In the district, a hypothetical podium lowered the four-probe frontage mean by 28.8% and 33.1%, yet raised speeds beyond the study limit at 14 of 62 other probes at each angle. The evidence supports a narrow finding about oblique flow in the taller array. It does not establish a general design ranking or annual comfort class.

Keywords · pedestrian wind, computational fluid dynamics, RANS, wind tunnels, model evaluation

## 1   Introduction

A designer considering a taller building needs to know where local wind will change. A calculation can reproduce much of the surrounding flow and still give a poor answer to that question. Conversely, errors common to two simulations can partly cancel when their difference is taken. Assessing the change directly gives a more relevant test of the proposed use.

The AIJ guidelines emphasise benchmark comparisons for pedestrian wind studies [1]. A complication arises before the flow reaches a building. The computational ground treatment and inlet turbulence can produce a developing boundary layer even over a nominally uniform surface [2]. A small residual at the end of a calculation cannot establish that the intended incident flow reached the model.

This study uses three public AIJ benchmark cases [3–5]. Case A tests sensitivity to the inlet, grid and turbulence closure. Case C asks whether an occupied centre changes local speed in the way predicted by a fixed method. Case D separates instrument comparisons from an exploratory design exercise. The primary comparison is the error in the Case C speed change. A secondary question is whether a design advantage at the intended frontage survives inspection of the surrounding streets.

<!-- page -->

## 2   Materials and methods

### 2.1   Experimental evidence and coordinates

All calculations use wind-tunnel dimensions and SI units. Figure 1 shows the relationship between the three geometries. Positions are matched by measurement ID and coordinates. Each reported spatial mean weights sampled locations equally. It is not an area average.

![Figure 1. Model plans in their respective coordinate frames. Dark footprints identify the isolated building, the variable centre and the district tower. The district view is cropped around the tower. Length scales differ between panels.](geometry.svg)

Case A [3] is an 80 × 80 × 160 mm prism with the origin at its base centre. The experiment supplies 24 approach heights and 186 spatial readings at 181 locations. The sampled half-plane is retained without reflection. At five repeated coordinates, the score averages the two absolute errors before combining locations. The reversal diagnostic instead uses the sign of the mean measured streamwise component. The roof-height reference speed is 4.491 m/s.

Case C [4] comprises eight cubes of side D = 200 mm around an open centre or a centre building of height D or 2D. Adjacent centres are 400 mm apart. At each of 0°, 22.5° and 45°, all three layouts have the same 120 observation IDs at height 20 mm. The reference speed there is 2.434 m/s. A positive angle turns the velocity from +x towards −y in the supplied coordinate frame.

Case D [5] contains a 62.5 × 62.5 × 250 mm tower and 82 low buildings. The 5 mm probe height corresponds to 2 m at 1:400 scale. The reference speed is 3.833 m/s. Here positive angles turn towards +y. Removing missing-value flags leaves 66 thermistor readings per angle and 33 split-fibre records at 0°. At 0° the thermistor readings form 33 exact mirror pairs. Both positions count towards the spatial mean, but the paired values cannot be treated as independent measurements.

### 2.2   Numerical model

OpenCFD OpenFOAM v1912 simpleFoam solved the steady incompressible equations with kinematic viscosity 1.5 × 0.000015 m²/s. The transfer calculations used standard k–ε, SIMPLE pressure–velocity coupling, bounded linear upwind momentum convection, limited linear turbulence convection and relaxation factors of 0.3 for pressure and 0.7 for transported fields. Walls were smooth and no-slip on buildings, with an atmospheric rough-wall treatment on the floor. The ceiling and lateral planes parallel to the flow used symmetry conditions. Opposite outlet faces imposed pressure.

<!-- page -->

### 2.3   Boundary conditions and numerical checks

The measured-profile prescription interpolates the supplied inlet speed and turbulent kinetic energy k. Case C supplies only the streamwise fluctuation. Its conversion k = 1.5 u′² assumes isotropy, where u′ denotes the root-mean-square fluctuation. Dissipation was prescribed using height z, roughness length z₀ = 0.1 mm, Cμ = 0.09 and κ = 0.41.

> ε(z) = Cμ^(3/4) k(z)^(3/2) / [κ (z + z₀)]     (1)

The first three-dimensional empty-domain screen compared a log-law equilibrium inlet and a measured inlet over 1,600 iterations. The maximum relative departures from the inlet over 423 samples had to stay within 5%, 10% and 15% for U, k and ε. Centre-plane departures from tunnel values at 17 heights had to stay within 10% for U and 20% for k. These are study thresholds. The measurements used to prescribe the inlet also define this reconstruction check.

Case A used three grids and two inlets, each with and without the building. A separate targeted mesh compared four turbulence treatments. Case C used nine array runs and three empty controls. Case D used three district runs and three controls, followed by eight matched intervention runs. The Case C grids contained 61,380–64,152 cells. The district grid had 128,367 cells and the new intervention baseline had 135,516.

The array domain extended 4.5 m either side of its origin and 2.4 m vertically. It resolved each cube with six cells across its width. The district domain extended 3.2 m either side and 1.5 m vertically. Velocity components were interpolated from surrounding fluid cell centres before taking vector magnitudes.

Each occupied calculation required acceptable mesh checks, positive turbulence fields, initial equation residuals at most 0.001 over the final 50 iterations and relative mass imbalance at most 0.00001. Normalised probe changes were limited to 1%. Case A used component checks at iterations 800 and 1,000. The later matrices used velocity-vector changes and k at 500 and 600, scaled by the reference speed and its square. Failed cases remain diagnostic. The Case C and D protocols fixed the baseline before the respective solves. No later comparison changed that choice.

### 2.4   Paired estimand and comparison rule

At location i, let S denote measured mean scalar speed and M the magnitude of the interpolated mean velocity vector. Subtract the open-centre value at the same angle from the occupied value for each series. The resulting differences are ΔS and ΔM. The mean advantage G is

> G = (1/N) Σᵢ [ |ΔSᵢ| − |ΔMᵢ − ΔSᵢ| ]     (2)

The first term is the error when the open-centre measurement is carried forward unchanged. The second is the model’s error in the change. Positive G favours CFD. The six comparisons each use N = 120. A retrospective influence check recomputes G after omitting each ID once. Only a numerically passing pair with an unchanged strict sign throughout earns a stable lead in this check. Neighbouring probes and shared baselines preclude interpreting the omission range as a confidence interval.

<!-- page -->

## 3   Results

### 3.1   Case A · Incident flow and wake recovery

The equilibrium inlet preserved its own profile closely but missed measured k by as much as 68.55%. The measured inlet reduced this discrepancy to 22.75%, still beyond the 20% limit. Its k also drifted by 23.14% along the empty domain. Both candidates passed the numerical checks. Neither met the physical approach-flow screen.

Table 1. Maximum absolute relative departures in the empty domain (%). Drift uses local prescribed values. Reconstruction uses the measured approach profile at each height.

| Prescription | U drift | k drift | ε drift | U reconstruction | k reconstruction |
|---|---:|---:|---:|---:|---:|
| Limit | 5.00 | 10.00 | 15.00 | 10.00 | 20.00 |
| Equilibrium | 1.67 | 1.17 | 8.25 | 10.45 | 68.55 |
| Measured | 17.88 | 23.14 | 52.84 | 5.34 | 22.75 |

![Figure 2. Streamwise velocity on the wake centreline at z = 10 mm. Symbols mark sampled locations. The rear face lies at x = 40 mm. Lines connect samples and do not locate the point of wall reattachment.](wake.svg)

At 100 mm the two tunnel readings averaged −0.695 m/s. At 160 mm they averaged +0.224 m/s. At 260 mm the measured mean reached +1.3865 m/s, while the two fine-grid solutions gave −0.234 and −0.525 m/s. All six grid–inlet combinations retained reverse flow at both downstream stations. The numerical wake persisted beyond the observed sign change.

With the measured inlet, the mean absolute change in predicted U across 181 locations was 0.041 m/s for the final grid step. Switching inlet on the fine mesh changed U by 0.221 m/s on average. On the separate wake mesh, standard k–ε had the lowest overall mean absolute error among the three passing closures (0.483 m/s). RNG k–ε led at the side and roof. The occupied k–ω SST run failed stability and residual checks. Selecting either reading at each repeated coordinate gave 32 alternatives and left every regional leader unchanged. Changing the neutral-layer source and wall treatment in a later seven-run diagnostic also left the incident-flow criteria unmet. The archived results therefore give no basis for selecting a predictive closure.

<!-- page -->

### 3.2   Case C · When does CFD beat zero change?

Across nine layouts and angles, the pooled difference M − S averaged −0.358 m/s, with mean absolute error (MAE) 0.469 m/s across 1,080 observations. Comparing changes produced a different pattern. Only the taller centre in oblique flow yielded a positive advantage on the full sample (Table 2).

Table 2. Paired errors in the change in speed, in m/s. Each row uses 120 locations. The final column gives the number with matching signs of measured and predicted change, excluding ties from the count. The asterisk denotes failed numerical checks.

| Centre | Angle | CFD MAE | Zero MAE | G | Sign matches |
|---|---:|---:|---:|---:|---:|
| D | 0°* | 0.578 | 0.168 | −0.4100 | 70 |
| D | 22.5° | 0.287 | 0.281 | −0.0062 | 84 |
| D | 45° | 0.436 | 0.393 | −0.0432 | 72 |
| 2D | 0° | 0.442 | 0.403 | −0.0391 | 92 |
| 2D | 22.5° | 0.379 | 0.643 | +0.2643 | 97 |
| 2D | 45° | 0.384 | 0.655 | +0.2712 | 96 |

![Figure 3. Advantage of CFD over zero change. Dots show all 120 points. Horizontal ranges span the 120 single-location omissions per case. The failed D run at 0° is retained in Table 2 only. The inset expands the close comparison at 22.5°.](advantage.svg)

For the 2D centre, MAE fell by 41.1% at 22.5° and 41.4% at 45° relative to zero change. The smallest advantages across omissions were 0.250 and 0.255 m/s. At 0°, 92 signs agreed, yet the errors in magnitude outweighed that apparent advantage. In the D case at 22.5°, removing ID 59, 60 or 116 individually reversed the outcome. At ID 60 a measured change of +0.020 m/s coincided with a computed change of −1.481 m/s.

The D run at 0° had a maximum normalised velocity change of 14.74% at ID 129 against a 1% limit. The empty controls passed numerical checks, yet the imposed speed of 2.434 m/s rose to 3.124–3.188 m/s at the array centre. The favourable paired results therefore coexist with substantial incident-flow error.

<!-- page -->

### 3.3   Case D · Instrument agreement around the tower

The original district calculations underestimated mean thermistor speed at every angle. Across the 66 locations per angle, MAE was 0.905, 1.037 and 0.980 m/s at 0°, 22.5° and 45°. At 45° the model and thermistor identified the same fastest sampled location, ID 35, at 5.584 and 6.366 m/s respectively. At 22.5° the model maximum was one 25 mm probe spacing from the measured maximum. The 0° empty control failed its residual check (0.00225), although all three occupied runs passed.

At the 33 common locations at 0°, thermistors averaged 2.650 m/s. The magnitude of the split-fibre mean velocity averaged 1.974 m/s and the computed magnitude averaged 1.808 m/s. The model reproduced the sign of U at 28 locations. Its MAE was 0.491 m/s against measured vector magnitude and 0.905 m/s against thermistor speed on this subset. This difference illustrates the sensitivity of an apparent error to the observable.

### 3.4   Matched changes to the tower frontage

The two angles with the highest measured maxima, 22.5° and 45°, were selected before the intervention runs. Each angle used a new unmodified baseline on the same background grid as the three additions. These were a 31.25 mm deep canopy, a 12.5 mm high freestanding windbreak and a 100 × 100 × 25 mm podium. All eight solves passed the numerical checks. Both the canopy and the screen projected 31.25 mm along +y from the tower’s northern face. The canopy was 62.5 mm wide with 12.5 mm clearance. The freestanding screen stood west of the frontage at x = −50 mm. The simulated additions have no corresponding experimental measurements.

![Figure 4. Podium minus matched baseline at 66 probes for each angle, in m/s. Squares identify the four frontage probes. Circles show the other 62 locations. Rings locate the largest outside rise at each angle. The dark core is the tower and the lighter surround its podium.](podium.svg)

The podium reduced the mean speed at IDs 25, 31, 35 and 39 from 4.650 to 3.309 m/s and from 4.775 to 3.196 m/s. At the same time, ID 58 at 22.5° rose from 0.473 to 2.973 m/s. At 45° the largest rise occurred at ID 57, from 1.939 to 3.871 m/s. Both locations remained below the hotspot threshold. A count of new hotspots alone would have missed the redistribution.

<!-- page -->

Table 3. Screening results relative to each matched baseline. Target Δ is the percentage change in the mean of four frontage probes. The last three columns refer to the 62 remaining probes.

| Addition | Angle | Target Δ | Peak rise (m/s) | Over limit | New hotspots |
|---|---:|---:|---:|---:|---:|
| Canopy | 22.5° | +2.5% | 0.6069 | 5 | 0 |
| Canopy | 45° | −5.3% | 0.3796 | 0 | 1 |
| Windbreak | 22.5° | −5.4% | 0.4759 | 1 | 0 |
| Windbreak | 45° | −7.1% | 0.3827 | 0 | 0 |
| Podium | 22.5° | −28.8% | 2.4998 | 14 | 0 |
| Podium | 45° | −33.1% | 1.9316 | 14 | 0 |

The study required a frontage mean reduction of at least 10% with no increase in its peak. Outside this group, no rise could exceed 0.3833 m/s and no location could cross from below 4.79125 m/s to that speed or higher. These thresholds equal 0.10 and 1.25 times the approach speed. No layout satisfied all criteria at both angles.

The maximum wind speed anywhere in the outside sample actually fell with the podium, from 4.878 to 3.804 m/s at 22.5° and from 5.588 to 4.776 m/s at 45°. This is consistent with the increases in Table 3. A change in the maximum across the district need not occur at the same probe as the maximum of the local changes.

## 4   Discussion

### 4.1   Relative accuracy and transfer

The advantage of the model depends partly on how difficult the zero-change prediction is to beat. At 22.5° the no-change MAE increased from 0.281 to 0.643 m/s as the centre height doubled. CFD error also increased, from 0.287 to 0.379 m/s. Thus the taller configuration yielded a larger relative benefit even though its absolute error was greater. This distinction matters when using a benchmark score to decide which design changes warrant further modelling.

Subtracting matched fields can cancel a shared bias. The measurements do not identify how much cancellation occurred or whether the same mechanism would persist at other angles. There is also a mathematical difference between mean speed and the magnitude of the mean velocity. With consistent sampling the former is at least as large as the latter by convexity. The instruments have different responses and sampling histories. The measured gap cannot be subtracted as a universal correction.

### 4.2   Limits on design inference

The podium retained the lowest frontage mean after every single-target omission and for every common weighting of the two tested angles. Omitting ID 25 reversed the canopy–windbreak order at 45°. The windbreak passed the local rise criterion there by 0.000645 m/s. At that probe the change in unmodified baseline between grids was −0.03827 m/s. The latter is a sensitivity observation, not an uncertainty bound. With only five cells across the original tower and one-cell-thick canopy and windbreak elements, the calculations cannot establish grid-independent performance.

<!-- page -->

### 4.3   From directional results to exposure

A comfort calculation requires the joint occurrence of speed and direction [6]. In a synthetic check, 120 of 1,000 hours had a 4 m/s reference wind, 820 had 2 m/s and 60 were calm. A gain of 1.5 applied at 22.5° and unity elsewhere. Assigning 10, 60 or 110 fast hours to that direction while keeping the direction totals fixed gave 1%, 6% and 11% strictly above 5 m/s. Applying the two simulated intervention angles to the middle example accounts for 240 hours. The synthetic calculation scales speed by the local ratio to the 3.833 m/s approach speed. Including calms still leaves 700 unresolved hours. All 198 paired missing-direction intervals overlap. These illustrative calculations cannot yield an annual site grade.

## 5   Conclusions

Steady RANS improved on zero change for two of six array comparisons. Both involved a centre building twice the neighbour height under oblique flow. These leads survived removal of any single location. The remaining evidence, including the unresolved inlet drift and the excessive Case A wake, limits extrapolation.

For the tower district, the same podium that produced the lowest frontage speed caused the largest local increases elsewhere. An experimental follow-up should retain the four frontage probes, add closely spaced measurements around IDs 57 and 58, and measure both scalar speed and velocity components over the same time windows. More directions and a site-specific wind climate would be required before assessing annual exposure.

## Data, code and authorship

[UrbanFlowBench](https://github.com/Open-Energy-Methods/UrbanFlowBench) contains protocols, sample tables, test code and the study manifest. The [archived inputs](https://github.com/Open-Energy-Methods/UrbanFlowBench/tree/8401f9e955b7dd9cc4534b2142c15fa5843f724a/results) precede this synthesis. Original code uses MIT. Source data and derived measurement summaries retain CC BY 4.0 [3–5]. AI tools assisted with study design, implementation, automated execution, analysis and drafting. This independent working paper has not undergone peer review.

## References

[1] Tominaga Y, Mochida A, Yoshie R, Kataoka H, Nozu T, Yoshikawa M, Shirasawa T (2008). AIJ guidelines for practical applications of CFD to pedestrian wind environment around buildings. Journal of Wind Engineering and Industrial Aerodynamics 96, 1749–1761. [doi:10.1016/j.jweia.2008.02.058](https://doi.org/10.1016/j.jweia.2008.02.058)

[2] Blocken B, Stathopoulos T, Carmeliet J (2007). CFD simulation of the atmospheric boundary layer: wall function problems. Atmospheric Environment 41, 238–252. [doi:10.1016/j.atmosenv.2006.08.019](https://doi.org/10.1016/j.atmosenv.2006.08.019)

[3] Ishihara T, Hibi K, Tominaga Y, Kikumoto H, Okaze T (2025). AIJ UWE Benchmark Dataset, Case A (112), v1. Zenodo. [doi:10.5281/zenodo.15050148](https://doi.org/10.5281/zenodo.15050148)

[4] Nonomura Y, Tominaga Y, Kikumoto H, Okaze T (2025). AIJ UWE Benchmark Dataset, Case C (Blocks), v1. Zenodo. [doi:10.5281/zenodo.15401792](https://doi.org/10.5281/zenodo.15401792)

[5] Tominaga Y, Kikumoto H, Okaze T (2025). AIJ UWE Benchmark Dataset, Case D (Highrise), v1. Zenodo. [doi:10.5281/zenodo.15402669](https://doi.org/10.5281/zenodo.15402669)

[6] Janssen WD, Blocken BJE, van Hooff T (2013). Improving pedestrian wind comfort around a high rise building in an urban area: a case study by CFD simulations and on-site measurements. [6th European and African Conference on Wind Engineering](https://www.iawe.org/Proceedings/EACWE2013/W.Janssen2.pdf).
