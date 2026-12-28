"""Optional NumPy/SciPy check using physical face centroids and raw fields."""

import argparse
import re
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


def check_wall(case, arch, coords):
    """Select wall faces geometrically, independently of the block indices."""
    root = case / "constant/polyMesh"
    pts = read(root / "points", 3)
    faces = read(root / "faces", 5)[:, 1:].astype(int)
    owners = read(root / "owner", 1).ravel().astype(int)
    boundary = (root / "boundary").read_text()
    expected = np.genfromtxt(
        arch / (case.name + "_wall.csv"),
        delimiter=",",
        names=True,
        dtype=None,
        encoding="utf8",
    )
    surfaces = (
        {"ground": ("floor", 0.0)}
        if case.name.endswith("empty")
        else {"ground": ("wake", 0.0), "building": ("roof", 0.16)}
    )
    total = 0
    for patch, (key, height) in surfaces.items():
        count, start = map(
            int,
            re.search(
                patch + r"\s*\{[^}]*nFaces\s+(\d+);\s*startFace\s+(\d+)", boundary
            ).groups(),
        )
        centres = pts[faces[start : start + count]].mean(axis=1)
        keep = np.isclose(centres[:, 1], 0) & np.isclose(centres[:, 2], height)
        if key == "wake":
            keep &= centres[:, 0] > 0.04
        indices = np.flatnonzero(keep)
        idx = indices[np.argsort(centres[indices, 0])]
        cells = owners[start + idx]
        for step in (800, 1000):
            folder = case / str(step)
            u = read(folder / "U", 3)[cells, 0]
            text = (folder / "nut").read_text()
            patch_text = text.split("    " + patch + "\n")[1].split("}")[0]
            nu_t = np.fromstring(patch_text.split("\n(\n")[1].split("\n)")[0], sep=" ")[
                idx
            ]
            d = coords[cells, 2] - height
            rows = expected[
                (expected["iteration"] == step) & (expected["surface"] == key)
            ]
            for field, values in [
                ("x_m", centres[idx, 0]),
                ("distance_m", d),
                ("nut_wall_m2_s", nu_t),
                ("Ux_m_s", u),
            ]:
                np.testing.assert_allclose(rows[field], values, atol=1e-10, rtol=0)
            total += len(idx)
    if total != len(expected):
        raise ValueError("Wall sample count")
    return total


def check_extra(case, arch, coords, axes, ijk):
    """Compare earlier occupied U snapshots and final native drift profiles."""
    if case.name.endswith("_building"):
        data = np.loadtxt(arch / (case.name + "_early.csv"), skiprows=1, delimiter=",")
        if data.shape != (181, 6):
            raise ValueError("Missing early samples")
        for j, step in enumerate(["200", "400", "600"]):
            full = np.full(tuple(map(len, axes)), np.nan)
            full[ijk] = read(case / step / "U", 3)[:, 0]
            values = RegularGridInterpolator(axes, full)(data[:, :3])
            np.testing.assert_allclose(
                values, data[:, j + 3], atol=1e-7, rtol=0, equal_nan=False
            )
        return 181 * 3
    data = np.loadtxt(arch / (case.name + "_native.csv"), skiprows=1, delimiter=",")
    diss = "omega" if (case / "0/omega").exists() else "epsilon"
    values = np.column_stack(
        [
            read(case / "1000" / field, n)[:, 0]
            for field, n in (("U", 3), ("k", 1), (diss, 1))
        ]
    )
    from scipy.spatial import cKDTree

    distance, indices = cKDTree(coords).query(data[:, :3])
    if distance.max() > 1e-9 or len(set(indices)) != len(indices):
        raise ValueError("Native cell coordinate mismatch")
    np.testing.assert_allclose(
        values[indices], data[:, 3:], atol=1e-8, rtol=0, equal_nan=False
    )
    return 3 * len(indices)


def check(root, arch, wake=False, diagnostics=False):
    extra = 0
    total = 0
    worst = 0
    files = sorted(arch.glob("*_building.csv")) + sorted(arch.glob("*_empty.csv"))
    wall_count = 0
    if len(files) != (8 if wake or diagnostics else 12):
        raise ValueError("Missing or extra sample sets")
    for file in files:
        case = root / file.stem
        coords = cells(case)
        if wake or diagnostics:
            wall_count += check_wall(case, arch, coords)
        axes = [np.unique(v) for v in coords.T]
        ijk = tuple(np.searchsorted(a, c) for a, c in zip(axes, coords.T))
        if diagnostics:
            extra += check_extra(case, arch, coords, axes, ijk)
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
    if total != (12184 if diagnostics else 12064 if wake else 18096):
        raise ValueError("Unexpected point count")
    if wake and wall_count != 944:
        raise ValueError("Unexpected wall count")
    if diagnostics:
        if extra != 5841:
            raise ValueError("Unexpected history or native sample count")
        if wall_count != 972:
            raise ValueError("Unexpected wall count")
        print("Additional U and native field values", extra)
    print(total, worst, wall_count)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--archive", type=Path, default=Path("results/building"))
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--diagnostics",
        action="store_true",
        help="Check v0.3.2 wall, native and history samples",
    )
    mode.add_argument(
        "--wake", action="store_true", help="Check v0.3.1 archive including wall inputs"
    )
    args = parser.parse_args()
    check(args.root, args.archive, args.wake, args.diagnostics)
