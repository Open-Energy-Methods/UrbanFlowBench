"""Retrospective checks on signed velocity errors and paired comparisons."""

import csv
import json
from collections import defaultdict
from itertools import combinations, pairwise, product
from math import fsum, isclose, isfinite
from statistics import mean

from array_extract import digest
from audit import ROOT
from building_report import REGIONS, H

SPEC = json.loads((ROOT / "experiments/protocol_08.json").read_text())
ARCHIVE = ROOT / "results/uncertainty"


def read_inputs(root=ROOT):
    data = {}
    for path, expected in SPEC["inputs_sha256"].items():
        file = root / path
        if digest(file) != expected:
            raise ValueError(f"Archive changed since v0.7 in {path}")
        with file.open(newline="") as f:
            data[path.removeprefix("results/")] = (
                json.load(f) if path.endswith(".json") else list(csv.DictReader(f))
            )
    return data


def close(actual, expected):
    if not isclose(actual, expected, abs_tol=1e-8, rel_tol=0):
        raise ValueError(f"Archive inconsistency {actual} vs {expected}")


def leader(differences, first, second):
    """Negative means the first alternative has the smaller cost."""
    if not differences or not all(isfinite(d) for d in differences):
        raise ValueError("Expected finite endpoint differences")
    if max(differences) < 0:
        return first
    if min(differences) > 0:
        return second
    return None


def omissions(values):
    """All single-location deletions, retaining the ID of each omitted point."""
    if len(values) < 2 or not all(isfinite(v) for v in values.values()):
        raise ValueError("Expected at least two finite values")
    total = fsum(values.values())
    return {i: (total - v) / (len(values) - 1) for i, v in values.items()}


def profiles(rows):
    observed = defaultdict(dict)
    pred = {}
    for r in rows:
        p = tuple(float(r[k]) for k in ("x", "y", "z"))
        idx = int(r["ID"])
        u = float(r["U_building"])
        if idx in observed[p] or (p in pred and pred[p] != u):
            raise ValueError("Inconsistent repeated coordinate")
        observed[p][idx] = float(r["U_obs"])
        pred[p] = u
    if set(pred) != set(REGIONS["all"]) or len(rows) != 186:
        raise ValueError("Incomplete Case A")
    return observed, pred


def repeated_choices(obs):
    repeated = {p: sorted(ids) for p, ids in obs.items() if len(ids) > 1}
    if sorted(map(len, repeated.values())) != [2] * 5:
        raise ValueError("Expected five pairs of repeated readings")
    return [
        dict(zip(repeated, ids, strict=True)) for ids in product(*repeated.values())
    ]


def scores(obs, pred, points, choices):
    errors = {p: {i: abs(u - pred[p]) for i, u in obs[p].items()} for p in points}
    base = mean(mean(row.values()) for row in errors.values())
    fixed = fsum(next(iter(row.values())) for row in errors.values() if len(row) == 1)
    repeated = [p for p in points if len(errors[p]) > 1]
    alternatives = [
        (fixed + fsum(errors[p][choice[p]] for p in repeated)) / len(points)
        for choice in choices
    ]
    close(mean(alternatives), base)
    return base, alternatives


