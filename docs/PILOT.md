# Empty-domain pilot protocol

Use the OpenCFD v1912 neutral inlet and standard k-epsilon. The proposed engineering drift limits for this pilot are 5% for streamwise velocity, 10% for k and 15% for epsilon. Apply each maximum absolute relative error to the prescribed profile at every cell centre between 0.01 and 0.30 m inclusive at the first streamwise column, the building plane (nearest upstream centre) and the last column. Use the result after 400 iterations, with iteration 200 as a diagnostic. Report failures even if later runs improve. These are exploratory project limits. Physical agreement with measured inflow is a separate question.

Roughness length 0.1 mm is an assumed diagnostic input. Reference velocity is 4.491 m/s at 0.16 m. This 2D empty slice tests inlet transport only. No building or held-out measurements enter the solve. No production settings have been selected.

## Iteration sensitivity

The 400-step run ended with initial pressure residual 0.00628 and initial k residual 0.00168. To distinguish iteration sensitivity from persistent drift, repeat from the original initial state to 2400 steps with the same mesh, equations and acceptance thresholds. Compare steps 2000 and 2400 as well as 200 and 400. Treat any result as a pilot, even when drift falls within bounds.

## Near-ground spacing sensitivity

At step 2400 the largest epsilon discrepancy is 17.40% at 10 mm. The discrepancy falls to 12.47% at 14 mm. Keep the inlet, streamwise mesh, numerics, iteration budget and drift limits fixed. Replace the first ten vertical cells by nine uniform cells up to 20 mm and six graded cells between 20 and 40 mm. Keep 230 uniform cells above. Evaluate the same physical height range on native centres, including the shared 10 mm centre. This is a sensitivity test, with no change to the original verdict.

## Results

The pilot uses a single serial block spanning x = −0.84 to 1.64 m and z = 0 to 0.96 m. It has one cell through the empty direction, a symmetry top and a rough ground wall. The width is an extrusion for 2D computation. The separate 3D geometry has a nominal frontal blockage of 0.794% under the proposed clearances. The OpenFOAM surface check found one closed component with consistent normals and no self-intersection. Confirm the experimental origin before using the solid in a mesh.

| Run | Cells | Steps | U drift | k drift | ε drift | Solver seconds |
|---|---:|---:|---:|---:|---:|---:|
| [Initial](../results/pilot/summary.json) | 29,760 | 400 | 12.42% | 26.40% | 57.38% | 15.6 |
| [Longer](../results/extended/summary.json) | 29,760 | 2,400 | 1.18% | 3.48% | 17.40% | 88.8 |
| [Refined near ground](../results/refined/summary.json) | 30,380 | 2,400 | 1.67% | 1.15% | 8.25% | 93.7 |

All three meshes passed checkMesh. The longer uniform run still exceeded the dissipation target. The refined result meets the exploratory limits, although its maximum U drift increased by 0.49 percentage points. The largest ε error in both long runs was at x = 1.63 m and z = 0.01 m. The final refined net flux discrepancy was 2.60 × 10⁻¹⁰ relative to inlet flow. Different vertical cell centres limit pointwise comparisons away from shared heights.

![Dissipation profile comparison](../results/drift.svg)

**Physical mismatch remains.** With κ = 0.41, Cμ = 0.09 and zero displacement, the pilot uses u* = κ U_H / ln(1 + H/z₀), U = u* ln(1 + z/z₀) / κ, k = u*² / √Cμ and ε = u*³ / [κ(z + z₀)]. At the roof the speed agrees by construction, while k = 0.2076 m²/s² is about 68% below the measured 0.652 m²/s². The uniform k assumption misses the measured vertical variation. [All 24 inlet comparisons](../results/inflow.json) separate this issue from drift. Next, evaluate a measured-profile inlet and its downstream preservation before introducing the building. The measured file has no epsilon column.

## Reproduction on Linux

Tested with Python 3.12 and Debian 13 packages openfoam and libopenfoam 1912.200626-3+b1, openfoam-examples 1912.200626-3 (OpenCFD v1912). Use an initialised environment with blockMesh, checkMesh, surfaceCheck and simpleFoam on PATH. The packaged turbineSiting tutorial supplied the boundary-condition names. Version-specific dictionaries may differ in newer releases. The commands below assume Debian package paths. All solver directories must be new.

~~~sh
export WM_PROJECT_DIR=/usr/share/openfoam
export FOAM_ETC="$WM_PROJECT_DIR/etc"
export FOAM_TUTORIALS=/usr/share/doc/openfoam-examples/examples
work=$(mktemp -d)
python scripts/tutorial.py "$work/tutorial"
surfaceCheck -checkSelfIntersection results/caseA.stl
python pilot.py "$work/base"
python scripts/run_pilot.py "$work/base"
python drift.py "$work/base" "$work/base-out"
python pilot.py "$work/extended" --extended
python scripts/run_pilot.py "$work/extended"
python drift.py "$work/extended" "$work/extended-out" --steps 2000 2400
python pilot.py "$work/refined" --extended --refined
python scripts/run_pilot.py "$work/refined"
python drift.py "$work/refined" "$work/refined-out" --steps 2000 2400 --refined
~~~

The packaged pitzDaily streamlines function failed with an IOstream error at startup. The tutorial script omits that optional postprocessor and keeps the solver settings. [Tutorial trace](../results/tutorial.svg) and [runtime](../results/tutorial.json) show 282 iterations on 12,225 cells. Timings are wall seconds for simpleFoam on the execution host. Peak RSS is the largest child process value on Linux across each script run. These figures do not predict laptop or 3D run costs.

The extractor supports only the generated serial ASCII meshes, ordered with x fastest. It checks the stored inlet against the analytic values. Archived profile rows contain iteration, zero-based x index, zero-based vertical index, U (m/s), k (m²/s²), ε (m²/s³), without a header. The sampled columns are at −0.83, −0.01 and 1.63 m. See drift.heights for z. Recompute the maximum absolute relative errors with the tests. The profiles are sufficient for rescoring. Full flow fields and logs stay in the local run directories. The limits were written locally before the pilot, then committed alongside its results. They are exploratory and carry no claim of external preregistration.
