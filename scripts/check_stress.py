"""Optional raw-field cross-check using NumPy and SciPy on the physical mesh."""

import argparse
import csv
import json
from pathlib import Path

import numpy as np
from check_case_a import cells, read
from scipy.interpolate import RegularGridInterpolator

ROOT = Path(__file__).resolve().parents[1]


def verify(root, archive):
    cases = json.loads((ROOT / "experiments/protocol_033.json").read_text())["runs"]
    with (archive / "profiles.csv").open() as stream:
        profiles = list(csv.DictReader(stream))
    if len(profiles) != 17 * len(cases):
        raise ValueError("Unexpected profile coverage")
    for name in cases:
        path = root / name
        xyz = cells(path)
        # Coalesce floating-point copies of a plane (1e-11 m apart).
        # Use the median physical location, preserving the original field values.
        axes, lookup = [], []
        for axis in xyz.T:
            levels, idx = np.unique(axis.round(9), return_inverse=True)
            centres = np.array([np.median(axis[idx == i]) for i in range(len(levels))])
            if np.max(abs(axis - centres[idx])) > 2e-11:
                raise ValueError("Unexpected coordinate spread within a plane")
            axes.append(centres)
            lookup.append(idx)
        lookup = tuple(lookup)
        if tuple(map(len, axes)) != (62, 11, 82):
            raise ValueError("Unexpected grid")
        ids = np.full((62, 11, 82), -1)
        ids[lookup] = np.arange(len(xyz))
        if ids.min() < 0:
            raise ValueError("Incomplete cell coordinates")
        data = np.loadtxt(archive / name / "samples.csv", delimiter=",", skiprows=1)
        if data.shape != (472, 9):
            raise ValueError("Missing or extra probes")
        for j, t in enumerate(("1400", "1600")):
            folder = path / t
            velocity = read(folder / "U", 3)
            fields = np.column_stack(
                [velocity[:, 0], read(folder / "k", 1), read(folder / "epsilon", 1)]
            )[ids]
            observed = fields[tuple(data[:, :3].astype(int).T)]
            np.testing.assert_allclose(
                observed,
                data[:, 3 + j * 3 : 6 + j * 3],
                rtol=0,
                atol=1e-11,
                equal_nan=False,
            )
        nut = read(folder / "nut", 1).ravel()[ids]
        w = velocity[:, 2][ids]
        points = np.loadtxt(archive / name / "centre.csv", delimiter=",", skiprows=1)
        if points.shape != (100, 5):
            raise ValueError("Centre plane stencil")
        x, z = points[:, :2].astype(int).T
        check = np.column_stack([fields[x, 5, z, 0], w[x, 5, z], nut[x, 5, z]])
        np.testing.assert_allclose(
            check, points[:, 2:], rtol=0, atol=1e-11, equal_nan=False
        )
        rows = [r for r in profiles if r["case"] == name]
        if len(rows) != 17:
            raise ValueError("Profile coverage")
        heights = np.array([float(r["z_m"]) for r in rows])
        target = np.column_stack((np.zeros((17, 2)), heights))
        centre = RegularGridInterpolator(axes, fields)(target)
        expected = np.array(
            [
                [float(r[key]) for key in ("U_centre", "k_centre", "epsilon_centre")]
                for r in rows
            ]
        )
        np.testing.assert_allclose(centre, expected, rtol=0, atol=1e-7, equal_nan=False)
        x_axis, _, z_axis = axes
        left = np.searchsorted(x_axis, 0) - 1
        face = slice(left, left + 2)
        du = np.gradient(fields[face, 5, :, 0], z_axis, axis=1)
        dw = np.diff(w[face, 5, :], axis=0) / np.diff(x_axis[face])
        stress = np.mean(nut[face, 5, :] * (du + dw), axis=0)
        tau = np.interp(heights, z_axis, stress)
        reference = np.array([float(r["tau_centre_estimate"]) for r in rows])
        np.testing.assert_allclose(tau, reference, rtol=0, atol=1e-7, equal_nan=False)
        print(
            name,
            "max centre difference",
            np.max(abs(centre - expected)),
            "max stress difference",
            np.max(abs(tau - reference)),
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--archive", type=Path, default=ROOT / "results/stress")
    args = parser.parse_args()
    verify(args.root, args.archive)