def case_a(data):
    grids, inlets = SPEC["grids"], SPEC["inlets"]
    groups = {grid: [f"{grid}_{i}" for i in inlets] for grid in grids}
    groups["closure"] = SPEC["closures"]
    obs = None
    eligible = {}
    pred = {}
    rankings = []
    excluded = []
    for group, names in groups.items():
        folder = "wake" if group == "closure" else "building"
        summary = data[f"{folder}/summary.json"]
        for name in names:
            measurements, pred[name] = profiles(data[f"{folder}/{name}_paired.csv"])
            if obs is None:
                obs = measurements
                choices = repeated_choices(obs)
            if obs != measurements:
                raise ValueError("Measurements differ between configurations")
            eligible[name] = all(
                summary["runs"][f"{name}_{domain}"]["passed"]
                for domain in ("building", "empty")
            )
            if eligible[name] != summary["pairs"][name]["both_numerical"]:
                raise ValueError("Inconsistent run status")
            if not eligible[name]:
                excluded.append(name)
        for region in SPEC["regions"]:
            pts = REGIONS[region]
            metrics = {n: scores(obs, pred[n], pts, choices) for n in names}
            passing = [n for n in names if eligible[n]]
            for n, (base, alts) in metrics.items():
                close(base, summary["pairs"][n]["regions"][region]["U"]["mae"] * H)
                wins = (
                    sum(
                        all(value < metrics[m][1][i] for m in passing if m != n)
                        for i, value in enumerate(alts)
                    )
                    if eligible[n]
                    else None
                )
                rank = (
                    1 + sum(metrics[m][0] < base for m in passing)
                    if eligible[n]
                    else None
                )
                rankings.append(
                    [
                        group,
                        region,
                        len(pts),
                        n,
                        int(eligible[n]),
                        rank,
                        base,
                        min(alts),
                        max(alts),
                        wins,
                    ]
                )

    contrasts = []

    def contrast(source, a, b):
        if not (eligible[a] and eligible[b]):
            return
        gaps = {p: abs(pred[a][p] - pred[b][p]) for p in REGIONS["all"]}
        peak = max(gaps, key=gaps.get)
        contrasts.append(
            [source, a, b, len(gaps), mean(gaps.values()), gaps[peak], *peak]
        )

    for inlet in inlets:
        for a, b in pairwise(grids):
            contrast("mesh", f"{a}_{inlet}", f"{b}_{inlet}")
    for grid in grids:
        contrast("inflow", *groups[grid])
    for a, b in combinations(groups["closure"], 2):
        contrast("closure", a, b)
    return rankings, contrasts, excluded


def case_c(data):
    source = data["array/summary.json"]
    samples = defaultdict(dict)
    for row in data["array/changes.csv"]:
        name, i = row["case"], int(row["id"])
        if i in samples[name]:
            raise ValueError("Duplicate Case C ID")
        obs, pred = float(row["delta_Vs"]), float(row["delta_M"])
        samples[name][i] = abs(obs) - abs(pred - obs)
    if set(samples) != set(SPEC["array_cases"]):
        raise ValueError("Case C matrix mismatch")
    results = {}
    rows = []
    for name in SPEC["array_cases"]:
        vals = samples[name]
        baseline = "0D_" + name.split("_")[1]
        passed = all(source["numerical"][n]["passed"] for n in (name, baseline))
        flags = {
            int(r["pair_pass"]) for r in data["array/changes.csv"] if r["case"] == name
        }
        if len(vals) != 120 or flags != {int(passed)}:
            raise ValueError("Case C count or status mismatch")
        saved = source["paired"][name]
        original = mean(vals.values())
        close(original, saved["zero_change_mae"] - saved["change_mae"])
        shifts = omissions(vals)
        winner = (
            leader([original, *shifts.values()], "zero_change", "CFD")
            if passed
            else None
        )
        results[name] = {
            "passed": passed,
            "advantage_m_s": original,
            "min_m_s": min(shifts.values()),
            "max_m_s": max(shifts.values()),
            "strict_leader": winner,
        }
        rows.extend([name, int(passed), i, vals[i], v] for i, v in shifts.items())
    return results, rows


def instrument_gaps(rows):
    if len(rows) != 33 or len({r["id"] for r in rows}) != 33:
        raise ValueError("Expected 33 co-located measurements")
    pairs = {}
    for left, right in [("thermistor", "M"), ("M_cfd", "M"), ("M_cfd", "thermistor")]:
        gaps = [float(r[left]) - float(r[right]) for r in rows]
        pairs[f"{left}_minus_{right}"] = {
            "mean_m_s": mean(gaps),
            "mae_m_s": mean(map(abs, gaps)),
        }
    return pairs


def interval_order(a, b):
    if not all(0 <= lo <= hi <= 100 for lo, hi in (a, b)):
        raise ValueError("Invalid percentage bounds")
    if a[1] < b[0]:
        return "first_lower"
    if b[1] < a[0]:
        return "second_lower"
    return "overlap"
