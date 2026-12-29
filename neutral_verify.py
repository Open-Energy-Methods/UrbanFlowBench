"""Recalculate reported centre profiles and drift directly from full fields."""

import argparse
import csv
import json
import math
from pathlib import Path

from drift import field
from neutral import ARCHIVE, RUNS
from stations_verify import axes, internal, value


def verify(root, archive):
    report = json.loads((archive / "summary.json").read_text())
    with (archive / "profiles.csv").open() as stream:
        records = list(csv.DictReader(stream))
    errors = []
    drifts = []
    for name in RUNS:
        case = root / name
        faces, centres = axes(case)
        selected = [r for r in records if r["case"] == name]
        if len(selected) != 17 or len({float(r["z_m"]) for r in selected}) != 17:
            raise ValueError("Incomplete station")
        for q in ("U", "k", "epsilon"):
            raw = internal(case / "1600" / q)
            incoming = field((case / "0" / q).read_text(), "inlet", 902)
            for row in selected:
                v = value(raw, faces[1], float(row["z_m"]), centres)
                errors.append(abs(float(row[q]) / v - 1))
            max_drift = max(
                100 * abs(raw[682 * i + 62 * j + x] / incoming[11 * i + j] - 1)
                for i, h in enumerate(centres)
                if 0.01 - 1e-10 <= h <= 0.30 + 1e-10
                for j in (0, 5, 10)
                for x in (0, 20, 61)
            )
            drifts.append(abs(max_drift - report["runs"][name]["drift_pct"][q]))
    if not all(math.isfinite(e) and e < 1e-8 for e in errors + drifts):
        raise ValueError("Raw-field comparison failed")
    print(f"{len(errors)} centre values, maximum relative difference {max(errors):.3g}")
    print(f"{len(drifts)} drift maxima, maximum difference {max(drifts):.3g} pp")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    args = parser.parse_args()
    verify(args.root, args.archive)
