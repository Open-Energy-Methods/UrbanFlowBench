# Data provenance

[Case A v1](https://doi.org/10.5281/zenodo.15050148), AIJ UWE Benchmark Dataset, collected by Takeshi Ishihara and Kazuki Hibi, curated by Yoshihide Tominaga, Hideki Kikumoto and Tsubasa Okaze. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Related experimental publication [Meng and Hibi, 1998](https://doi.org/10.5359/jawe.1998.76_55).

The two files in A/ are unchanged. The SVG and JSON are derived summaries. The measurement CSV uses a hyphen in RS-caseA.csv. Use the actual deposit filename AF_caseA.csv for the approach data, even though the [case readme](https://zenodo.org/records/15050148/files/readme_caseA.md?download=1) spells it differently.

[manifest.json](manifest.json) records the version-specific Zenodo IDs, roles and published MD5 checksums for all listed files in A, C and D. All seven CSVs are bundled byte-for-byte and checked. Images, spreadsheets, the D surface and source notes remain at the deposits. C and D are reserved for later evaluation.

- [Case C v1](https://doi.org/10.5281/zenodo.15401792), Nonomura et al., CC BY 4.0.
- [Case D v1](https://doi.org/10.5281/zenodo.15402669), Tominaga et al., CC BY 4.0.

Dataset terms apply to the respective data. The original repository code uses the [MIT licence](../LICENSE).

## Evaluation data audit

[Coverage](../results/coverage.json) groups observations by instrument or centre height and approach angle. C has 16 approach heights and D has 13. Only schema, coordinates, completeness and provenance were audited in C and D. No fit or model comparison used their responses.

- [C documentation](https://zenodo.org/records/15401792/files/readme_caseC.md?download=1). Credit Yoshitami Nonomura, Yoshihide Tominaga, Hideki Kikumoto and Tsubasa Okaze. [Related study](https://doi.org/10.14887/jaweam.2003.0.41.0). Each configuration has the same 120 point IDs. The source skips 12 IDs in 1–132. Keep the 0D, 1D and 2D centre heights separate. The thermistor measures scalar speed at z = 0.02 m.
- [D documentation](https://zenodo.org/records/15402669/files/readme_caseD.md?download=1). Credit Yoshihide Tominaga, Hideki Kikumoto and Tsubasa Okaze. The hot-wire series is for 0° only. Of 78 IDs, 33 have measured values. The thermistor series has 66 observed out of 78 for each of 0°, 22.5° and 45°. The loader masks −999.9, preserves negative velocities and normalises the full-width z in the header without editing the source files.

Mean scalar speed and the magnitude of the mean velocity vector are different observables. Specify a comparison method before scoring C or D. The CC BY 4.0 source terms and attribution also accompany derived measurement plots and tables.
