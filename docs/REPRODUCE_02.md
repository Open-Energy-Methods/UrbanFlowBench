# Reproduce the empty-domain comparison

## Offline scoring

Use Python 3.12 from the repository root. No third-party Python packages are needed.

~~~sh
python -m unittest discover -s tests -v
python transport.py
python transport_plot.py
git diff --exit-code -- results/transport
~~~

CI checks the archived data and recomputes the verdict. A failed physics criterion is a study result. CI fails if the evidence is malformed or the verdict changes unexpectedly.

## New CFD runs

Use Linux with OpenCFD v1912 patch 200626 as in the [pilot environment](PILOT.md). The runs here used Debian 13 packages openfoam and libopenfoam 1912.200626-3+b1. Require blockMesh, checkMesh and simpleFoam on PATH. With the Debian packages initialise the environment as below or source your installation's setup before running. Allow approximately 1 GB of storage. Each case uses one solver process. The loop runs sequentially and refuses to overwrite a case.

~~~sh
export WM_PROJECT_DIR=/usr/share/openfoam
export FOAM_ETC="$WM_PROJECT_DIR/etc"
work=$(mktemp -d)
for name in equilibrium measured half double rougher
do
    python experiment.py "$work" "$name" || exit 1
done
python transport.py --extract "$work" --archive "$work/scored"
cat "$work/scored/decision.json"
~~~

Runtime, residual histories and numerical results can vary across machines. The protocol is fixed in [protocol.json](../experiments/protocol.json). The generated case uses the pilot's SIMPLE controls, kEpsilon model, symmetry top, lateral symmetry patches, no-slip ground, kqRWallFunction, epsilonWallFunction and nutkAtmRoughWallFunction. The outlet uses fixed gauge pressure and zero normal gradients for U, k and ε. Inlet and interior profiles are prescribed from the same analytic or tabulated inputs. The measured branch only reads approach observations for constructing its U and k profiles. The case directory also contains the solver logs and full fields.

## Evidence layout

- Each samples.csv stores zero-based x, y and z indices followed by two sets of U in m/s, k in m²/s² and ε in m²/s³. These are cell-centre values. Use experiment.Z for vertical position. The 62 by 11 by 82 block spans −0.84 to 1.64 m longitudinally and −0.84 to 0.84 m laterally. The first, middle and last sampled x positions are −0.82, −0.02 and 1.62 m. The two outer sampled y positions are ±0.7636 m.
- Each checkpoint has 423 drift probes plus 49 additional cells for interpolation to x = 0. The domain spans 0 to 0.96 m vertically. Only 10 to 300 mm enters the criteria. Near-ground and upper extensions can influence those levels.
- Each run.json holds the solver wall time in seconds, peak absolute spanwise velocity at the last iteration, inlet and outlet flow in m³/s, and 50 initial residuals per equation in the stated order. The scripts check all sampled cell coordinates from face connectivity, the local inlet values, the mesh report and the final two checkpoints during extraction. The full logs and 3D fields are regenerated locally.
- The [plane table](../results/transport/plane.csv) compares the 17 measured approach levels with the empty-domain reconstruction at x = y = 0. U is streamwise velocity, k is turbulent kinetic energy. The [decision](../results/transport/decision.json) records percentages, worst drift indices, residual maxima, flux discrepancy and each gate.
