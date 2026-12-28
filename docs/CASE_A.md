# Case A · technical note 01

## Geometry and units

The [experiment description](https://zenodo.org/records/15050148/files/readme_caseA.md?download=1) specifies width, depth and height of 80, 80 and 160 mm respectively. The [diagram check](PROTOCOL_03.md#physical-frame) confirms the origin at the base centre, flow toward +x and measurements at y ≤ 0. The v0.3 mesh generator checks the coordinates of the 66 centre-plane readings and the two 60-point horizontal planes.

The approach file reports height, mean streamwise velocity, three RMS fluctuation components and turbulent kinetic energy. The spatial file includes measurement IDs, coordinates and all three mean velocities. The RMS values are dimensional. Any intensity calculation must name its velocity denominator.

## Internal checks

Reconstruct k as half the sum of squares of the three RMS components. Across 24 approach rows and 186 spatial measurement rows (210 total) the largest absolute discrepancy is 0.0004985 m²/s², consistent with k reported to three decimal places. This checks internal consistency only. The approach file provides no measured dissipation profile.

## Overlapping points

At y = 0 and z = 0.01 m, five locations appear twice. IDs 47 and 111 at x = 0.16 m have vertical velocities of +0.191 and −0.087 m/s. The difference is 0.278 m/s. Its cause is unknown. These five pairs alone cannot establish measurement uncertainty for the entire field.

Retain both readings. For the map, average streamwise velocity within each location and divide by U_H = 4.491 m/s, the measured roof-height approach speed. Use the same denominator for the signed U error score. For the proposed primary error score, average the two absolute errors at any shared coordinate before averaging over locations. This gives each location equal weight and avoids cancellation of signed errors. Report each original residual separately and show sensitivity to row weighting. Keep repeated coordinates together in any future split.
