"""Optional NumPy/SciPy check using physical face centroids and raw fields."""

import argparse
from pathlib import Path

import numpy as np
from scipy.interpolate import RegularGridInterpolator


def read(file, cols):
    s = (
        file.read_text()
        .split("\n(\n", 1)[1]
        .split("\n)", 1)[0]
        .replace("(", " ")
        .replace(")", " ")
    )
    return np.fromstring(s, sep=" ").reshape(-1, cols)


def cells(case):
    root = case / "constant/polyMesh"
    points = read(root / "points", 3)
    faces = read(root / "faces", 5)[:, 1:].astype(int)
    faces_xyz = points[faces].mean(axis=1)
    owners = read(root / "owner", 1).ravel().astype(int)
    neighbors = read(root / "neighbour", 1).ravel().astype(int)
    coords = np.zeros((owners.max() + 1, 3))
    np.add.at(coords, owners, faces_xyz)
    np.add.at(coords, neighbors, faces_xyz[: neighbors.size])
    return np.round(coords / 6, 11)


def check(root, arch):
    total = 0
    worst = 0
    files = sorted(arch.glob("*_building.csv")) + sorted(arch.glob("*_empty.csv"))
    if len(files) != 12:
        raise ValueError("Expected all twelve sample sets")
    for file in files:
        case = root / file.stem
        coords = cells(case)
        axes = [np.unique(v) for v in coords.T]
        ijk = tuple(np.searchsorted(a, c) for a, c in zip(axes, coords.T))
        data = np.loadtxt(arch / (case.name + ".csv"), skiprows=1, delimiter=",")
        for j, step in enumerate(["800", "1000"]):
            values = np.column_stack(
                [read(case / step / "U", 3), read(case / step / "k", 1)]
            )
            full = np.full(tuple(map(len, axes)) + (4,), np.nan)
            full[ijk] = values
            calculated = RegularGridInterpolator(axes, full)(data[:, :3])
            diff = np.max(abs(calculated - data[:, 3 + 4 * j : 7 + 4 * j]))
            if not diff < 1e-7:
                raise ValueError((case, diff))
            worst = max(worst, diff)
            total += calculated.size
        print(case.name, diff, flush=True)
    if total != 18096:
        raise ValueError("Unexpected point count")
    print(total, worst)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--archive", type=Path, default=Path("results/building"))
    args = parser.parse_args()
    check(args.root, args.archive)
