"""Verify serial solver output and archive physical probes for the Case A comparison."""

import argparse
import csv
import json
import math
import re
from bisect import bisect_left
from itertools import product
from pathlib import Path
from statistics import median

from audit import group_points
from building import ARCHIVE, CASES, FIELDS, PLAN, Mesh, observations
from drift import field, numbers
from experiment import inlet, input_hashes
from transport import MEASURED, RES, check_velocity, residuals

T = PLAN["steps"]
TIMES = (T - PLAN["write_interval"], T)
KEYS = ("U", "V", "W", "k")
POINTS = sorted(group_points(observations()))
AXIS = [(0.0, 0.0, h) for h, _, _ in MEASURED]
HEADER = ["x", "y", "z", *(f"{k}_{t}" for t in TIMES for k in KEYS)]


def bracket(axis, x):
    if not axis[0] <= x <= axis[-1]:
        raise ValueError("Probe outside interpolation range")
    i = bisect_left(axis, x)
    if abs(axis[i] - x) < 1e-13:
        return [(i, 1.0)]
    w = (x - axis[i - 1]) / (axis[i] - axis[i - 1])
    return [(i - 1, 1 - w), (i, w)]


def stencil(mesh, point):
    parts = [bracket(a, h) for a, h in zip(mesh.centres, point, strict=True)]
    result = []
    for p in product(*parts):
        ids, weights = zip(*p, strict=True)
        if ids not in mesh.index:
            raise ValueError(f"Probe crosses solid at {point}")
        result.append((mesh.index[ids], math.prod(weights)))
    return result


def interpolate(weights, fields):
    return tuple(math.fsum(w * values[i] for i, w in weights) for values in fields)


def wall_stats(mesh, energy):
    """Estimate building wall units from wall-adjacent k and normal distance."""
    (a, bx, _), (ay, by, _), (h, _) = mesh.counts
    yplus = []
    for i in range(a, a + bx):
        for j in range(ay, ay + by):
            yplus.append(
                (mesh.centres[2][h] - 0.16) * math.sqrt(energy[mesh.index[i, j, h]])
            )
    for axis, (left, width, _other) in enumerate(mesh.counts[:2]):
        start, span, _ = mesh.counts[1 - axis]
        for j in (left - 1, left + width):
            d = abs(mesh.centres[axis][j]) - 0.04
            for i, z in product(range(start, start + span), range(h)):
                cell = (j, i, z) if axis == 0 else (i, j, z)
                yplus.append(d * math.sqrt(energy[mesh.index[cell]]))
    values = [v * 0.09**0.25 / 1.5e-5 for v in yplus]
    return {
        "faces": len(values),
        "min": min(values),
        "median": median(values),
        "max": max(values),
    }


def drift(mesh, kind, fields, prescription=inlet, names=FIELDS):
    """Supplementary native-level comparison on the building-aligned empty mesh."""
    x, y, z = mesh.centres
    levels = [i for i, h in enumerate(z) if 0.01 <= h <= 0.30]
    cells = list(
        product(
            (0, max(i for i, v in enumerate(x) if v < 0), len(x) - 1),
            (0, len(y) // 2, len(y) - 1),
            levels,
        )
    )
    ref = [prescription(kind, h) for h in z]
    return {
        f: max(100 * abs(col[mesh.index[p]] / ref[p[2]][j] - 1) for p in cells)
        for j, (f, col) in enumerate(zip(names, fields, strict=True))
    }


def snapshot(folder, mesh, kind, weights, prescription=inlet, names=FIELDS):
    n = len(mesh.cells)
    values = []
    prescribed = [prescription(kind, h) for h in mesh.centres[2]]
    for j, key in enumerate(names):
        txt = (folder / key).read_text()
        data = numbers(txt.split("internalField", 1)[1], n)
        if j and min(data) <= 0:
            raise ValueError(f"Nonpositive {key}")
        values.append(data)
        for actual, cell in zip(
            field(txt, "inlet", len(mesh.inlet)), mesh.inlet, strict=True
        ):
            if not math.isclose(
                actual, prescribed[mesh.cells[cell][2]][j], rel_tol=1e-8
            ):
                raise ValueError("Inlet mismatch")
        if not j:
            check_velocity(txt, n)
            rows = (
                txt.split("internalField", 1)[1]
                .split("\n(\n", 1)[1]
                .split("\n)", 1)[0]
                .splitlines()
            )
            v, w = zip(
                *(tuple(map(float, r.strip().strip("()").split()[1:])) for r in rows),
                strict=True,
            )
    u, k, e = values
    samples = [interpolate(s, (u, v, w, k)) for s in weights]
    info = {"min_k": min(k), "min_" + names[2]: min(e)}
    if mesh.domain == "building":
        info["wall_units"] = wall_stats(mesh, k)
    else:
        info["drift_pct"] = drift(mesh, kind, values, prescription, names)
    return samples, info


def extract(root, archive, case):
    level, kind, domain = case
    name = "_".join(case)
    path = root / name
    if (path / "variant").read_text().strip() != name:
        raise ValueError("Case identity mismatch")
    archive_case(path, archive, Mesh(level, domain), kind, name)


def archive_case(path, archive, mesh, kind, name, prescription=inlet, names=FIELDS):
    domain = mesh.domain
    equations = (*RES[:-1], names[2])
    log = (path / "log.simpleFoam").read_text()
    phi = (path / str(T) / "phi").read_text()
    record = {
        "case": name,
        "mesh": mesh.verify(path),
        "inputs": input_hashes(path),
        "build": re.search(r"^Build\s*:\s*(.+)$", log, re.MULTILINE)[1],
        "seconds": float((path / "seconds").read_text()),
        "bounding_messages": log.count("bounding "),
        "inflow": -sum(field(phi, "inlet", len(mesh.inlet))),
        "outflow": sum(field(phi, "outlet", len(mesh.outlet))),
        "residual_order": equations,
        "residuals": residuals(log, T, PLAN["residual_window"], equations),
    }
    points = sorted(set(POINTS).union(AXIS)) if domain == "empty" else POINTS
    weights = [stencil(mesh, p) for p in points]
    checkpoints = []
    for step in TIMES:
        vals, record[str(step)] = snapshot(
            path / str(step), mesh, kind, weights, prescription, names
        )
        checkpoints.append(vals)
    archive.mkdir(exist_ok=True, parents=True)
    (archive / (name + ".json")).write_text(
        json.dumps(record, allow_nan=False, indent=2) + "\n"
    )
    with (archive / (name + ".csv")).open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(HEADER)
        for p, a, b in zip(points, *checkpoints, strict=True):
            writer.writerow([*p, *(format(x, ".12g") for x in (*a, *b))])
    print(name, len(points), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    args = parser.parse_args()
    for case in CASES:
        extract(args.root, args.archive, case)
