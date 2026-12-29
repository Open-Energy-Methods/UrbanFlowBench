"""Cross-check station interpolation and drift from serial field files, without archive sampling."""

import argparse
import csv
import json
import math
from pathlib import Path

from development import ARCHIVE, RUNS
from drift import field
from stations_verify import axes, internal, value


def check_case(path, distance, records, result):
    nx = 41 + round(distance * 25)
    faces, heights = axes(path, nx)
    if faces != [nx - 49, nx - 41, nx - 33]:
        raise ValueError("Unexpected station placement")
    final = path / "1600"
    if any(field((final / "phi").read_text(), "top", nx * 11)):
        raise ValueError("Nonzero normal flux at top")
    lookup = {(float(row["x_m"]), float(row["z_m"])): row for row in records}
    if len(lookup) != 51 or len(records) != 51:
        raise ValueError("Missing or repeated station")
    errors = []
    drifts = {}
    for q in ("U", "k", "epsilon"):
        raw = internal(final / q, nx)
        inlet = field((path / "0" / q).read_text(), "inlet", 82 * 11)
        # Read prescribed face values directly and select the three gate columns.
        drift = max(
            100 * abs(raw[ix + nx * (iy + 11 * iz)] / inlet[iy + 11 * iz] - 1)
            for iz, h in enumerate(heights)
            if 0.01 - 1e-10 <= h <= 0.30 + 1e-10
            for iy in (0, 5, 10)
            for ix in (0, nx - 42, nx - 1)
        )
        drifts[q] = abs(drift - result["drift_pct"][q])
        for x, face in zip((-0.32, 0.0, 0.32), faces, strict=True):
            for mm in (
                10,
                20,
                40,
                60,
                80,
                100,
                120,
                140,
                160,
                165,
                170,
                180,
                190,
                210,
                230,
                250,
                300,
            ):
                z = mm / 1000
                expected = value(raw, face, z, heights, nx)
                errors.append(abs(float(lookup[x, z][q]) / expected - 1))
    if not all(math.isfinite(v) and v <= 1e-8 for v in [*errors, *drifts.values()]):
        raise ValueError(f"Raw comparison failed in {path.name}")
    return errors, list(drifts.values())


def verify(root, archive):
    report = json.loads((archive / "summary.json").read_text())
    with (archive / "profiles.csv").open() as stream:
        data = list(csv.DictReader(stream))
    if len(data) != 51 * len(RUNS):
        raise ValueError("Unexpected profile table size")
    errors = []
    drifts = []
    for name, (distance, _) in RUNS.items():
        local, delta = check_case(
            root / name,
            distance,
            [r for r in data if r["case"] == name],
            report["runs"][name],
        )
        errors.extend(local)
        drifts.extend(delta)
    print(f"{len(errors)} station values, peak relative difference {max(errors):.3g}")
    print(f"{len(drifts)} drift maxima, peak difference {max(drifts):.3g} pp")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    args = parser.parse_args()
    verify(args.root, args.archive)
