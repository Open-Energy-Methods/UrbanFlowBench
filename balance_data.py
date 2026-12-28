"""Recover a small, auditable interior stencil from the six saved final fields."""

import argparse
import csv
import json
import math
import re
from itertools import product
from pathlib import Path

from audit import ROOT
from drift import numbers
from experiment import input_hashes
from stress import ARCHIVE as PRIOR
from stress import RUNS
from transport import BASE, read

PLAN = json.loads((ROOT / "experiments/protocol_034.json").read_text())
ARCHIVE = ROOT / "results/balance"
C = PLAN["coefficients"]
NU = PLAN["nu"]
NX, NY = BASE.nx, BASE.ny
CORE = tuple(product(PLAN["columns"], [PLAN["iy"]], BASE.levels))
CELL_HEADER = ["ix", "iy", "iz", "U", "V", "W", "k", "epsilon", "nut"]
FACE_HEADER = ["ix", "iy", "iz", "axis", "phi"]


def shift(p, axis, side=1):
    q = list(p)
    q[axis] += side
    return tuple(q)


def index(p):
    x, y, z = p
    return x + NX * (y + NY * z)


CELLS = sorted(
    set(CORE) | {shift(p, a, s) for p, a, s in product(CORE, range(3), (-1, 1))}
)
FACES = sorted({(*shift(p, a, s), a) for p, a, s in product(CORE, range(3), (-1, 0))})


def integers(path):
    return list(
        map(int, path.read_text().split("\n(\n", 1)[1].split("\n)", 1)[0].split())
    )


def check_run(case, name):
    meta = json.loads((PRIOR / name / "run.json").read_text())
    if input_hashes(case) != meta["input_sha256"]:
        raise ValueError(f"{name} input fingerprint mismatch")
    log = (case / "log.simpleFoam").read_text()
    if (
        "Selecting RAS turbulence model kEpsilon" not in log
        or not log.rstrip().endswith("End")
    ):
        raise ValueError("Missing complete standard k-epsilon run")
    for key, v in C.items():
        match = re.search(r"^\s*" + key + r"\s+([^;]+);", log, re.MULTILINE)
        if not match or float(match[1]) != v:
            raise ValueError(f"Check {key} in {name}")
    if (
        float(
            re.search(
                r"\bnu\s+([^;]+);", (case / "constant/transportProperties").read_text()
            )[1]
        )
        != NU
    ):
        raise ValueError("Viscosity differs from plan")


def extract(root, archive, name):
    case = root / name
    check_run(case, name)
    mesh = case / "constant/polyMesh"
    owners = integers(mesh / "owner")
    adjacent = integers(mesh / "neighbour")
    folder = case / str(PLAN["step"])

    def internal(key):
        return (folder / key).read_text().split("internalField", 1)[1]

    flow = numbers(internal("phi"), len(adjacent))
    wanted = {(index(q[:3]), index(shift(q[:3], q[3]))): q for q in FACES}
    flux = {}
    for i, other in enumerate(adjacent):
        pair = owners[i], other
        if pair in wanted:
            q = wanted[pair]
            if q in flux:
                raise ValueError("Repeated internal face")
            flux[q] = flow[i]
    if set(flux) != set(FACES):
        raise ValueError("Unexpected internal connectivity or orientation")
    vectors = internal("U").split("\n(\n", 1)[1].split("\n)", 1)[0].splitlines()
    if len(vectors) != BASE.n:
        raise ValueError("Unexpected velocity size")
    fields = [numbers(internal(k), BASE.n) for k in ("k", "epsilon", "nut")]
    archive.mkdir(exist_ok=True, parents=True)
    with (archive / f"{name}_cells.csv").open("w", newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(CELL_HEADER)
        for p in CELLS:
            n = index(p)
            writer.writerow(
                [
                    *p,
                    *map(float, vectors[n].strip("() ").split()),
                    *(v[n] for v in fields),
                ]
            )
    with (archive / f"{name}_faces.csv").open("w", newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(FACE_HEADER)
        writer.writerows([*q, flux[q]] for q in FACES)
    load(archive, name)


def rows(path, header, keys):
    with path.open() as stream:
        r = csv.reader(stream)
        if next(r, None) != header:
            raise ValueError("Incorrect header")
        for key, row in zip(keys, r, strict=True):
            values = tuple(map(float, row))
            if (
                len(values) != len(header)
                or values[: len(key)] != key
                or not all(map(math.isfinite, values))
            ):
                raise ValueError(f"Invalid record in {path}")
            yield key, values[len(key) :]


def load(archive, name):
    cells = dict(rows(archive / f"{name}_cells.csv", CELL_HEADER, CELLS))
    flux = {p: q for p, (q,) in rows(archive / f"{name}_faces.csv", FACE_HEADER, FACES)}
    samples, _ = read(PRIOR / name)
    with (PRIOR / name / "centre.csv").open() as stream:
        r = csv.reader(stream)
        next(r)
        for x, z, u, w, nut in r:
            p = (int(x), PLAN["iy"], int(z))
            if p in cells and tuple(cells[p][j] for j in (0, 2, 5)) != tuple(
                map(float, (u, w, nut))
            ):
                raise ValueError("Mismatch with archived centre plane")
    for p, v in cells.items():
        if min(v[3:]) <= 0:
            raise ValueError("Non-positive turbulence field")
        if p in samples and (v[0], v[3], v[4]) != samples[p][3:]:
            raise ValueError("Mismatch with archived probes")
    return cells, flux


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    args = parser.parse_args()
    for name in RUNS:
        extract(args.root, args.archive, name)
        print(name, len(CELLS), len(FACES))
