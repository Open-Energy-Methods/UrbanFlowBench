"""Rescore archived paired Case A samples. No solver or external Python packages needed."""

import argparse
import csv
import json
import math
from itertools import pairwise, product
from pathlib import Path
from statistics import mean

from audit import group_points
from building import ARCHIVE, CASES, PLAN, Mesh, observations
from building_extract import AXIS, HEADER, KEYS, POINTS, TIMES, T
from transport import MEASURED, RES

H = PLAN["U_H"]
SCALE = (H, H, H, H**2)
ROWS = observations()
OBS = group_points(ROWS)
REGIONS = {
    "all": POINTS,
    "pedestrian": [p for p in POINTS if p[2] == 0.01],
    "wake": [p for p in POINTS if p[0] > 0.04 and abs(p[1]) <= 0.04 and p[2] <= 0.16],
    "side": [
        p for p in POINTS if abs(p[0]) <= 0.04 and abs(p[1]) > 0.04 and p[2] <= 0.16
    ],
    "roof": [p for p in POINTS if abs(p[0]) <= 0.04 and p[1] == 0 and p[2] > 0.16],
}


def measured(row):
    return (*row[4:7], row[-1])


def read(archive, case):
    name = "_".join(case)
    return read_samples(archive, name, case[2], len(Mesh(case[0], case[2]).cells))


def read_samples(archive, name, domain, n):
    meta = json.loads((archive / (name + ".json")).read_text())
    points = POINTS + (AXIS if domain == "empty" else [])
    samples = {}
    with (archive / (name + ".csv")).open() as stream:
        r = csv.reader(stream)
        if next(r) != HEADER:
            raise ValueError("Invalid sample columns")
        for row in r:
            values = tuple(map(float, row))
            p = values[:3]
            if (
                len(values) != 11
                or not all(map(math.isfinite, values))
                or min(values[6], values[10]) <= 0
                or p in samples
            ):
                raise ValueError("Invalid checkpoint sample")
            samples[p] = values[3:]
    if (
        set(samples) != set(points)
        or meta["case"] != name
        or meta["mesh"]["cells"] != n
    ):
        raise ValueError("Incorrect archive coverage or identity")
    return samples, meta


def numerical(samples, meta, equations=RES):
    window = meta["residuals"]
    if (
        set(window) != {str(i) for i in range(T - PLAN["residual_window"] + 1, T + 1)}
        or tuple(meta["residual_order"]) != equations
    ):
        raise ValueError("Incomplete residual window")
    if any(
        len(r) != len(equations) or any(x < 0 or not math.isfinite(x) for x in r)
        for r in window.values()
    ):
        raise ValueError("Invalid residual")
    if not all(
        math.isfinite(v) and v > 0
        for v in (
            meta["inflow"],
            meta["outflow"],
            *(
                meta[str(t)][k]
                for t in TIMES
                for k in ("min_k", "min_" + equations[-1])
            ),
        )
    ):
        raise ValueError("Invalid flow or turbulence")
    residual = {
        key: max(row[j] for row in window.values()) for j, key in enumerate(equations)
    }
    flux = abs(meta["outflow"] / meta["inflow"] - 1)
    change = {
        key: max(abs(samples[p][j + 4] - samples[p][j]) / SCALE[j] for p in POINTS)
        for j, key in enumerate(KEYS)
    }
    checks = {
        "residual": max(residual.values()) <= PLAN["residual_limit"],
        "flux": flux <= PLAN["flux_limit"],
        "checkpoint": max(change.values()) <= PLAN["checkpoint_limit"],
    }
    return {
        "residual": residual,
        "flux": flux,
        "checkpoint": change,
        "checks": checks,
        "passed": all(checks.values()),
    }


def stats(errors):
    """Average loss within each coordinate first, even for opposite-signed repeats."""
    flat = [e for group in errors for e in group]
    return {
        "mae": mean(mean(map(abs, g)) for g in errors),
        "row_mae": mean(map(abs, flat)),
        "bias": mean(mean(g) for g in errors),
        "rmse": math.sqrt(mean(mean(e * e for e in g) for g in errors)),
        "max_abs": max(map(abs, flat)),
    }


def metrics(pred, points):
    output = {"locations": len(points), "rows": sum(len(OBS[p]) for p in points)}
    for j, key in enumerate(KEYS):
        errors = [
            [(pred[p][j] - measured(row)[j]) / SCALE[j] for row in OBS[p]]
            for p in points
        ]
        output[key] = stats(errors)
    observed = {p for p in points if mean(r[4] for r in OBS[p]) < 0}
    predicted = {p for p in points if pred[p][0] < 0}
    output.update(
        measured_negative=len(observed),
        predicted_negative=len(predicted),
        missed=len(observed - predicted),
        extra=len(predicted - observed),
    )
    return output


