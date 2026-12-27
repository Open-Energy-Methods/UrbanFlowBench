"""Rescore archived 3D runs, or extract new evidence from serial OpenFOAM v1912."""

import argparse
import csv
import json
import math
import re
from pathlib import Path

from audit import ROOT
from drift import field, numbers
from experiment import DATA, FIELDS, NX, NY, NZ, SPEC, N, Z, inlet, input_hashes, linear

ARCHIVE = ROOT / "results" / "transport"
T = SPEC["iterations"]
T0 = T - SPEC["write_interval"]
RES = ("Ux", "Uy", "Uz", "p", "k", "epsilon")
# x intervals start at -0.84 and have length 0.04 m.
XS, YS = (0, 20, NX - 1), (0, NY // 2, NY - 1)
LOW, HIGH = SPEC["height_range_m"]
LEVELS = [i for i, z in enumerate(Z) if LOW <= z <= HIGH]
MEASURED = [row for row in DATA if LOW <= row[0] <= HIGH]
# The two extra profiles bracket x=0 at y=0 for height interpolation.
PROBES = {(x, y, i) for x in XS for y in YS for i in LEVELS}
PLANE = {(x, NY // 2, i) for x in (20, 21) for i in range(LEVELS[0], LEVELS[-1] + 2)}
KEYS = sorted(PROBES | PLANE)


def check_order(case):
    """Check that the sampled cells own the expected vertices, from mesh connectivity."""
    mesh = case / "constant/polyMesh"
    points = [
        tuple(map(float, p.split()))
        for p in re.findall(
            r"^\(([^()]+)\)$", (mesh / "points").read_text(), re.MULTILINE
        )
    ]
    faces = re.findall(r"^4\(([^()]+)\)$", (mesh / "faces").read_text(), re.MULTILINE)
    cells = {x + NX * (y + NY * i): (x, y, i) for x, y, i in KEYS}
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
        expected = [-0.84 + 0.04 * (x + 0.5), -0.84 + 1.68 * (y + 0.5) / NY, Z[i]]
        if len(vertices[c]) != 8:
            raise ValueError(f"Vertex count for {c}")
        coords = zip(*(points[p] for p in vertices[c]))
        if any(abs(sum(v) / 8 - e) > 1e-9 for v, e in zip(coords, expected)):
            raise ValueError(f"Unexpected cell order at {c}")


def snapshot(case, step, name):
    columns = []
    folder = case / str(step)
    for j, key in enumerate(FIELDS):
        txt = (folder / key).read_text()
        xs = numbers(txt.split("internalField", 1)[1], N)
        if key != "U" and min(xs) <= 0:
            raise ValueError(f"Nonpositive {key} at {step}")
        for n, val in enumerate(field(txt, "inlet", NZ * NY)):
            if not math.isclose(val, inlet(name, Z[n // NY])[j], rel_tol=1e-8):
                raise ValueError(f"Inlet mismatch at face {n} for {key}")
        columns.append(xs)
    v = [
        float(line.split()[1])
        for line in (folder / "U")
        .read_text()
        .split("internalField", 1)[1]
        .split("\n(\n", 1)[1]
        .split("\n)", 1)[0]
        .splitlines()
    ]
    if len(v) != N or not all(map(math.isfinite, v)):
        raise ValueError("Invalid spanwise component")
    data = {
        key: tuple(col[key[0] + NX * (key[1] + NY * key[2])] for col in columns)
        for key in KEYS
    }
    return data, max(map(abs, v))


def residuals(log):
    blocks = re.split(r"^Time = (\d+)\s*$", log, flags=re.MULTILINE)
    if list(map(int, blocks[1::2])) != list(range(1, T + 1)) or not re.search(
        r"^End\s*$", log, re.MULTILINE
    ):
        raise ValueError("Incomplete run")
    values = {}
    for step in range(T - SPEC["last_residual_window"] + 1, T + 1):
        block = blocks[step * 2]
        row = {}
        for key, val in re.findall(
            r"Solving for (\w+), Initial residual = ([^,]+)", block
        ):
            v = float(val)
            if not math.isfinite(v) or v < 0:
                raise ValueError("Invalid residual")
            row[key] = max(v, row.get(key, 0.0))
        if set(row) != set(RES):
            raise ValueError("Incomplete solver residuals")
        values[str(step)] = [row[key] for key in RES]
    return values


def extract(case, out, name):
    if (case / "variant").read_text().strip() != name:
        raise ValueError("Case identity mismatch")
    check_order(case)
    mesh = (case / "log.checkMesh").read_text()
    log = (case / "log.simpleFoam").read_text()
    if "Mesh OK." not in mesh or not re.search(rf"cells:\s+{N}\b", mesh):
        raise ValueError("Missing mesh acceptance")
    first, _ = snapshot(case, T0, name)
    final, uy = snapshot(case, T, name)
    phi = (case / str(T) / "phi").read_text()
    qin, qout = -sum(field(phi, "inlet", NZ * NY)), sum(field(phi, "outlet", NZ * NY))
    evidence = {
        "case": name,
        "input_sha256": input_hashes(case),
        "solver_build": re.search(r"^Build\s*:\s*(.+)$", log, re.MULTILINE)[1],
        "cells": N,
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
        for point in KEYS:
            writer.writerow([*point, *first[point], *final[point]])


def read(folder):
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
    if set(samples) != set(KEYS):
        raise ValueError("Missing or unexpected probes")
    return samples, json.loads((folder / "run.json").read_text())


def centre(samples, z, j):
    levels = range(LEVELS[0], LEVELS[-1] + 2)
    values = [
        (samples[20, NY // 2, i][3 + j] + samples[21, NY // 2, i][3 + j]) / 2
        for i in levels
    ]
    return linear(z, [Z[i] for i in levels], values)


def score(name, samples, run):
    lim = SPEC["limits"]
    if run["case"] != name or run["cells"] != N or tuple(run["residual_order"]) != RES:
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
            target = inlet(name, Z[point[2]])[j]
            row = samples[point]
            return 100 * abs(row[j + 3] - (row[j] if change else target)) / target

        peak = max(sorted(PROBES), key=error)
        drift[key] = error(peak)
        worst[key] = list(peak)
        changes[key] = max(error(pt, True) for pt in PROBES)
        if j < 2:
            tunnel[key] = max(
                100 * abs(centre(samples, r[0], j) / r[j + 1] - 1) for r in MEASURED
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
