# v0.3.4 · Can a parallel flow preserve the incident profiles?

This is a retrospective physics diagnostic. The [six v0.3.3 outcomes](RESULTS_033.md) are known. Freeze the [scope](../experiments/protocol_034.json) before reconstructing budgets. No solves, parameter changes, new acceptance rules, model selection, building responses or C/D data. Preserve every earlier verdict.

## Necessary conditions

For steady, neutral, unforced, incompressible, horizontally homogeneous flow with zero crossflow, examine the vertical derivative of total kinematic shear, the symmetry top and the pressure conditions. Compare measured Reynolds shear plus the molecular contribution with constant total stress and with a linear stress vanishing at the top. Use the 10–300 mm band, omitting the interpolated stress observation. Show the implications of the high-Re log-law solution for the actual k–ε coefficients. Verify an analytic control with compatible coefficients and report what changes at the configured κ. Treat the observed profiles as averages with unknown uncertainty.

## Transport

Use k and ε production, destruction and effective diffusion in the standard model. First impose exact horizontal homogeneity. Sample all three frozen inlet functions on the original vertical grid and with each cell split into two and four equal parts. Use the resolved slope of U and retain the original ε prescription. Report signed and absolute integrated imbalances normalized by integrated destruction over each band. Report actual band faces. Refinement here checks the one-dimensional operator on piecewise data, without refining the original CFD solutions.

Next use all six final empty-domain solutions, including the failed shear controls. Analyse the two cells across x = 0 on the centreline at every native height from 10 to 300 mm. Archive the immediate neighbours, velocity, turbulent viscosity, k, ε and face volume fluxes. Estimate production from all velocity gradients, face-normal diffusive fluxes and bounded scalar transport from the saved fluxes. Report both linear interpolation and upwind face values to expose reconstruction sensitivity. Report horizontal and vertical contributions separately. These approximations do not reproduce the OpenFOAM matrix or its solver residuals.

Integrate by cell volume in the full band and in the two sub-bands. Normalize each equation by its own positive destruction integral. Keep the primary focus on stress18. For the other cases show how the balance varies with the prescribed rule and floor roughness. Verify the stencil against the recorded samples and the operator against manufactured fields. Stop after the balance and boundary audit. Keep transfer blocked.
