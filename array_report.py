"""Recompute the frozen Case C proxy comparisons from compact solver evidence."""

import argparse
import csv
import json
import math
from pathlib import Path
from statistics import mean

from array_case import ARCHIVE, CASES, SPEC, ArrayMesh, profile
from array_extract import (
    HEADER,
    LEVELS,
    RES,
    STATIONS,
    TIMES,
    digest,
    extract,
    measurements,
    positions,
    verify_inputs,
)

REF = SPEC["reference_m_s"]


def read_probes(file, pts):
    result = {}
    with file.open(newline="") as stream:
        reader = csv.reader(stream)
        if next(reader) != HEADER:
            raise ValueError("Bad checkpoint header")
        for (i, p), row in zip(pts.items(), reader, strict=True):
            values = list(map(float, row[1:]))
            if (
                len(values) != 13
                or not all(map(math.isfinite, values))
                or str(i) != row[0]
                or list(p) != values[:3]
            ):
                raise ValueError("Probe identity or data mismatch")
            result[i] = (values[3:8], values[8:13])
    return result


def numerical(info, probes, spec=SPEC):
    ref = spec["reference_m_s"]
    residuals = info["residual_max"]
    if set(residuals) != set(RES) or any(
        not math.isfinite(v) or v < 0 for v in residuals.values()
    ):
        raise ValueError("Invalid residual record")
    flux = []
    positive = True
    for t in TIMES:
        a = info[str(t)]
        if not all(map(math.isfinite, a.values())) or min(a["qin"], a["qout"]) <= 0:
            raise ValueError("Bad flux record")
        positive &= min(a["min_k"], a["min_epsilon"]) > 0
        flux.append(abs(a["qin"] - a["qout"]) / a["qin"])
    samples = [pair for i, pair in probes.items() if isinstance(i, int)]
    metrics = {
        "residual": max(residuals.values()),
        "flux_error": max(flux),
        "velocity_change": max(math.dist(a[:3], b[:3]) for a, b in samples) / ref,
        "k_change": max(abs(a[3] - b[3]) for a, b in samples) / ref**2,
    }
    limits = {
        "residual": spec["max_residual"],
        "flux_error": spec["max_flux_error"],
        "velocity_change": spec["max_probe_change"],
        "k_change": spec["max_probe_change"],
    }
    failed = [key for key, v in metrics.items() if v > limits[key]]
    if not positive:
        failed.append("positivity")
    return {**metrics, "failed": failed, "passed": not failed}


def norm(state):
    return math.hypot(*state[:3])


def interval(state):
    m = norm(state)
    return m, math.sqrt(m * m + 2 * state[3])


def score(samples, ref=REF):
    errors = [m - v for v, m, _ in samples]
    mae = mean(map(abs, errors))
    return {
        "n": len(errors),
        "bias": mean(errors),
        "mae": mae,
        "mae_over_reference": mae / ref,
        "rmse": math.sqrt(mean(e * e for e in errors)),
        "below": sum(v < m for v, m, _ in samples),
        "above": sum(v > upper for v, _, upper in samples),
    }


def paired(deltas):
    return {
        "n": len(deltas),
        "measured_mean": mean(v for v, _ in deltas),
        "proxy_mean": mean(m for _, m in deltas),
        "change_mae": mean(abs(v - m) for v, m in deltas),
        "zero_change_mae": mean(abs(v) for v, _ in deltas),
        "matches": sum(v * m > 0 for v, m in deltas),
        "opposite": sum(v * m < 0 for v, m in deltas),
        "ties": sum(v == 0 or m == 0 for v, m in deltas),
    }


def save(path, header, rows):
    with path.open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(header)
        for row in rows:
            writer.writerow([f"{v:.10g}" if isinstance(v, float) else v for v in row])


def report(out=ARCHIVE):
    if REF != profile(0.02)[0]:
        raise ValueError("Wrong normalization")
    points, obs = measurements()
    meta = json.loads((out / "evidence.json").read_text())
    if meta.keys() != CASES.keys():
        raise ValueError("Incomplete run matrix")
    checks = {}
    comparison = {}
    scores = {}
    pairs = {}
    drift = []
    fields = []
    changes = []
    for name, args in CASES.items():
        mesh = ArrayMesh(*args)
        info = meta[name]
        file = out / f"{name}.csv"
        if (
            digest(file) != info["sample_sha256"]
            or verify_inputs(mesh) != info["inputs"]
            or len(mesh.cells) != info["mesh"]["cells"]
        ):
            raise ValueError(f"Cannot verify {name}")
        probes = read_probes(file, positions(name, points))
        checks[name] = numerical(info, probes)
        layout, theta = args
        if layout == "empty":
            for s in STATIONS:
                for z in LEVELS:
                    state = probes[f"s{s}_{z}"][1]
                    actual = (norm(state), state[3], state[4])
                    target = profile(z)
                    drift.append(
                        [
                            theta,
                            s,
                            z,
                            *actual,
                            *target,
                            *(a / b - 1 for a, b in zip(actual, target, strict=True)),
                        ]
                    )
            continue
        samples = {i: (obs[name][i], *interval(probes[i][1])) for i in points}
        comparison[name] = samples
        scores[name] = score(samples.values())
        for i, (vs, m, upper) in samples.items():
            fields.append(
                [
                    name,
                    i,
                    *points[i][:2],
                    vs,
                    m,
                    upper,
                    m - vs,
                    int(checks[name]["passed"]),
                ]
            )
    for name, samples in comparison.items():
        layout, theta = CASES[name]
        if layout == "0D":
            continue
        baseline = f"0D_{theta}"
        deltas = []
        for i, (v, m, _) in samples.items():
            v0, m0, _ = comparison[baseline][i]
            deltas.append((v - v0, m - m0))
            changes.append(
                [
                    name,
                    i,
                    *points[i][:2],
                    v - v0,
                    m - m0,
                    int(checks[name]["passed"] and checks[baseline]["passed"]),
                ]
            )
        pairs[name] = paired(deltas)
    summary = {
        "numerical": checks,
        "scores": scores,
        "paired": pairs,
        "pooled": score(
            [row for sample in comparison.values() for row in sample.values()]
        ),
        "drift_max_absolute_fraction": {
            str(t): [max(abs(r[j]) for r in drift if r[0] == t) for j in (-3, -2, -1)]
            for t in SPEC["angles_deg"]
        },
    }
    save(
        out / "drift.csv",
        [
            "angle_deg",
            "station_m",
            "z_m",
            "M",
            "k",
            "epsilon",
            "U_in",
            "k_in",
            "epsilon_in",
            "dU_rel",
            "dk_rel",
            "depsilon_rel",
        ],
        drift,
    )
    save(
        out / "comparison.csv",
        ["case", "id", "x_m", "y_m", "Vs", "M", "rms_upper", "M_minus_Vs", "run_pass"],
        fields,
    )
    save(
        out / "changes.csv",
        ["case", "id", "x_m", "y_m", "delta_Vs", "delta_M", "pair_pass"],
        changes,
    )
    (out / "summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True, allow_nan=False) + "\n"
    )
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--extract", type=Path)
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    args = parser.parse_args()
    if args.extract:
        if args.archive.resolve() == ARCHIVE.resolve():
            parser.error("Choose a separate --archive for new solves")
        extract(args.extract, args.archive)
    print(json.dumps(report(args.archive)["pooled"], indent=2))
