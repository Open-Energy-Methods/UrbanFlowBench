# Case D · district transfer protocol

**Question.** Does the fixed steady RANS reference capture pedestrian wind around a tower in a low-rise array? At 0°, do direct comparisons with measured velocity components support the same interpretation as scalar-speed comparisons?

This protocol precedes the Case D solves and their scoring. The data are public. Prior inventory checks and the [reference data guide](https://aij.eddy3d.com/cases/case-d/data/) already disclose measurement characteristics and other comparisons. This is exploratory transfer with no fitting. The [Case A limitations](PLAN.md) and [Case C findings](RESULTS_04.md) stand.

## Geometry and coordinates

Use the [attributed v1 files](../data/README.md) at model scale. The STL and CSV numbers already use metres. Do not apply a second mm conversion. The 1:400 model has a 62.5 × 62.5 × 250 mm tower at the origin and 82 surrounding 100 × 100 × 25 mm blocks. The probes lie 5 mm above the floor, equivalent to 2 m. The [guide](https://aij.eddy3d.com/cases/case-d/data/) defines the positive direction from +x towards +y. Set (cos θ, sin θ, 0) without trying a flipped fit. This convention differs from Case C.

The [geometry audit](../district.py) checks the source hash and finds 1,572 triangles, 576 duplicates and 166 inward-facing roof triangles. Retain the source unchanged. Recover connected shells by shared vertices, verify eight corners and two triangles tiling each rectangular face, reject overlaps and subtract the 83 cuboids from the Cartesian mesh. Their total volume is 0.0214765625 m³. The solver never uses the STL normals.

## Six-run limit

Run the district and its empty control at 0°, 22.5° and 45°. Stop after six solves or six working days. No retries for a better result. Keep numerical failures in the tables. Report absent fields as incomplete. Use the [fixed settings](../experiments/protocol_05.json) and [shared generator](../array_case.py).

- OpenCFD v1912 serial simpleFoam, standard k–ε, ν = 1.5 × 10⁻⁵ m²/s. Retain the [Case C schemes, relaxation, ground and building wall laws](PROTOCOL_04.md). Use x-min and, for oblique winds, y-min as inlets with opposite pressure outlets. Zero-angle lateral planes and the ceiling are symmetry boundaries.
- Linearly interpolate the 13 measured U and k levels, holding endpoints, except for logarithmic U below 5 mm. Prescribe ε = 0.09^0.75 k^1.5 / [0.41 (z + 0.0001)]. Roughness and dissipation remain assumptions. Reference speed is the measured 3.833 m/s at 5 mm.
- Domain ±3.2 m in plan, 1.5 m high. Source edges split the mesh. Use maximum target spacing of 12.5 mm for horizontal segments with midpoint within 0.18 m of that axis origin and 40 mm elsewhere inside the district, at least two cells per segment. Five cells span the tower. Ten graded cells extend each side. Vertical counts are 4, 7 and 7. Check cell count, fluid volume, cell vertices and inlet and outlet face order against the generated mesh. Require checkMesh success. No grid-independence claim.
- Run 600 iterations. Apply the same limits as Case C, with all 78 locations for numerical monitoring. Check positive k and ε and absolute net flux / inflow ≤ 10⁻⁵ at iterations 500 and 600. Require maximum initial residual ≤ 0.001 per equation over 551–600. Require max norm of velocity change / reference speed and max absolute k change / reference speed squared ≤ 1% at the probes. Compare empty speed, k and ε at −1, 0 and +1 m along the wind at the nine approach heights from 5 to 400 mm. Drift remains diagnostic.

## Instrument-specific comparisons

Match ID and xyz before scoring. Mask −999.9, never fill missing values. Use trilinear interpolation on fluid cell centres before taking vector magnitudes. Publish point tables and maps, bias (simulation minus measurement), MAE, RMSE and speed MAE divided by reference speed. No pooled instrument score.

1. Thermistor. At each angle compare M = norm of mean velocity with all 66 observed mean scalar speeds Vs. Count Vs below M or above √(M² + 2k) as in Case C. Check whether the 0° observations are exact mirror pairs and retain both locations without claiming independent replication. Compare MAE against a uniform prediction of 3.833 m/s as context only.
2. Split-fibre hot wire. At 0° use the 33 complete observations. Score signed U, V, W, vector magnitude reconstructed from the measured components and k separately. Report U sign matches with exact zeros separate. Check the source speed column against the reconstructed magnitude and k against half the sum of squared rms components. Use the provided k for the score.
3. At common IDs report the observed mean thermistor speed, mean measured vector magnitude and mean model magnitude. Calculate the same moment bounds from measured components and k to examine the sensor difference. These are consistency checks under idealised moments, without instrument or uncertainty corrections.

Close this stage with the original scores and their limitations. Leave v0.6 intervention studies as directional scenarios only.
