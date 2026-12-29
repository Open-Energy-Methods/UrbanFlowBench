"""Rescore archived 3D runs, or extract new evidence from serial OpenFOAM v1912."""

import argparse
import csv
import json
import math
import re
from pathlib import Path

from audit import ROOT
from drift import field, numbers
from experiment import DATA, FIELDS, NX, NY, SPEC, Z, inlet, input_hashes, linear

ARCHIVE = ROOT / "results" / "transport"
T = SPEC["iterations"]
T0 = T - SPEC["write_interval"]
RES = ("Ux", "Uy", "Uz", "p", "k", "epsilon")
LOW, HIGH = SPEC["height_range_m"]
MEASURED = [row for row in DATA if LOW <= row[0] <= HIGH]


class Grid:
    """Sampling layout shared by the v0.2 reference and v0.2.1 grid checks."""

    def __init__(self, nx, ny, z, *, inlet_x=-0.84, length=2.48):
        self.nx, self.ny, self.z = nx, ny, z
        self.n = nx * ny * len(z)
        self.x = [round(inlet_x + length * (i + 0.5) / nx, 14) for i in range(nx)]
        left = max(j for j, x in enumerate(self.x) if x < 0)
        self.xs = (0, left, nx - 1)
        self.ys = (0, ny // 2, ny - 1)
        self.levels = [i for i, h in enumerate(z) if LOW <= h <= HIGH]
        self.probes = {(x, y, i) for x in self.xs for y in self.ys for i in self.levels}
        self.plane_levels = range(self.levels[0], self.levels[-1] + 2)
        plane = {(x, ny // 2, i) for x in (left, left + 1) for i in self.plane_levels}
        self.keys = sorted(self.probes | plane)

    def centre(self, samples, z, j):
        left = self.xs[1]
        xs = self.x[left : left + 2]
        values = [
            linear(
                0.0, xs, [samples[x, self.ny // 2, i][3 + j] for x in (left, left + 1)]
            )
            for i in self.plane_levels
        ]
        return linear(z, [self.z[i] for i in self.plane_levels], values)


BASE = Grid(NX, NY, Z)
XS, YS, LEVELS, PROBES, KEYS = BASE.xs, BASE.ys, BASE.levels, BASE.probes, BASE.keys


def check_order(case, grid=BASE):
    mesh = case / "constant/polyMesh"
    points = [
        tuple(map(float, p.split()))
        for p in re.findall(
            r"^\(([^()]+)\)$", (mesh / "points").read_text(), re.MULTILINE
        )
    ]
    faces = re.findall(r"^4\(([^()]+)\)$", (mesh / "faces").read_text(), re.MULTILINE)
    cells = {x + grid.nx * (y + grid.ny * i): (x, y, i) for x, y, i in grid.keys}
    vertices = {c: set() for c in cells}
    for side in ("owner", "neighbour"):
        labels = (
            (mesh / side).read_text().split("\n(\n", 1)[1].split("\n)", 1)[0].split()
        )
        for face, owner in zip(faces, labels):
            idx = int(owner)
            if idx in cells:
                vertices[idx].update(map(int, face.split()))
    for c, (x, y, i) in cells.items():
        expected = [grid.x[x], -0.84 + 1.68 * (y + 0.5) / grid.ny, grid.z[i]]
        if len(vertices[c]) != 8:
            raise ValueError(f"Vertex count for {c}")
        coords = zip(*(points[p] for p in vertices[c]))
        if any(abs(sum(v) / 8 - e) > 1e-9 for v, e in zip(coords, expected)):
            raise ValueError(f"Unexpected cell order at {c}")


def check_velocity(text, count):
    """Check all internal vector components, including the unscored vertical one."""
    rows = (
        text.split("internalField", 1)[1]
        .split("\n(\n", 1)[1]
        .split("\n)", 1)[0]
        .splitlines()
    )
    if len(rows) != count:
        raise ValueError("Invalid velocity count")
    peak = 0.0
    for line in rows:
        u, v, w = map(float, line.strip().strip("()").split())
        if not all(map(math.isfinite, (u, v, w))):
            raise ValueError("Nonfinite velocity")
        peak = max(peak, abs(v))
    return peak


def snapshot(case, step, name, grid=BASE, prescribed=inlet):
    columns = []
    folder = case / str(step)
    for j, key in enumerate(FIELDS):
        txt = (folder / key).read_text()
        xs = numbers(txt.split("internalField", 1)[1], grid.n)
        if key == "U":
            peak_uy = check_velocity(txt, grid.n)
        elif min(xs) <= 0:
            raise ValueError(f"Nonpositive {key} at {step}")
        for n, val in enumerate(field(txt, "inlet", len(grid.z) * grid.ny)):
            if not math.isclose(
                val, prescribed(name, grid.z[n // grid.ny])[j], rel_tol=1e-8
            ):
                raise ValueError(f"Inlet mismatch at face {n} for {key}")
        columns.append(xs)
    data = {
        key: tuple(
            col[key[0] + grid.nx * (key[1] + grid.ny * key[2])] for col in columns
        )
        for key in grid.keys
    }
    return data, peak_uy


def residuals(log, steps=T, window=SPEC["last_residual_window"], equations=RES):
    blocks = re.split(r"^Time = (\d+)\s*$", log, flags=re.MULTILINE)
    if list(map(int, blocks[1::2])) != list(range(1, steps + 1)) or not re.search(
        r"^End\s*$", log, re.MULTILINE
    ):
        raise ValueError("Incomplete run")
    values = {}
    for step in range(steps - window + 1, steps + 1):
        block = blocks[step * 2]
        row = {}
        for key, val in re.findall(
            r"Solving for (\w+), Initial residual = ([^,]+)", block
        ):
            v = float(val)
            if not math.isfinite(v) or v < 0:
                raise ValueError("Invalid residual")
            row[key] = max(v, row.get(key, 0.0))
        if set(row) != set(equations):
            raise ValueError("Incomplete solver residuals")
        values[str(step)] = [row[key] for key in equations]
    return values


def extract(case, out, name, grid=BASE, prescribed=inlet):
    if (case / "variant").read_text().strip() != name:
        raise ValueError("Case identity mismatch")
    check_order(case, grid)
    mesh = (case / "log.checkMesh").read_text()
    log = (case / "log.simpleFoam").read_text()
    if "Mesh OK." not in mesh or not re.search(rf"cells:\s+{grid.n}\b", mesh):
        raise ValueError("Missing mesh acceptance")
    first, _ = snapshot(case, T0, name, grid, prescribed)
    final, uy = snapshot(case, T, name, grid, prescribed)
    phi = (case / str(T) / "phi").read_text()
    qin, qout = (
        -sum(field(phi, "inlet", len(grid.z) * grid.ny)),
        sum(field(phi, "outlet", len(grid.z) * grid.ny)),
    )
    evidence = {
        "case": name,
        "input_sha256": input_hashes(case),
        "solver_build": re.search(r"^Build\s*:\s*(.+)$", log, re.MULTILINE)[1],
        "cells": grid.n,
        "peak_abs_Uy_m_s": uy,
        "q_in": qin,
        "q_out": qout,
        "seconds": float((case / "seconds").read_text()),
        "bounding_messages": log.count("bounding "),
        "residual_order": RES,
        "residuals": residuals(log),
    }
    out.mkdir(parents=True, exist_ok=True)
    (out / "run.json").write_text(json.dumps(evidence, indent=2) + "\n")
    with (out / "samples.csv").open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(
            ["ix", "iy", "iz", *(f"{key}_{step}" for step in (T0, T) for key in FIELDS)]
        )
        for point in grid.keys:
            writer.writerow([*point, *first[point], *final[point]])


def read(folder, grid=BASE):
    with (folder / "samples.csv").open() as stream:
        reader = csv.reader(stream)
        if next(reader) != [
            "ix",
            "iy",
            "iz",
            *(f"{key}_{step}" for step in (T0, T) for key in FIELDS),
        ]:
            raise ValueError("Unexpected columns")
        samples = {}
        for row in reader:
            pos = tuple(map(int, row[:3]))
            values = tuple(map(float, row[3:]))
            if (
                pos in samples
                or len(values) != 6
                or not all(map(math.isfinite, values))
                or min(values[1], values[2], values[4], values[5]) <= 0
            ):
                raise ValueError("Bad sample")
            samples[pos] = values
    if set(samples) != set(grid.keys):
        raise ValueError("Missing or unexpected probes")
    return samples, json.loads((folder / "run.json").read_text())


def centre(samples, z, j):
    return BASE.centre(samples, z, j)


def score(name, samples, run, grid=BASE, prescribed=inlet):
    lim = SPEC["limits"]
    if (
        run["case"] != name
        or run["cells"] != grid.n
        or tuple(run["residual_order"]) != RES
    ):
        raise ValueError("Mismatched metadata")
    residual = run["residuals"]
    if set(residual) != {
        str(i) for i in range(T - SPEC["last_residual_window"] + 1, T + 1)
    }:
        raise ValueError("Residual window missing")
    if any(
        len(row) != len(RES) or any(x < 0 or not math.isfinite(x) for x in row)
        for row in residual.values()
    ):
        raise ValueError("Invalid residual record")
    maxima = {k: max(row[i] for row in residual.values()) for i, k in enumerate(RES)}
    if not all(math.isfinite(run[k]) and run[k] > 0 for k in ("q_in", "q_out")):
        raise ValueError("Invalid net flow")
    imbalance = abs(run["q_in"] - run["q_out"]) / run["q_in"]
    drift, changes, tunnel, worst = {}, {}, {}, {}
    for j, key in enumerate(FIELDS):

        def error(point, change=False, j=j):
            target = prescribed(name, grid.z[point[2]])[j]
            row = samples[point]
            return 100 * abs(row[j + 3] - (row[j] if change else target)) / target

        peak = max(sorted(grid.probes), key=error)
        drift[key] = error(peak)
        worst[key] = list(peak)
        changes[key] = max(error(pt, True) for pt in grid.probes)
        if j < 2:
            tunnel[key] = max(
                100 * abs(grid.centre(samples, r[0], j) / r[j + 1] - 1)
                for r in MEASURED
            )
    checks = {
        "residual": max(maxima.values()) <= lim["initial_residual"],
        "flux": imbalance <= lim["flux_relative"],
        "stationarity": max(changes.values()) <= lim["stationarity_pct"],
        "drift": all(v <= lim["drift_pct"][k] for k, v in drift.items()),
        "tunnel": all(v <= lim["tunnel_pct"][k] for k, v in tunnel.items()),
    }
    return {
        "residual_max": maxima,
        "flux_relative": imbalance,
        "stationarity_pct": changes,
        "drift_pct": drift,
        "worst_drift_indices": worst,
        "tunnel_pct": tunnel,
        "checks": checks,
        "passed": all(checks.values()),
    }


def select(reports):
    candidates = ("equilibrium", "measured")
    eligible = [name for name in candidates if reports[name]["passed"]]

    def distance(name):
        return sum(
            v / SPEC["limits"]["tunnel_pct"][k]
            for k, v in reports[name]["tunnel_pct"].items()
        )

    return min(eligible, key=distance, default=None)


def rebuild(folder):
    reports = {name: score(name, *read(folder / name)) for name in SPEC["cases"]}
    return {"reports": reports, "selected": select(reports)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--extract", type=Path, help="directory with the five completed cases"
    )
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    args = parser.parse_args()
    if args.extract:
        for name in SPEC["cases"]:
            extract(args.extract / name, args.archive / name, name)
    report = rebuild(args.archive)
    (args.archive / "decision.json").write_text(json.dumps(report, indent=2) + "\n")
    print("Selected:", report["selected"])
