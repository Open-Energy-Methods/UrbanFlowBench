"""Rescore the paired closure study, profile drift and wall sign changes."""

import argparse
import csv
import json
import math
from itertools import pairwise, product
from pathlib import Path
from statistics import mean

import building_report as base
from building_extract import AXIS, POINTS, TIMES, T
from transport import MEASURED, RES
from wake import ARCHIVE, MODELS, PLAN, grid
from wake_extract import HEADER, surfaces, variables


def traction(u, nut, d):
    effective = PLAN["nu"] + nut
    if not all(map(math.isfinite, (u, nut, d))) or d <= 0 or effective <= 0:
        raise ValueError("Invalid wall input")
    return effective * u / d


def crossing(rows):
    if not rows or any(a[0] >= b[0] for a, b in pairwise(rows)):
        raise ValueError("Need ordered wall faces")
    return {
        "first_negative": rows[0][1] < 0,
        "last_negative": rows[-1][1] < 0,
        "separation_m": [[x, y] for (x, a), (y, b) in pairwise(rows) if a > 0 > b],
        "return_m": [[x, y] for (x, a), (y, b) in pairwise(rows) if a < 0 < b],
        "zero_m": [x for x, v in rows if v == 0],
    }


def wall(archive, name, mesh):
    by_step = {str(t): {} for t in TIMES}
    with (archive / (name + "_wall.csv")).open() as stream:
        reader = csv.reader(stream)
        if next(reader) != HEADER:
            raise ValueError("Bad wall header")
        for row, (t, (key, _, _, x, d)) in zip(
            reader, product(TIMES, surfaces(mesh)), strict=True
        ):
            if row[:2] != [str(t), key] or list(map(float, row[2:4])) != [x, d]:
                raise ValueError("Wall sample does not match mesh")
            u, nut = map(float, row[4:])
            by_step[str(t)].setdefault(key, []).append((x, traction(u, nut, d)))
    return by_step


def signals(pred, empty):
    return {p: (pred[p][0], pred[p][0] - empty[p][0]) for p in POINTS}


def spread(series, points, j):
    ranges = {}
    for p in points:
        values = [data[p][j] for data in series.values()]
        ranges[p] = (max(values) - min(values)) / base.H
    return {
        "mean": mean(ranges.values()),
        "maximum": max(ranges.values()),
        "at_m": max(ranges, key=ranges.get),
    }


def previous(level):
    empty, building = [
        base.read(base.ARCHIVE, (level, "measured", domain))[0]
        for domain in ("empty", "building")
    ]
    return signals(
        {p: v[4:] for p, v in building.items()}, {p: v[4:] for p, v in empty.items()}
    )


def rebuild(archive):
    runs, pairs, series = {}, {}, {}
    meshes = {d: grid(d) for d in PLAN["domains"]}
    approaches = []
    tractions = []
    for model in MODELS:
        final = {}
        for domain, mesh in meshes.items():
            name = f"{model}_{domain}"
            samples, meta = base.read_samples(archive, name, domain, len(mesh.cells))
            equations = (*RES[:-1], variables(model)[-1])
            report = runs[name] = base.numerical(samples, meta, equations)
            report["bounding_messages"] = meta["bounding_messages"]
            final[domain] = {p: row[4:] for p, row in samples.items()}
            walls = wall(archive, name, mesh)
            for step, patches in walls.items():
                for patch, points in patches.items():
                    tractions.extend(
                        [model, domain, step, patch, x, tau] for x, tau in points
                    )
            if domain == "building":
                report["shear"] = {
                    step: {patch: crossing(rows) for patch, rows in patches.items()}
                    for step, patches in walls.items()
                }
            else:
                floor = walls[str(T)]["floor"]
                report["floor_stress"] = {
                    k: {"x_m": x, "tau_m2_s2": v}
                    for k, (x, v) in zip(
                        ("first", "centre", "last"),
                        (floor[0], min(floor, key=lambda row: abs(row[0])), floor[-1]),
                        strict=True,
                    )
                }
                report["drift_pct"] = meta[str(T)]["drift_pct"]
                report["reconstruction_pct"] = {
                    k: max(
                        100 * abs(final[domain][p][j] / r[m] - 1)
                        for p, r in zip(AXIS, MEASURED, strict=True)
                    )
                    for k, j, m in [("U", 0, 1), ("k", 3, 2)]
                }
                approaches.extend(
                    [model, *r, final[domain][p][0], final[domain][p][3]]
                    for p, r in zip(AXIS, MEASURED, strict=True)
                )
        pred, empty = final["building"], final["empty"]
        series[model] = signals(pred, empty)
        pairs[model] = {
            "both_numerical": all(
                runs[model + "_" + domain]["passed"] for domain in meshes
            ),
            "profiles": base.profiles(pred),
            "regions": {k: base.metrics(pred, v) for k, v in base.REGIONS.items()},
        }
        base.paired_csv(archive, model, empty, pred)
    base.table(
        archive / "traction.csv",
        ["model", "domain", "step", "surface", "x_m", "tau_x_m2_s2"],
        tractions,
    )
    base.table(
        archive / "approach.csv",
        ["model", "z_m", "U_obs", "k_obs", "U_empty", "k_empty"],
        approaches,
    )
    # Post hoc check on the effect of retaining numerically failed cases.
    passing = {m: data for m, data in series.items() if pairs[m]["both_numerical"]}
    result = {
        "post_hoc_passing_pairs": {
            "models": list(passing),
            "all": {
                key: spread(passing, base.REGIONS["all"], j)
                for j, key in enumerate(("occupied", "response"))
            }
            if len(passing) >= 2
            else None,
        },
        "runs": runs,
        "pairs": pairs,
        "observed": base.profiles(
            {p: (mean(r[4] for r in rows),) for p, rows in base.OBS.items()}
        ),
        "model_spread": {
            k: {
                key: spread(series, points, j)
                for j, key in enumerate(("occupied", "response"))
            }
            for k, points in base.REGIONS.items()
        },
        "refinement": {
            level: base.compare(previous(level), series["kEpsilon"])
            for level in ("medium", "fine")
        },
    }
    (archive / "summary.json").write_text(
        json.dumps(result, indent=2, allow_nan=False) + "\n"
    )
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    results = rebuild(parser.parse_args().archive)
    for case, r in results["runs"].items():
        print(case, r["checks"])