def reversal(profile):
    """Use consecutive stations only. Never extrapolate beyond observations."""
    return [[x0, x1] for (x0, u0), (x1, u1) in pairwise(profile) if u0 < 0 < u1]


def profiles(pred):
    output = {}
    for label, z in [("wake", 0.01), ("roof", 0.17)]:
        points = [
            p
            for p in POINTS
            if p[1] == 0
            and p[2] == z
            and (p[0] > 0.04 if label == "wake" else abs(p[0]) <= 0.04)
        ]
        series = [(p[0], pred[p][0]) for p in points]
        output[label] = {"x_m_U_m_s": series, "returns_m": reversal(series)}
    return output


def compare(a, b):
    def changes(points, j):
        diff = {p: abs(b[p][j] - a[p][j]) / H for p in points}
        return {
            "mean": mean(diff.values()),
            "maximum": max(diff.values()),
            "at_m": max(diff, key=diff.get),
            "rms": math.sqrt(mean(d * d for d in diff.values())),
        }

    return {
        r: {k: changes(points, j) for j, k in enumerate(("occupied", "response"))}
        for r, points in REGIONS.items()
    }


def table(file, columns, rows):
    with file.open("w", newline="") as stream:
        w = csv.writer(stream, lineterminator="\n")
        w.writerow(columns)
        for row in rows:
            w.writerow([f"{x:.12g}" if isinstance(x, float) else x for x in row])


def paired_csv(archive, label, empty, pred):
    rows = []
    for r in ROWS:
        p = r[1:4]
        values = [int(r[0]), *p]
        for m, e, b in zip(measured(r), empty[p], pred[p], strict=True):
            values.extend((m, e, b, b - e, b - m))
        rows.append(values)
    table(
        archive / (label + "_paired.csv"),
        [
            "ID",
            "x",
            "y",
            "z",
            *(
                f"{k}_{v}"
                for k in KEYS
                for v in ("obs", "empty", "building", "response", "error")
            ),
        ],
        rows,
    )


def rebuild(archive):
    runs, fields, pairs, signals = {}, {}, {}, {}
    obs = {p: (mean(r[4] for r in rows),) for p, rows in OBS.items()}
    approaches = []
    for case in CASES:
        grid, kind, domain = case
        name = "_".join(case)
        samples, meta = read(archive, case)
        report = runs[name] = numerical(samples, meta)
        final = fields[case] = {p: row[4:] for p, row in samples.items()}
        if domain == "empty":
            report["reconstruction_pct"] = {
                k: max(
                    100 * abs(final[p][j] / r[m] - 1)
                    for p, r in zip(AXIS, MEASURED, strict=True)
                )
                for k, j, m in [("U", 0, 1), ("k", 3, 2)]
            }
            report["drift_pct"] = meta[str(T)]["drift_pct"]
            approaches.extend(
                [grid, kind, *row, final[p][0], final[p][3]]
                for p, row in zip(AXIS, MEASURED, strict=True)
            )
    for grid, kind in product(PLAN["grids"], PLAN["inlets"]):
        label = f"{grid}_{kind}"
        empty = fields[grid, kind, "empty"]
        pred = fields[grid, kind, "building"]
        pairs[label] = {
            "both_numerical": all(
                runs[label + "_" + d]["passed"] for d in PLAN["domains"]
            ),
            "profiles": profiles(pred),
            "regions": {k: metrics(pred, v) for k, v in REGIONS.items()},
        }
        signals[label] = {p: (pred[p][0], pred[p][0] - empty[p][0]) for p in POINTS}
        paired_csv(archive, label, empty, pred)
    table(
        archive / "approach.csv",
        ["grid", "inlet", "z", "U_obs", "k_obs", "U_empty", "k_empty"],
        approaches,
    )
    contrasts = [
        (f"{a}_{k}", f"{b}_{k}")
        for a, b in pairwise(PLAN["grids"])
        for k in PLAN["inlets"]
    ]
    contrasts.extend((f"{g}_measured", f"{g}_equilibrium") for g in PLAN["grids"])
    result = {
        "runs": runs,
        "observed": profiles(obs),
        "pairs": pairs,
        "changes": {
            a + "_vs_" + b: compare(signals[a], signals[b]) for a, b in contrasts
        },
    }
    (archive / "summary.json").write_text(
        json.dumps(result, indent=2, allow_nan=False) + "\n"
    )
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    result = rebuild(parser.parse_args().archive)
    for name, pair in result["pairs"].items():
        print(
            name,
            "both numerical checks passed:",
            pair["both_numerical"],
            "U MAE / U_H:",
            round(pair["regions"]["all"]["U"]["mae"], 5),
        )
