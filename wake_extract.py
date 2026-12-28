"""Extract model-specific checkpoint evidence and horizontal wall traction inputs."""

import argparse
import csv
import math
import re
from pathlib import Path

from building_extract import TIMES, archive_case
from drift import field, numbers
from wake import ARCHIVE, CASES, PLAN, grid, profile

HEADER = ["iteration", "surface", "x_m", "distance_m", "Ux_m_s", "nut_wall_m2_s"]


def variables(model):
    return ("U", "k", "omega" if model == "kOmegaSST" else "epsilon")


def surfaces(mesh):
    """Expected centreline owners. Omit the upstream ground and vertical walls."""
    a, b, c = mesh.counts[0]
    h = mesh.counts[2][0]
    y = len(mesh.centres[1]) // 2
    if abs(mesh.centres[1][y]) > 1e-10:
        raise ValueError("Missing centre plane")
    if mesh.domain == "empty":
        for i in range(a + b + c):
            yield (
                "floor",
                "ground",
                mesh.index[i, y, 0],
                mesh.centres[0][i],
                mesh.centres[2][0],
            )
        return
    for name, patch, indices, k, z in [
        ("roof", "building", range(a, a + b), h, 0.16),
        ("wake", "ground", range(a + b, a + b + c), 0, 0.0),
    ]:
        for i in indices:
            yield (
                name,
                patch,
                mesh.index[i, y, k],
                mesh.centres[0][i],
                mesh.centres[2][k] - z,
            )


def boundary(path, mesh):
    root = path / "constant/polyMesh"

    def lines(key):
        return (
            (root / key)
            .read_text()
            .split("\n(\n", 1)[1]
            .split("\n)", 1)[0]
            .splitlines()
        )

    owners = lines("owner")
    faces = lines("faces")
    pts = lines("points")
    spec = (root / "boundary").read_text()
    patches = {}
    for patch in ("building", "ground") if mesh.domain == "building" else ("ground",):
        n, start = map(
            int,
            re.search(
                patch + r"\s*\{[^}]*nFaces\s+(\d+);\s*startFace\s+(\d+)", spec
            ).groups(),
        )
        patches[patch] = (
            n,
            start,
            {int(c): i for i, c in enumerate(owners[start : start + n])},
        )
    result = []
    for name, patch, cell, x, d in surfaces(mesh):
        n, start, lookup = patches[patch]
        i = lookup[cell]
        face = faces[start + i]
        ids = list(map(int, face[2:-1].split()))
        coords = [list(map(float, pts[j][1:-1].split())) for j in ids]
        z = 0.16 if name == "roof" else 0
        if (
            len(ids) != 4
            or any(abs(p[2] - z) > 1e-10 for p in coords)
            or any(
                abs(sum(p[j] for p in coords) / 4 - v) > 1e-9
                for j, v in enumerate((x, 0.0))
            )
        ):
            raise ValueError("Wall face does not match the probe")
        result.append((name, patch, cell, x, d, i))
    return result, {patch: info[0] for patch, info in patches.items()}


def wall_rows(path, mesh, steps=TIMES):
    layout, counts = boundary(path, mesh)
    for step in steps:
        folder = path / str(step)
        raw = (folder / "nut").read_text()
        viscosity = {p: field(raw, p, n) for p, n in counts.items()}
        velocity = (folder / "U").read_text()
        u = numbers(velocity.split("internalField", 1)[1], len(mesh.cells))
        for p in counts:
            if not re.search(r"\b" + p + r"\s*\{\s*type\s+noSlip;", velocity):
                raise ValueError("No-slip condition missing")
        for name, patch, cell, x, d, i in layout:
            nut = viscosity[patch][i]
            if not math.isfinite(nut) or nut + PLAN["nu"] <= 0:
                raise ValueError("Invalid wall diffusivity")
            yield step, name, x, d, u[cell], nut


def extract(root, archive, model, domain):
    name = f"{model}_{domain}"
    path = root / name
    mesh = grid(domain)
    if (
        (path / "variant").read_text().strip() != name
        or f"Selecting RAS turbulence model {model}\n"
        not in (path / "log.simpleFoam").read_text()
    ):
        raise ValueError("Model identity mismatch")
    archive_case(path, archive, mesh, model, name, profile, variables(model))
    with (archive / f"{name}_wall.csv").open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(HEADER)
        writer.writerows(wall_rows(path, mesh))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    args = parser.parse_args()
    for case in CASES:
        extract(args.root, args.archive, *case)
