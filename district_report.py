"""Reproduce the two Case D instrument comparisons and empty-domain diagnostics."""

import argparse
import json
import math
from pathlib import Path
from statistics import mean

from array_extract import digest, extract_matrix, verify_inputs
from array_report import interval, norm, numerical, read_probes, save, score
from district import (
    AF,
    ARCHIVE,
    AUDIT,
    BOXES,
    CASES,
    SPEC,
    DistrictMesh,
    direction,
    profile,
)
from inventory import rows

REF = SPEC["reference_m_s"]
LEVELS = [z for z, _, _ in AF if 0.005 <= z <= 0.4]
STATIONS = (-1.0, 0.0, 1.0)


def instruments():
    pts = {}
    wire = {}
    therm = {t: {} for t in SPEC["angles_deg"]}
    for i, x, y, z, *r in rows("RS-S_caseD.csv"):
        if not i.is_integer() or i in pts or z != 0.005 or r.count(None) not in (0, 8):
            raise ValueError("Bad split-fibre row")
        pts[int(i)] = (x, y, z)
        if r[0] is not None:
            if min(r[3:]) < 0:
                raise ValueError("Negative speed or variance")
            wire[int(i)] = r
    if set(pts) != set(range(1, 79)) or len(set(pts.values())) != 78 or len(wire) != 33:
        raise ValueError("Split-fibre coverage changed")
    seen = set()
    for i, t, x, y, z, v in rows("RS-T_caseD.csv"):
        if (i, t) in seen or pts.get(i) != (x, y, z) or t not in therm:
            raise ValueError("Unmatched thermistor coordinate")
        seen.add((i, t))
        if v is not None:
            if v < 0:
                raise ValueError("Negative scalar speed")
            therm[t][int(i)] = v
    if (
        len(seen) != 234
        or any(len(d) != 66 for d in therm.values())
        or not wire.keys() <= therm[0].keys()
    ):
        raise ValueError("Incomplete instrument coverage")
    return pts, wire, therm


def positions(name, points):
    layout, theta = CASES[name]
    result = points.copy()
    if layout == "empty":
        dx, dy = direction(theta)
        for s in STATIONS:
            for z in LEVELS:
                result[f"s{s}_{z}"] = (s * dx, s * dy, z)
    return result


def mirror_count(points, obs):
    index = {points[i]: v for i, v in obs.items()}
    return sum(y > 0 and index.get((x, -y, z)) == v for (x, y, z), v in index.items())


def metrics(pairs):
    errors = [m - v for v, m in pairs]
    mae = mean(map(abs, errors))
    return {
        "bias": mean(errors),
        "mae": mae,
        "rmse": math.sqrt(mean(e * e for e in errors)),
    }


def compare_wire(points, wire, therm, prediction):
    quantities = {k: [] for k in ("U", "V", "W", "M", "k")}
    matches = ties = below = above = 0
    table = []
    for i, r in wire.items():
        obs = (*r[:3], norm(r), r[7])
        pred = prediction[i]
        sim = (*pred[:3], norm(pred), pred[3])
        for pairs, v, m in zip(quantities.values(), obs, sim, strict=True):
            pairs.append((v, m))
        matches += obs[0] * pred[0] > 0
        ties += obs[0] * pred[0] == 0
        lower, upper = interval((*r[:3], r[7]))
        below += therm[i] < lower
        above += therm[i] > upper
        table.append([i, *points[i][:2], *obs, *sim, therm[i], upper])
    results = {key: metrics(pairs) for key, pairs in quantities.items()}
    for key in ("U", "V", "W", "M"):
        results[key]["mae_over_reference"] = results[key]["mae"] / REF
    results["sign_U"] = {
        "same": matches,
        "opposite": len(wire) - matches - ties,
        "ties": ties,
    }
    common = {
        "n": len(wire),
        "mean_wire_M": mean(r[0] for r in quantities["M"]),
        "mean_model_M": mean(r[1] for r in quantities["M"]),
        "mean_thermistor": mean(therm[i] for i in wire),
        "below_wire_M": below,
        "above_wire_rms": above,
        "max_wire_speed_identity_error": max(
            abs(r[3] - norm(r)) for r in wire.values()
        ),
        "max_wire_k_identity_error": max(
            abs(r[7] - sum(v * v for v in r[4:7]) / 2) for r in wire.values()
        ),
    }
    return results, common, table


