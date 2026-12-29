"""Score v0.3.6 runs on the original gates and compare equal travel distances."""

import argparse
import json
import math
import re
import tempfile
from bisect import bisect_left
from pathlib import Path

import transport as tr
from development import ARCHIVE, INLET, PLAN, RUNS, grid_for, profile, setup
from experiment import FIELDS, SPEC, input_hashes, linear
from stress import ARCHIVE as PRIOR
from stress_report import table

STATIONS = PLAN["stations_m"]
BUILD = "OPENFOAM=1912 patch=200626"


def pair(grid, x):
    right = bisect_left(grid.x, x)
    if not 0 < right < grid.nx or not grid.x[right - 1] < x < grid.x[right]:
        raise ValueError("Station must be bracketed by native centres")
    return right - 1, right


def layout(name):
    """Expand the archive only. Keep the 423 historical gate probes unchanged."""
    grid = grid_for(name)
    extra = {
        (i, grid.ny // 2, k)
        for x in STATIONS
        for i in pair(grid, x)
        for k in grid.plane_levels
    }
    grid.keys = sorted(set(grid.keys) | extra)
    return grid


def fingerprint(name):
    with tempfile.TemporaryDirectory() as work:
        path = Path(work) / name
        setup(path, name)
        return input_hashes(path)


def extract(root, archive, name):
    case = root / name
    grid = layout(name)
    if input_hashes(case) != fingerprint(name):
        raise ValueError(f"{name} inputs differ from frozen settings")
    boundary = (case / "constant/polyMesh/boundary").read_text()
    top = RUNS[name][1]
    if not re.search(rf"\btop\s*\{{\s*type\s+{top};", boundary):
        raise ValueError("Unexpected top mesh patch")
    log = (case / "log.simpleFoam").read_text()
    if "Selecting RAS turbulence model kEpsilon\n" not in log or not re.search(
        r"^nProcs\s*:\s*1$", log, re.MULTILINE
    ):
        raise ValueError("Expected serial kEpsilon")
    out = archive / name
    tr.extract(case, out, name, grid, profile)
    path = out / "run.json"
    run = json.loads(path.read_text())
    mesh = (case / "log.checkMesh").read_text()
    run["mesh"] = {
        "top": top,
        "accepted": "Mesh OK." in mesh,
        "max_aspect_ratio": float(re.search(r"Max aspect ratio = (\S+)", mesh)[1]),
    }
    path.write_text(json.dumps(run, indent=2, allow_nan=False) + "\n")


def sample(grid, values, x, z, j):
    columns = pair(grid, x)
    axis = [grid.x[i] for i in columns]
    data = [
        linear(x, axis, [values[i, grid.ny // 2, k][3 + j] for i in columns])
        for k in grid.plane_levels
    ]
    return linear(z, [grid.z[k] for k in grid.plane_levels], data)


def profiles(grid, values):
    return {
        (x, z): tuple(sample(grid, values, x, z, j) for j in range(3))
        for x in STATIONS
        for z, _, _ in tr.MEASURED
    }


def replay(values, run):
    old, meta = tr.read(PRIOR / INLET)
    if meta["input_sha256"] != run["input_sha256"]:
        raise ValueError("Reference inputs changed")
    return {
        "same_inputs": True,
        "overlapping_cells": len(old),
        "max_abs_delta": {
            q: max(abs(values[p][j + s] - old[p][j + s]) for p in old for s in (0, 3))
            for j, q in enumerate(FIELDS)
        },
        "same_residuals": run["residuals"] == meta["residuals"],
        "same_fluxes": all(run[k] == meta[k] for k in ("q_in", "q_out")),
    }


def evaluate(name, archive):
    grid = layout(name)
    values, run = tr.read(archive / name, grid)
    if run["input_sha256"] != fingerprint(name) or run["solver_build"] != BUILD:
        raise ValueError("Unexpected inputs or solver")
    mesh = run["mesh"]
    if (
        mesh["accepted"] is not True
        or mesh["top"] != RUNS[name][1]
        or not math.isfinite(mesh["max_aspect_ratio"])
        or mesh["max_aspect_ratio"] < 1
    ):
        raise ValueError("Invalid mesh report")
    if min(v for row in values.values() for v in row) <= 0:
        raise ValueError("Expected positive empty-domain fields")
    result = tr.score(name, values, run, grid, profile)
    result["worst_drift_m"] = {
        key: [grid.x[i], round(-0.84 + 1.68 * (j + 0.5) / grid.ny, 14), grid.z[k]]
        for key, (i, j, k) in result["worst_drift_indices"].items()
    }
    plane = profiles(grid, values)
    for j, key in enumerate(FIELDS[:2]):
        errors = {z: 100 * (plane[0, z][j] / row[j] - 1) for z, *row in tr.MEASURED}
        worst = max(errors, key=lambda z: abs(errors[z]))
        if not math.isclose(
            abs(errors[worst]), result["tunnel_pct"][key], abs_tol=1e-10
        ):
            raise ValueError("Profile mismatch")
        result.setdefault("worst_reconstruction_m", {})[key] = worst
    if name == PLAN["reference"]:
        result["replay"] = replay(values, run)
    return result, plane


def contrast(a, b):
    return {
        metric: {q: v - b[metric][q] for q, v in a[metric].items()}
        for metric in ("drift_pct", "tunnel_pct")
    }


def differences(plane, baseline, x):
    result = {}
    for j, key in enumerate(FIELDS):
        change = {
            z: 100 * (plane[x, z][j] / baseline[0, z][j] - 1) for z, _, _ in tr.MEASURED
        }
        worst = max(change, key=lambda z: abs(change[z]))
        result[key] = {
            "absolute_pct": abs(change[worst]),
            "signed_pct": change[worst],
            "z_m": worst,
        }
    return result


def compare(reports, planes):
    if set(reports) != set(RUNS) or set(planes) != set(RUNS):
        raise ValueError("Incomplete matrix")
    controls = {}
    changes = {}
    for name, (distance, top) in RUNS.items():
        prefix = "sym" if top == "symmetryPlane" else "wall"
        ref = prefix + "84"
        if name != ref:
            x = round(PLAN["fixed_fetch_m"] - distance, 10)
            controls[name] = {
                "reference": ref,
                "x_m": x,
                "fixed_x": differences(planes[name], planes[ref], 0),
                "fixed_fetch": differences(planes[name], planes[ref], x),
            }
            changes[name + "-" + ref] = contrast(reports[name], reports[ref])
        if top == "wall":
            sym = name.replace("wall", "sym")
            changes[name + "-" + sym] = contrast(reports[name], reports[sym])
    return {
        "limits": SPEC["limits"],
        "runs": reports,
        "change_pp": changes,
        "distance_control": controls,
        "passed_screen": [name for name, r in reports.items() if r["passed"]],
    }


def rebuild(archive=ARCHIVE):
    reports, planes = {}, {}
    rows = []
    for name, (distance, _) in RUNS.items():
        reports[name], planes[name] = evaluate(name, archive)
        for x in STATIONS:
            for z, u, k in tr.MEASURED:
                vals = planes[name][x, z]
                errors = (
                    [100 * (vals[0] / u - 1), 100 * (vals[1] / k - 1)]
                    if x == 0
                    else ["", ""]
                )
                rows.append([name, x, round(distance + x, 8), z, *vals, *errors])
    result = compare(reports, planes)
    table(
        archive / "profiles.csv",
        [
            "case",
            "x_m",
            "distance_from_inlet_m",
            "z_m",
            "U",
            "k",
            "epsilon",
            "U_centre_error_pct",
            "k_centre_error_pct",
        ],
        rows,
    )
    (archive / "summary.json").write_text(
        json.dumps(result, indent=2, allow_nan=False) + "\n"
    )
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    parser.add_argument("--extract", type=Path)
    args = parser.parse_args()
    if args.extract:
        for name in RUNS:
            extract(args.extract, args.archive, name)
    print("Passing screens:", rebuild(args.archive)["passed_screen"])
