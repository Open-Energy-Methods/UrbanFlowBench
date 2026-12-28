# Case A · technical note 01

## Geometry and units

The [experiment description](https://zenodo.org/records/15050148/files/readme_caseA.md?download=1) specifies width, depth and height of 80, 80 and 160 mm respectively. The [diagram check](PROTOCOL_03.md#physical-frame) confirms the origin at the base centre, flow toward +x and measurements at y ≤ 0. The v0.3 mesh generator checks the coordinates of the 66 centre-plane readings and the two 60-point horizontal planes.

The approach file reports height, mean streamwise velocity, three RMS fluctuation components and turbulent kinetic energy. The spatial file includes measurement IDs, coordinates and all three mean velocities. The RMS values are dimensional. Any intensity calculation must name its velocity denominator.

## Reynolds number and probe height

The [dataset readme](https://zenodo.org/records/15050148/files/readme_caseA.md?download=1) associates about 24,000 with height. [Meng and Hibi (1998)](https://doi.org/10.5359/jawe.1998.76_55), section 2.1, p. 55, use the approach speed at roof height and the **width** b. The [original paper](https://www.jstage.jst.go.jp/article/jawe1982/1998/76/1998_76_55/_pdf/-char/en) resolves the discrepancy left open in the v0.3 protocol. Using the benchmark inputs U_H = 4.491 m/s and ν = 1.5 × 10⁻⁵ m²/s gives 23,952 for b = 0.08 m and 47,904 for H = 0.16 m. No change to viscosity is warranted by this difference.

In section 3.4, p. 63, the authors use the sign of mean U **5 mm** from the surfaces. They report a roof bubble length near 0.52 b from the leading edge and a downstream return at about 1.92 b from the centre (1.42 b behind the rear wall). The archived centreline comparison samples **10 mm** from the surfaces. The [v0.3.1 traction estimate](RESULTS_031.md#what-happens-at-the-wall) uses wall faces and adjacent cells. Keep the three observables separate.

## Internal checks

Reconstruct k as half the sum of squares of the three RMS components. Across 24 approach rows and 186 spatial measurement rows (210 total) the largest absolute discrepancy is 0.0004985 m²/s², consistent with k reported to three decimal places. This checks internal consistency only. The approach file provides no measured dissipation profile.

## Overlapping points

At y = 0 and z = 0.01 m, five locations appear twice. IDs 47 and 111 at x = 0.16 m have vertical velocities of +0.191 and −0.087 m/s. The difference is 0.278 m/s. Its cause is unknown. These five pairs alone cannot establish measurement uncertainty for the entire field.

Retain both readings. For the map, average streamwise velocity within each location and divide by U_H = 4.491 m/s, the measured roof-height approach speed. Use the same denominator for the signed U error score. For the proposed primary error score, average the two absolute errors at any shared coordinate before averaging over locations. This gives each location equal weight and avoids cancellation of signed errors. Report each original residual separately and show sensitivity to row weighting. Keep repeated coordinates together in any future split.