def report(out=ARCHIVE):
    pts, wire, therm = instruments()
    meta = json.loads((out / "evidence.json").read_text())
    if meta.keys() != CASES.keys() or REF != profile(0.005)[0]:
        raise ValueError("Wrong run matrix or reference")
    info = {
        "geometry": AUDIT,
        "checks": {},
        "empty_max_abs_relative": {},
        "thermistor": {},
        "exact_mirror_pairs_0": mirror_count(pts, therm[0]),
    }
    drift = []
    fields = []
    for name, args in CASES.items():
        layout, t = args
        mesh = DistrictMesh(*args)
        record = meta[name]
        file = out / f"{name}.csv"
        if (
            digest(file) != record["sample_sha256"]
            or verify_inputs(mesh) != record["inputs"]
            or record["mesh"]["cells"] != len(mesh.cells)
            or abs(record["mesh"]["volume"] - mesh.volume()) > 1e-7
        ):
            raise ValueError(f"Cannot verify {name}")
        probes = read_probes(file, positions(name, pts))
        checks = numerical(record, probes, SPEC)
        info["checks"][name] = checks
        final = {i: r[1] for i, r in probes.items()}
        if layout == "empty":
            relative = []
            for s in STATIONS:
                for z in LEVELS:
                    state = final[f"s{s}_{z}"]
                    actual = (norm(state), state[3], state[4])
                    target = profile(z)
                    changes = [a / b - 1 for a, b in zip(actual, target, strict=True)]
                    relative.append(changes)
                    drift.append([t, s, z, *actual, *target, *changes])
            info["empty_max_abs_relative"][str(t)] = {
                key: max(map(abs, col))
                for key, col in zip(
                    ("speed", "k", "epsilon"), zip(*relative, strict=True), strict=True
                )
            }
            continue
        samples = []
        for i, v in therm[t].items():
            m, upper = interval(final[i])
            samples.append((v, m, upper))
            fields.append(
                [t, i, *pts[i][:2], v, m, upper, m - v, int(checks["passed"])]
            )
        info["thermistor"][str(t)] = {
            **score(samples, REF),
            "uniform_mae": mean(abs(v - REF) for v in therm[t].values()),
        }
        if t == 0:
            info["wire"], info["common"], table = compare_wire(
                pts, wire, therm[0], final
            )
            save(
                out / "wire.csv",
                [
                    "id",
                    "x_m",
                    "y_m",
                    "U",
                    "V",
                    "W",
                    "M",
                    "k",
                    "U_cfd",
                    "V_cfd",
                    "W_cfd",
                    "M_cfd",
                    "k_cfd",
                    "thermistor",
                    "wire_rms_upper",
                ],
                table,
            )
    save(
        out / "thermistor.csv",
        [
            "angle_deg",
            "id",
            "x_m",
            "y_m",
            "Vs",
            "M",
            "rms_upper",
            "M_minus_Vs",
            "run_pass",
        ],
        fields,
    )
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
        out / "buildings.csv",
        ["xmin_m", "xmax_m", "ymin_m", "ymax_m", "height_m"],
        BOXES,
    )
    (out / "summary.json").write_text(
        json.dumps(info, indent=2, sort_keys=True, allow_nan=False) + "\n"
    )
    return info


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--extract", type=Path)
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    args = parser.parse_args()
    if args.extract:
        if args.archive.resolve() == ARCHIVE.resolve():
            parser.error("Choose a separate --archive for new solves")
        extract_matrix(
            args.extract, args.archive, instruments()[0], CASES, DistrictMesh, positions
        )
    print(json.dumps(report(args.archive), indent=2))
