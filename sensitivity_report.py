"""Rescore the fixed v0.2.1 matrix and evaluate the simple-shear budget proxy."""

import argparse
import csv
import json
from functools import partial
from pathlib import Path
from statistics import median

import transport as tr
from experiment import DATA, SPEC
from pilot import CMU
from sensitivity import ARCHIVE, PLAN, Case, gradient, prescription

ORDER = ("coarse", "medium", "fine", "shear3", "shear5", "smooth", "rough")
BANDS = {"floor": (0.01, 0.04), "roof": (0.14, 0.18), "all": (0.01, 0.30)}


def grid_for(cfg):
    return tr.Grid(cfg.nx, cfg.ny, cfg.z)


def reference(cfg, name, z):
    return prescription(cfg.width, z)


def extract(root, archive):
    for name in PLAN["runs"]:
        cfg = Case.from_name(name)
        tr.extract(
            root / name, archive / name, name, grid_for(cfg), partial(reference, cfg)
        )


def inputs(name, archive):
    cfg = Case.from_name(name)
    grid = grid_for(cfg)
    if name == "medium":
        samples, run = tr.read(tr.ARCHIVE / "measured", grid)
        label = "measured"
    else:
        samples, run = tr.read(archive / name, grid)
        label = name
    report = tr.score(label, samples, run, grid, partial(reference, cfg))
    return cfg, grid, samples, report


def derivative(axis, values, i):
    """Derivative of a local quadratic on a nonuniform grid, one-sided at both ends."""
    j = min(max(0, i - 1), len(axis) - 3)
    a, b, c = axis[j : j + 3]
    u, v, w = values[j : j + 3]
    left = (v - u) / (b - a)
    right = (w - v) / (c - b)
    return left + (right - left) * (2 * axis[i] - a - b) / (c - a)


def production(heights, columns):
    speeds = [row[0] for row in columns]
    rows = []
    for i, (_, k, eps) in enumerate(columns):
        shear = derivative(heights, speeds, i)
        value = CMU * k * k * shear**2 / eps
        rows.append((shear, value, eps, value / eps))
    return rows


def budget(cfg, grid, samples):
    """Use only the frozen height band, also for the three-point stencils."""
    z = [grid.z[i] for i in grid.levels]
    values = cfg.values
    series = {"inlet": [values[i] for i in grid.levels]}
    for label, x in zip(("first", "upstream", "outlet"), grid.xs, strict=True):
        series[label] = [samples[x, grid.ny // 2, i][3:] for i in grid.levels]
    summary = {}
    for station, column in series.items():
        terms = production(z, column)
        summary[station] = {}
        for band, (lo, hi) in BANDS.items():
            group = [r for h, r in zip(z, terms, strict=True) if lo <= h <= hi]
            ratios = [r[-1] for r in group]
            summary[station][band] = {
                "count": len(group),
                "median_P": median(r[1] for r in group),
                "median_epsilon": median(r[2] for r in group),
                "median_ratio": median(ratios),
                "median_abs_ratio_minus_one": median(abs(r - 1) for r in ratios),
                "max_abs_ratio_minus_one": max(abs(r - 1) for r in ratios),
            }
    return summary


def select(reports):
    eligible = [n for n in PLAN["candidates"] if reports[n]["passed"]]

    def rank(name):
        tot = sum(
            v / SPEC["limits"]["tunnel_pct"][f]
            for f, v in reports[name]["tunnel_pct"].items()
        )
        return tot, name != "shear5"

    return min(eligible, key=rank, default=None)


def changes(a, b):
    result = {}
    for j, key in enumerate(("U", "k")):
        v = [
            100 * abs(x[j] - y[j]) / m[j + 1]
            for x, y, m in zip(a, b, tr.MEASURED, strict=True)
        ]
        result[key] = {
            "max_pct": max(v),
            "at_m": tr.MEASURED[v.index(max(v))][0],
            "mean_pct": sum(v) / len(v),
        }
    return result


def compare(archive):
    report, planes, terms = {}, {}, {}
    for name in ORDER:
        cfg, g, s, report[name] = inputs(name, archive)
        planes[name] = [
            (g.centre(s, z, 0), g.centre(s, z, 1)) for z, _, _ in tr.MEASURED
        ]
        terms[name] = budget(cfg, g, s)
    medium = json.loads((tr.ARCHIVE / "decision.json").read_text())["reports"][
        "measured"
    ]
    if report["medium"] != medium:
        raise ValueError("Archived medium case rescored differently")
    return (
        {
            "reports": report,
            "selected": select(report),
            "grid_change": {
                "coarse_to_medium": changes(planes["coarse"], planes["medium"]),
                "medium_to_fine": changes(planes["medium"], planes["fine"]),
            },
        },
        planes,
        terms,
    )


def slope_table():
    out = []
    for i, (z, u, k) in enumerate(DATA):
        if not tr.LOW <= z <= tr.HIGH:
            continue

        def secant(j, u=u, z=z):
            return (DATA[j][1] - u) / (DATA[j][0] - z)

        out.append(
            [
                z,
                secant(i - 1),
                secant(i + 1),
                gradient(z, 3),
                gradient(z, 5),
                *(prescription(n, z)[2] for n in (0, 3, 5)),
            ]
        )
    return out


def write_csv(path, header, rows):
    with path.open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(header)
        for row in rows:
            writer.writerow([f"{v:.10g}" if isinstance(v, float) else v for v in row])


def rebuild(archive):
    decision, planes, terms = compare(archive)
    (archive / "decision.json").write_text(
        json.dumps(decision, indent=2, allow_nan=False) + "\n"
    )
    write_csv(
        archive / "gradients.csv",
        [
            "z_m",
            "left_per_s",
            "right_per_s",
            "fit3_per_s",
            "fit5_per_s",
            "length_eps",
            "fit3_eps",
            "fit5_eps",
        ],
        slope_table(),
    )
    write_csv(
        archive / "plane.csv",
        [
            "z_m",
            "tunnel_U",
            "tunnel_k",
            *(f"{n}_{f}" for n in ORDER for f in ("U", "k")),
        ],
        [
            [*m, *(x for n in ORDER for x in planes[n][i])]
            for i, m in enumerate(tr.MEASURED)
        ],
    )
    write_csv(
        archive / "production.csv",
        ["case", "station", "band", *terms["medium"]["inlet"]["all"]],
        [
            [name, station, band, *vals.values()]
            for name, locations in terms.items()
            for station, ranges in locations.items()
            for band, vals in ranges.items()
        ],
    )
    return decision


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--extract", type=Path)
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    args = parser.parse_args()
    if args.extract:
        extract(args.extract, args.archive)
    result = rebuild(args.archive)
    print("Selected:", result["selected"])
