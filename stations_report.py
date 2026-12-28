"""Reproduce the v0.3.5 station comparison from compact native samples."""

import argparse
import json
import math
from pathlib import Path

from experiment import FIELDS
from stations import ARCHIVE, PLAN, PRIOR, STATIONS, extract, load, sample
from stress import RUNS
from stress_report import table
from transport import MEASURED


def differences(triplet, observed=None):
    a, b, c = triplet
    if not all(math.isfinite(x) and x > 0 for x in triplet):
        raise ValueError("Invalid simulation values")
    mean = math.fsum(triplet) / 3
    d = {
        "upstream": a,
        "centre": b,
        "downstream": c,
        "mean": mean,
        "end_change_pct": 100 * (c - a) / b,
        "mean_shift_pct": 100 * (mean - b) / b,
        "observed": observed,
        "centre_error_pct": None,
        "mean_error_pct": None,
        "shift_pp": None,
    }
    if observed is not None:
        if not math.isfinite(observed) or observed <= 0:
            raise ValueError("Invalid approach measurement")
        d.update(
            centre_error_pct=100 * (b / observed - 1),
            mean_error_pct=100 * (mean / observed - 1),
            shift_pp=100 * (mean - b) / observed,
        )
    return d


def profiles(name, values, j):
    records = []
    for z, u, k in MEASURED:
        first = [sample(values, x, z, j) for x in STATIONS]
        last = [sample(values, x, z, j + 3) for x in STATIONS]
        changes = [100 * (v - w) / w for v, w in zip(last, first, strict=True)]
        i = max(range(3), key=lambda p: abs(changes[p]))
        records.append(
            {
                "case": name,
                "field": FIELDS[j],
                "z_m": z,
                **differences(last, (u, k, None)[j]),
                "iteration_change_pct": changes[i],
                "iteration_x_m": STATIONS[i],
            }
        )
    return records


def peak(records, key):
    r = max(records, key=lambda t: abs(t[key]))
    out = {"z_m": r["z_m"], "signed": r[key], "absolute": abs(r[key])}
    if key == "iteration_change_pct":
        out["x_m"] = r["iteration_x_m"]
    return out


def describe(records):
    out = {
        key: peak(records, key)
        for key in ("end_change_pct", "mean_shift_pct", "iteration_change_pct")
    }
    if records[0]["observed"] is not None:
        out["shift_pp"] = peak(records, "shift_pp")
        for station in ("centre", "mean"):
            key = station + "_error_pct"
            out[key] = peak(records, key)
            out[station + "_mape_pct"] = math.fsum(abs(r[key]) for r in records) / len(
                records
            )
    return out


def rebuild(archive=ARCHIVE):
    previous = json.loads((PRIOR / "decision.json").read_text())
    if previous["candidate"] != PLAN["primary"] or previous["eligible"] is not None:
        raise ValueError("Unexpected baseline decision")
    result = {
        "primary": PLAN["primary"],
        "reference_limits_pct": previous["limits"]["tunnel_pct"],
        "runs": {},
    }
    rows = []
    for name in RUNS:
        values = load(archive, name)
        run = {}
        for j, q in enumerate(FIELDS):
            levels = profiles(name, values, j)
            run[q] = describe(levels)
            if q != "epsilon" and not math.isclose(
                run[q]["centre_error_pct"]["absolute"],
                previous["runs"][name]["tunnel_pct"][q],
                rel_tol=0,
                abs_tol=1e-10,
            ):
                raise ValueError("Historical centre score changed")
            rows.extend(levels)
        result["runs"][name] = run
    table(archive / "profiles.csv", list(rows[0]), (r.values() for r in rows))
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
    rebuild(args.archive)
