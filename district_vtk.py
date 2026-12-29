"""Cross-check district samples from ASCII foamToVTK exports without the mesh generator."""

import argparse
import csv
import json
import math
from bisect import bisect_left
from itertools import batched, product
from pathlib import Path
from xml.etree import ElementTree


def fields(path):
    """Use only the exported connectivity, coordinates and fields."""
    root = ElementTree.parse(path)

    def numbers(name, convert):
        node = root.find(f".//DataArray[@Name='{name}']")
        if node is None or node.attrib["format"] != "ascii":
            raise ValueError(f"Expected an ASCII {name} field")
        return map(convert, node.text.split())

    if list(numbers("TimeValue", float)) != [600.0]:
        raise ValueError("Expected iteration 600")
    points = list(batched(numbers("Points", float), 3))
    cells = batched(numbers("connectivity", int), 8)
    vel = batched(numbers("U", float), 3)
    values = {}
    for i, (ids, u, k, kind, offset) in enumerate(
        zip(
            cells,
            vel,
            numbers("k", float),
            numbers("types", int),
            numbers("offsets", int),
            strict=True,
        ),
        1,
    ):
        if kind != 12 or offset != 8 * i or len(ids) != 8 or len(u) != 3:
            raise ValueError("Expected one vector per hexahedron")
        coords = zip(*(points[p] for p in ids), strict=True)
        xyz = tuple((min(axis) + max(axis)) / 2 for axis in coords)
        if xyz in values or not all(map(math.isfinite, (*xyz, *u, k))):
            raise ValueError("Invalid exported cell")
        values[xyz] = (*u, k)
    return values


def weights(axis, x):
    i = bisect_left(axis, x)
    if i < len(axis) and abs(axis[i] - x) < 1e-10:
        return [(axis[i], 1.0)]
    if i > 0 and abs(axis[i - 1] - x) < 1e-10:
        return [(axis[i - 1], 1.0)]
    if i == 0 or i == len(axis):
        raise ValueError("Probe outside cell centres")
    a, b = axis[i - 1 : i + 1]
    return [(a, (b - x) / (b - a)), (b, (x - a) / (b - a))]


def replay(values, rows):
    axes = [sorted({p[j] for p in values}) for j in range(3)]
    errors = []
    for row in rows:
        corners = [
            weights(axis, float(row[key]))
            for axis, key in zip(axes, "xyz", strict=True)
        ]
        estimate = [0.0] * 4
        for combination in product(*corners):
            cell, coef = zip(*combination, strict=True)
            for j, value in enumerate(values[cell]):
                estimate[j] += math.prod(coef) * value
        target = [float(row[k + "_600"]) for k in ("u", "v", "w", "k")]
        if not all(map(math.isfinite, target)):
            raise ValueError("Invalid reference probe")
        errors.append(
            (math.dist(estimate[:3], target[:3]), abs(estimate[3] - target[3]))
        )
    return {
        "points": len(errors),
        "max_velocity_difference_m_s": max(e[0] for e in errors),
        "max_k_difference_m2_s2": max(e[1] for e in errors),
    }


def check(work, archive):
    result = {}
    for name in ("district_0", "district_22.5", "district_45"):
        (vtu,) = (work / name / "VTK").glob("*/internal.vtu")
        with (archive / f"{name}.csv").open() as stream:
            rows = list(csv.DictReader(stream))
        if {int(row["id"]) for row in rows} != set(range(1, 79)) or len(rows) != 78:
            raise ValueError("Unexpected district coverage")
        result[name] = replay(fields(vtu), rows)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("archive", type=Path)
    args = parser.parse_args()
    print(json.dumps(check(args.work, args.archive), indent=2, allow_nan=False))
