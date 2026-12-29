# v0.3.8 method freeze · Case C

**Question.** How much of the change in pedestrian speed when the centre building is added or raised does a fixed Case A reference capture across three wind directions?

The [Case A decision](PLAN.md) closes model selection without a qualified winner. This is exploratory transfer. The public CSVs have already undergone inventory checks. This protocol precedes the new solver runs and comparison against response values. Preserve this commit as the analysis reference. No refitting, sign selection from outcomes, extra runs or changes to the earlier qualification limits.

## Inputs and geometry

Use the [attributed AIJ Case C v1 data](../data/README.md) with the pinned checksums. The [readme and measurement diagram](https://zenodo.org/records/15401792) were checked via the [mirror](https://github.com/Eddy3D-Dev/AIJ-Data-Validation/tree/983389171d8e4faf23bcd1207c4fb541c3d9f0aa/raw/cases/case-c) against the original MD5s. No legacy workbook data enter the calculation.

D = 0.20 m. Cube centres are on the Cartesian product of −0.40, 0 and +0.40 m. The centre is absent, D or 2D tall. Use the [CSV frame](https://aij.eddy3d.com/cases/case-c/) with velocity along (cos θ, −sin θ, 0) for 0°, 22.5° and 45°. This resolves the documented y-sign conflict with the paper figure. Run one matched empty box for each angle. Stop at twelve solves or five working days. No retries to improve a result.

## Numerical prescription

- [Fixed settings](../experiments/protocol_04.json) and [generator](../array_case.py). Serial OpenCFD v1912 simpleFoam, steady standard k–ε, ν = 1.5 × 10⁻⁵ m²/s. Use the [existing schemes](../pilot.py) with bounded linearUpwind for U, limitedLinear 1 for k and ε, relaxation 0.3 for pressure and 0.7 for the transported fields.
- Block-fitted Cartesian box ±4.5 m horizontally, 2.4 m high. Six cells per D in plan across the array, eight below D, five between D and 2D, graded exterior. Verify checkMesh, cell count, fluid volume, every cell's vertices and inlet and outlet face order. This coarse screen cannot establish grid independence.
- Start from the measured approach profile. Linearly interpolate U and streamwise rms, hold the endpoints outside the range except for logarithmic U below 10 mm. Assume isotropy for k = 1.5 u_rms². Set ε = 0.09^0.75 k^1.5 / [0.41 (z + z₀)]. Retain z₀ = 0.0001 m as an assumption. No measured transverse variance, ε or fitted tunnel roughness.
- Fixed profiles on x-min and, for oblique flow, y-max. Zero pressure and zero normal gradients of transported variables on opposite exits. Symmetry on top and on lateral sides for 0°. No-slip walls with atmospheric rough floor and smooth building wall functions.
- 600 SIMPLE iterations. At 500 and 600 require positive k and ε, finite fields and absolute net flux divided by inflow ≤ 10⁻⁵. Maximum initial residual of each of six equations over steps 551–600 ≤ 0.001. At all 120 points require changes in vector norm of the difference divided by Uref and absolute k change divided by Uref² ≤ 0.01. Record failures individually. Inspect empty-box U magnitude, k and ε at −0.8, 0 and +0.8 m along the wind at measured heights 0.02–0.40 m against the prescribed profile. These are drift diagnostics. Earlier approach-flow failures stand.

## Scoring and interpretation

Use every supplied ID at z = 0.02 m. Require identical positions and 120 unique IDs per configuration. No interpolation across solids or missing IDs. Trilinearly interpolate the three velocity components and k before computing speed. Uref = 2.434 m/s from the approach flow at probe height.

The thermistor reports mean scalar speed Vs. The CFD proxy is the norm M of mean velocity. Report M − Vs bias, RMSE and MAE in m/s and MAE/Uref per configuration and pooled with equal point weights. Given exact simulated moments and an ideal omnidirectional sensor, Jensen and RMS inequalities imply M ≤ mean speed ≤ √(M² + 2k). Count measurements below and above this interval. This is a consistency diagnostic, with no uncertainty or instrument correction implied.

Match IDs within direction. For 1D and 2D subtract the corresponding 0D speeds, report spatial mean changes, paired change MAE and strict sign matches with exact zero ties separate. Compare against predicting zero change. Plot sampled locations on common scales. Publish all available results with numerical flags, including failed cases. Do not rank models, infer gusts or claim validation or design suitability.
