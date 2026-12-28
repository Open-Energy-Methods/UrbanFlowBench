# v0.3.2 · Case A numerical and inlet diagnostics

The [v0.3.1 outcomes](RESULTS_031.md) are known. Freeze the [eight new runs](../experiments/protocol_032.json) and stop after this matrix. Use the same serial solver, 1,000 SIMPLE iterations from the original initialization, 0.1 mm floor roughness length, viscosity, outer boundaries and coordinate conventions. Preserve all failures. No tuning to building data, model selection or transfer to C or D.

## Tests

1. **SST stability.** Compare against the archived failed building case and its empty partner on the unchanged v0.3.1 mesh. Run two new pairs. In relaxed change only U, k and ω equation relaxation from 0.7 to 0.4. In upwind retain the original relaxation and change only velocity convection from bounded linear upwind to bounded first-order upwind. Keep pressure relaxation at 0.3. The second test deliberately adds numerical diffusion. It cannot qualify a production scheme.
2. **Lower mesh.** For the standard k–ε measured-inlet pair change only the uniform vertical interval count from ground to roof from 14 to 28. Keep the roof and horizontal grids unchanged. Compare at identical physical points with the v0.3.1 standard pair. This changes the inlet sampling and vertical wall resolution as well as the first floor cell. Check wall units and the centreline floor traction sign bracket using the v0.3.1 conventions.
3. **Empty controls.** Run the original equilibrium inlet with standard k–ε on both grids. Compare with the measured-inlet empties on the same grids. Report maximum drift in U, k and ε or ω across the original nine columns, reconstruction at 17 common physical heights and centreline floor traction. Interpret the earlier 5/10/15% drift and 10/20% reconstruction limits as context. Do not equate ω with ε or infer physical roughness. The equilibrium control changes the full inlet prescription.

## Evaluation

Apply the [unchanged numerical rules](PROTOCOL_03.md#matrix-fixed-before-solves) to every run, including maximum initial residuals over iterations 951–1,000, final flux mismatch, positivity of the native turbulence fields and the 800–1,000 checkpoint change. Report bounding messages. Preserve the final two checkpoints for offline scoring.

At every 200 steps record occupied U at (160, −70, 10) mm, the known SST hotspot. Show the largest absolute change in U divided by U_H and count locations exceeding 1% at 10 and 100 mm for each adjacent pair of new occupied snapshots. Keep the reference 800–1,000 comparison. These diagnostics add no acceptance rules. Never interpret SIMPLE iterations as physical time.

Report final signed U at the four downstream centreline probes, the location-weighted U error across 181 locations and in the wake, and the change in occupied and occupied-minus-empty U relative to the corresponding reference. A failed calculation remains diagnostic. Include the matched empty comparison when judging a change in the wake. No predictive claim follows from a numerical pass.
