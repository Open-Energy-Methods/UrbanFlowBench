"""Cross-check reported profiles directly against the original structured mesh and fields.

Use vertex coordinates, vertical interpolation first, and equal face weights.
Keep this path independent of the extraction and interpolation code.
"""

import argparse
import csv
import itertools
import math
from bisect import bisect_left
from pathlib import Path

from stress import RUNS


def internal(path, nx=62):
    body = path.read_text().split("internalField", 1)[1]
    vals = body.split("\n(\n", 1)[1].split("\n)", 1)[0].splitlines()
    if len(vals) != nx * 11 * 82:
        raise ValueError(f"Unexpected size in {path}")
    return [float(v.lstrip("(").split()[0]) for v in vals]


def axes(case, nx=62):
    points = (
        (case / "constant/polyMesh/points")
        .read_text()
        .split("\n(\n", 1)[1]
        .split("\n)", 1)[0]
    )
    coords = [tuple(map(float, v.strip("()").split())) for v in points.splitlines()]
    if len(coords) != (nx + 1) * 12 * 83:
        raise ValueError("Unexpected mesh")
    x, y, z = [sorted(set(v)) for v in zip(*coords, strict=True)]
    # Near the zero plane points have small roundoff differences in x.
    x = sorted({round(v, 10) for v in x})
    if any(abs(b - a - 0.04) > 1e-10 for a, b in itertools.pairwise(x)):
        raise ValueError("Nonuniform streamwise mesh")
    if (len(x), len(y), len(z)) != (nx + 1, 12, 83) or abs(y[5] + y[6]) > 1e-10:
        raise ValueError("Mesh layout differs")
    return [x.index(s) for s in (-0.32, 0.0, 0.32)], [
        (a + b) / 2 for a, b in itertools.pairwise(z)
    ]


def value(data, face, z, centres, nx=62):
    upper = bisect_left(centres, z)
    if not 0 < upper < len(centres):
        raise ValueError("Height outside mesh")
    h0, h1 = centres[upper - 1 : upper + 1]

    # At the first requested height mesh output rounding can move the bracket.
    def column(ix):
        n = (upper * 11 + 5) * nx + ix
        return (data[n - 11 * nx] * (h1 - z) + data[n] * (z - h0)) / (h1 - h0)

    return (column(face - 1) + column(face)) / 2


def verify(root, archive):
    with (archive / "profiles.csv").open() as stream:
        records = list(csv.DictReader(stream))
    heights = {
        0.01,
        0.02,
        0.04,
        0.06,
        0.08,
        0.10,
        0.12,
        0.14,
        0.16,
        0.165,
        0.17,
        0.18,
        0.19,
        0.21,
        0.23,
        0.25,
        0.30,
    }
    errors = []
    for case in RUNS:
        path = root / case
        faces, centres = axes(path)
        for key in ("U", "k", "epsilon"):
            field = internal(path / "1600" / key)
            rows = [r for r in records if r["case"] == case and r["field"] == key]
            if len(rows) != 17 or {float(r["z_m"]) for r in rows} != heights:
                raise ValueError("Incomplete report")
            for r in rows:
                for pos, ix in zip(
                    ("upstream", "centre", "downstream"), faces, strict=True
                ):
                    raw = value(field, ix, float(r["z_m"]), centres)
                    err = abs(float(r[pos]) / raw - 1)
                    if not math.isfinite(err) or err > 1e-8:
                        raise ValueError(
                            f"Raw mismatch at {case}, {key}, {pos}, {r['z_m']}"
                        )
                    errors.append(err)
    print(
        f"{len(errors)} final samples checked. Largest relative difference {max(errors):.3g}"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--archive", type=Path, default=Path("results/stations"))
    args = parser.parse_args()
    verify(args.root, args.archive)
