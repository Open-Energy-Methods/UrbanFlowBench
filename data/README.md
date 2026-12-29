# Data provenance

[Case A v1](https://doi.org/10.5281/zenodo.15050148), AIJ UWE Benchmark Dataset, collected by Takeshi Ishihara and Kazuki Hibi, curated by Yoshihide Tominaga, Hideki Kikumoto and Tsubasa Okaze. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Related experimental publication [Meng and Hibi, 1998](https://doi.org/10.5359/jawe.1998.76_55).

The two files in A/ are unchanged. The SVG and JSON are derived summaries. The measurement CSV uses a hyphen in RS-caseA.csv. Use the actual deposit filename AF_caseA.csv for the approach data, even though the [case readme](https://zenodo.org/records/15050148/files/readme_caseA.md?download=1) spells it differently.

[manifest.json](manifest.json) records the version-specific Zenodo IDs, roles and published MD5 checksums for all listed files in A, C and D. All seven CSVs are bundled byte-for-byte and checked. The Case D surface is also bundled unchanged. Images, spreadsheets and source notes remain at the deposits.

- [Case C v1](https://doi.org/10.5281/zenodo.15401792), Nonomura et al., CC BY 4.0.
- [Case D v1](https://doi.org/10.5281/zenodo.15402669), Tominaga et al., CC BY 4.0.

Dataset terms apply to the respective data. The original repository code uses the [MIT licence](../LICENSE).

## Evaluation data audit

[Coverage](../results/coverage.json) groups observations by instrument or centre height and approach angle. C has 16 approach heights and D has 13. The inventory checks schema, coordinates, completeness and provenance. The [Case C](../docs/PROTOCOL_04.md) and [Case D](../docs/PROTOCOL_05.md) comparisons use separate protocols.

- [C documentation](https://zenodo.org/records/15401792/files/readme_caseC.md?download=1). Credit Yoshitami Nonomura, Yoshihide Tominaga, Hideki Kikumoto and Tsubasa Okaze. [Related study](https://doi.org/10.14887/jaweam.2003.0.41.0). Each configuration has the same 120 point IDs. The source skips 12 IDs in 1–132. Keep the 0D, 1D and 2D centre heights separate. The thermistor measures scalar speed at z = 0.02 m.
- [D documentation](https://zenodo.org/records/15402669/files/readme_caseD.md?download=1). Credit Yoshihide Tominaga, Hideki Kikumoto and Tsubasa Okaze. The hot-wire series is for 0° only. Of 78 IDs, 33 have measured values. The thermistor series has 66 observed out of 78 for each of 0°, 22.5° and 45°. The loader masks −999.9, preserves negative velocities and normalises the full-width z in the header without editing the source files.

Mean scalar speed and the magnitude of the mean velocity vector are different observables. The CC BY 4.0 source terms and attribution also accompany derived measurement plots and tables.

## Case A shear stress

The [incident stress transcription](../experiments/meng_hibi_tau.csv) comes from Yan Meng and Kazuki Hibi, 1998, [Table 1, p. 57](https://doi.org/10.5359/jawe.1998.76_55). It is a separate transcription of numerical facts. The AIJ deposit licence above covers the deposited data. The [paper PDF](https://www.jstage.jst.go.jp/article/jawe1982/1998/76/1998_76_55/_pdf/-char/en) inspected had SHA-256 `944c6eb992ae7c3fd42702639c0acf74c45c976ab22d687f4992cb7006c4172a`. Convert z/b to metres with b = 0.08 m. The final column is −mean(u′w′) in m²/s². At z/b = 2.875 the scan is partly obscured. Leave that cell blank in the source and flag its linear interpolation (0.1505 m²/s²) in the derived table. The [protocol](../experiments/protocol_033.json) pins the transcription digest.

The legacy [LF-caseA.xls](https://zenodo.org/records/15050148/files/LF-caseA.xls?download=1) was checked via the [pinned mirror](https://github.com/Eddy3D-Dev/AIJ-Data-Validation/blob/983389171d8e4faf23bcd1207c4fb541c3d9f0aa/raw/cases/case-a/LF-caseA.xls) against the published MD5 in the manifest. The 24 Inflow rows agree with the CSV in height after conversion and in U, with k agreeing to rounding. Neither file lists τ or ε. No original AIJ file has been changed.


The original [BD_caseD.stl](D/BD_caseD.stl) was retrieved from a [pinned mirror](https://github.com/Eddy3D-Dev/AIJ-Data-Validation/blob/983389171d8e4faf23bcd1207c4fb541c3d9f0aa/raw/cases/case-d/BD_caseD.stl). Its bytes match the Zenodo v1 MD5. The [district generator](../district.py) reconstructs verified boxes to avoid duplicated facets and reversed roofs. District outlines, extracted observations, comparisons and maps are derived from Case D, Tominaga, Kikumoto and Okaze, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
