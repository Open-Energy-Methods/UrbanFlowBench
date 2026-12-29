"""Reproduce the neutral-layer matrix from archived probes, walls and logs."""

import argparse
import json
import math
import re
import tempfile
from pathlib import Path

import transport as tr
from development_report import BUILD, contrast
from experiment import FIELDS, SPEC, input_hashes
from neutral import ARCHIVE, C2_EQ, RUNS, C, control, profile, setup
from neutral_wall import extract_wall, wall_summary
from stress import ARCHIVE as PRIOR
from stress_report import table

BASELINES = {"logBase": tr.ARCHIVE / "equilibrium", "stressBase": PRIOR / "stress18"}
PAIRS = [
    ("logTop", "logBase"),
    ("logSource", "logTop"),
    ("logMatched", "logSource"),
    ("stressSource", "stressBase"),
    ("stressMatched", "stressSource"),
]


def fingerprint(name):
    with tempfile.TemporaryDirectory() as work:
        path = Path(work) / name
        setup(path, name)
        return input_hashes(path)


def check_coeffs(name, coeffs):
    target = {k: C[k] for k in ("C1", "Cmu", "sigmaEps")}
    target["C2"] = C2_EQ if RUNS[name][2] else C["C2"]
    if set(coeffs) != set(target) or any(
        not math.isclose(coeffs[k], v, rel_tol=1e-10) for k, v in target.items()
    ):
        raise ValueError(f"{name} coefficient mismatch")


def extract(root, archive, name):
    case = root / name
    out = archive / name
    if input_hashes(case) != fingerprint(name):
        raise ValueError("Input fingerprint mismatch")
    log = (case / "log.simpleFoam").read_text()
    if "Selecting RAS turbulence model kEpsilon\n" not in log or not re.search(
        r"^nProcs\s*:\s*1$", log, re.MULTILINE
    ):
        raise ValueError("Expected serial kEpsilon")
    coeffs = {
        k: float(v)
        for k, v in re.findall(
            r"^\s*(C1|C2|Cmu|sigmaEps)\s+([^;]+);", log, re.MULTILINE
        )
    }
    check_coeffs(name, coeffs)
    tr.extract(case, out, name, prescribed=profile)
    path = out / "run.json"
    run = json.loads(path.read_text())
    run["coefficients"] = coeffs
    mesh = (case / "log.checkMesh").read_text()
    run["mesh"] = {
        "accepted": "Mesh OK." in mesh,
        "max_aspect_ratio": float(re.search(r"Max aspect ratio = (\S+)", mesh)[1]),
    }
    path.write_text(json.dumps(run, indent=2, allow_nan=False) + "\n")
    extract_wall(case, out, name)


def replay(name, values, run):
    old, meta = tr.read(BASELINES[name])
    if meta["input_sha256"] != run["input_sha256"]:
        raise ValueError("Baseline inputs changed")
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


def evaluate(archive, name):
    folder = archive / name
    values, run = tr.read(folder)
    if run["input_sha256"] != fingerprint(name) or run["solver_build"] != BUILD:
        raise ValueError("Unexpected inputs or solver")
    check_coeffs(name, run["coefficients"])
    if run["mesh"]["accepted"] is not True:
        raise ValueError("Failed mesh checks")
    result = tr.score(name, values, run, prescribed=profile)
    result["wall"] = wall_summary(folder, name)
    result["worst_drift_m"] = {
        key: [
            tr.BASE.x[i],
            round(-0.84 + 1.68 * (j + 0.5) / tr.BASE.ny, 14),
            tr.BASE.z[k],
        ]
        for key, (i, j, k) in result["worst_drift_indices"].items()
    }
    if name in BASELINES:
        result["replay"] = replay(name, values, run)
    plane = []
    for z, u, k in tr.MEASURED:
        sim = [tr.centre(values, z, j) for j in range(3)]
        plane.append(
            [name, z, u, k, *sim, 100 * (sim[0] / u - 1), 100 * (sim[1] / k - 1)]
        )
    result["worst_reconstruction_m"] = {
        q: max(plane, key=lambda r: abs(r[i]))[1] for q, i in (("U", 7), ("k", 8))
    }
    return result, plane


def constant_k_bound():
    """Post hoc necessary condition for a strictly constant centre profile."""
    values = [k for _, _, k in tr.MEASURED]
    low, high = min(values), max(values)
    tol = SPEC["limits"]["tunnel_pct"]["k"] / 100
    return {
        "minimum_k": low,
        "maximum_k": high,
        "required_lower": high * (1 - tol),
        "required_upper": low * (1 + tol),
        "minimax_constant": 2 * low * high / (low + high),
        "minimax_error_pct": 100 * (high - low) / (high + low),
    }


def rebuild(archive=ARCHIVE):
    cases = {}
    records = []
    for name in RUNS:
        cases[name], plane = evaluate(archive, name)
        records.extend(plane)
    report = {
        "control": control(),
        "posthoc_constant_k_bound": constant_k_bound(),
        "limits": SPEC["limits"],
        "runs": cases,
        "change_pp": {a + "-" + b: contrast(cases[a], cases[b]) for a, b in PAIRS},
        "passed_screen": [n for n, r in cases.items() if r["passed"]],
    }
    table(
        archive / "profiles.csv",
        [
            "case",
            "z_m",
            "U_obs",
            "k_obs",
            "U",
            "k",
            "epsilon",
            "U_error_pct",
            "k_error_pct",
        ],
        records,
    )
    (archive / "summary.json").write_text(
        json.dumps(report, indent=2, allow_nan=False) + "\n"
    )
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    parser.add_argument("--extract", type=Path)
    args = parser.parse_args()
    control()
    if args.extract:
        for name in RUNS:
            extract(args.extract, args.archive, name)
    print("Passing screens:", rebuild(args.archive)["passed_screen"])
