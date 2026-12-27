# v0.3 | Exploratory Case A protocol

How sensitive is the apparent building response to the incident flow and grid? Both v0.2 baselines failed qualification. Keep those failures. This experiment permits no model selection, independent validation, design or comfort claim. Cases C and D stay reserved.

## Physical frame

Use the [Case A deposit](https://doi.org/10.5281/zenodo.15050148) in metres. The two measurement diagrams and readme inspected via [this mirror](https://github.com/Eddy3D-Dev/AIJ-Data-Validation/tree/983389171d8e4faf23bcd1207c4fb541c3d9f0aa/raw/cases/case-a) match all three [published digests](../data/manifest.json). Use only our pinned original CSVs for measurements. The diagrams place the walls at x and y = ±0.04, base centre at (0,0,0), roof at z = 0.16. Use +x along the flow, +z upwards and retain the sampled y ≤ 0 half without reflection. Cross-check [frame definitions](https://aij.eddy3d.com/cases/case-a/data/). Verify the coordinate sets for the centre section and 10 and 100 mm planes. Retain all 186 IDs at 181 locations.

Continue with ν = 1.5 × 10⁻⁵ m²/s. U_H H / ν is 47,904 while U_H b / ν is 23,952. The [deposit note](https://zenodo.org/records/15050148/files/readme_caseA.md?download=1) labels approximately 24,000 as height-based. Leave the discrepancy open. The computational box is the existing idealised domain, without a representation of tunnel spires or physical side walls.

## Matrix fixed before solves

Run [12 combinations](../experiments/protocol_03.json). Use both v0.2 length-scale measured and equilibrium prescriptions on all grids. Keep standard k–ε and the v0.2 schemes, walls and outer boundaries. Split at building faces, removing just the building volume for the occupied grid. Use no-slip smooth building walls with kqRWallFunction, epsilonWallFunction and nutkWallFunction. Preserve rough ground. Grid counts give upstream and lateral padding per side, cells across the square, downstream padding, height to roof and space above. Uniform inside the building spans, grade away from exterior faces with last/first spacing ratios 14 (upstream, lateral and above) and 22 (downstream).

Require checkMesh OK and verify actual cell locations, volumes and inlet assignments. Record failures. Use 1,000 SIMPLE iterations with checkpoints at 800 and 1,000 for this exploratory matrix. Require positive finite k and ε at both checkpoints, all initial residuals ≤ 0.001 over the final 50 steps and final relative boundary flux mismatch ≤ 10⁻⁵. Check maximum change at all experimental points for U,V,W divided by U_H and k divided by U_H² against 1%. Show failed cases as diagnostics. This shorter, point-based screen cannot supersede the v0.2 inflow qualification. Report empty U and k at x = y = 0 against the same 17 heights.

## Comparison

Use trilinear interpolation on cell centres at physical points without crossing a solid. Compare occupied fields directly with the measurements. Publish the matched empty values and occupied minus empty changes at the same points separately. Use the absolute error of signed U divided by U_H, averaged over readings at each coordinate then equally over locations. Also report raw row weighting, signed bias, V and W with the same scaling, and k divided by U_H². Retain per-ID errors.

Report the 10 mm plane, wake (x > 40 mm, |y| ≤ 40 mm, z ≤ 160 mm), side (|x| ≤ 40 mm, |y| > 40 mm, z ≤ 160 mm) and roof (|x| ≤ 40 mm, y = 0, z > 160 mm). Count negative U and sign disagreements using mean measured U at each location. Examine roof and wake centreline reversal, bracketing any return to positive U only between measured stations. These are off-wall indicators of separation and recirculation. Avoid inferring wall shear or exact reattachment.

Compare mean and maximum absolute pointwise changes in U and paired U response divided by U_H between adjacent grids and between inlets on each grid. Present every combination, with no ranking or post-hoc acceptance rule.
