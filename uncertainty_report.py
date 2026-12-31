"""Reproduce the v0.8 decision margins and sensitivity tables without new CFD."""

import argparse
import json
from itertools import combinations
from pathlib import Path
from statistics import mean

from array_report import save
from intervention_report import ANGLES, LIMIT, TARGET, VARIANTS, compare
from uncertainty import (
    ARCHIVE,
    SPEC,
    case_a,
    case_c,
    close,
    instrument_gaps,
    interval_order,
    leader,
    omissions,
    read_inputs,
)


def screens(data):
    summary = data["interventions/summary.json"]
    shifts = {
        (float(r["angle_deg"]), int(r["id"])): float(r["delta_m_s"])
        for r in data["interventions/baseline_shift.csv"]
    }
    samples = {}
    rows = []
    for r in data["interventions/changes.csv"]:
        key = (r["layout"], float(r["angle_deg"]))
        base, after = samples.setdefault(key, ({}, {}))
        i = int(r["id"])
        if i in base or int(r["target"]) != (i in TARGET) or r["numerical_pass"] != "1":
            raise ValueError("Invalid intervention pairing")
        base[i] = float(r["baseline_m_s"])
        after[i] = float(r["variant_m_s"])
    outside = {}
    decisions = {}
    for layout in VARIANTS:
        flags = []
        for angle in ANGLES:
            name = f"{layout}_{angle}"
            base, after = samples[layout, angle]
            if len(base) != 66 or base != samples[VARIANTS[0], angle][0]:
                raise ValueError("Inconsistent baseline")
            passed = all(
                summary["numerical"][f"{n}_{angle}"]["passed"]
                for n in ("baseline", layout)
            )
            screen = compare(base, after, passed)
            prior = summary["pairs"][name]
            i = screen["largest_change_id"]
            if (
                not passed
                or screen["criteria"] != prior["criteria"]
                or i != prior["largest_change_id"]
            ):
                raise ValueError("Screen disagrees with v0.6")
            rise = screen["largest_outside_change"]
            close(rise, prior["largest_outside_change"])
            outside[layout, angle] = rise
            margin = LIMIT - rise
            flags.append(screen["passed"])
            rows.append(
                [
                    layout,
                    angle,
                    i,
                    rise,
                    margin,
                    abs(margin) / 2,
                    shifts[angle, i],
                    int(screen["passed"]),
                ]
            )
        decisions[layout] = all(flags)
    if decisions != summary["both_angles"]:
        raise ValueError("Intervention decision changed")
    return samples, outside, rows, decisions


def targets(samples, outside):
    pairs = {}
    rows = []
    for a, b in combinations(VARIANTS, 2):
        full = []
        endpoints = []
        rises = []
        for angle in ANGLES:
            ua, ub = samples[a, angle][1], samples[b, angle][1]
            differences = {i: ua[i] - ub[i] for i in sorted(TARGET)}
            full.append(mean(differences.values()))
            rises.append(outside[a, angle] - outside[b, angle])
            for i, delta in {None: full[-1], **omissions(differences)}.items():
                rows.append([a, b, angle, i, delta, abs(delta) / 2])
                endpoints.append(delta)
        strict = leader(endpoints, a, b)
        pairs[f"{a}_vs_{b}"] = {
            "full_delta_m_s": full,
            "full_lower": leader(full, a, b),
            "with_omissions_lower": strict,
            "min_delta_m_s": min(endpoints),
            "max_delta_m_s": max(endpoints),
            "uniform_radius_m_s": min(map(abs, endpoints)) / 2 if strict else None,
            "max_outside_rise_delta_m_s": rises,
            "lower_max_outside_rise": leader(rises, a, b),
        }
    return pairs, rows


def climate_pairs(data, ids):
    previous = data["climate/summary.json"]
    if previous["annual_estimate"] is not None or previous["annual_grade"] is not None:
        raise ValueError("Unexpected site estimate")
    bounds = {}
    for r in data["climate/coverage.csv"]:
        key = r["layout"], int(r["id"])
        if (
            key in bounds
            or int(r["unresolved_hours"]) != previous["coverage"]["unresolved_hours"]
        ):
            raise ValueError("Invalid climate coverage")
        bounds[key] = float(r["lower_percent"]), float(r["upper_percent"])
    rows = []
    for a, b in combinations(VARIANTS, 2):
        for i in sorted(ids):
            left, right = bounds[a, i], bounds[b, i]
            rows.append([a, b, i, *left, *right, interval_order(left, right)])
    return rows


def report(out=ARCHIVE):
    data = read_inputs()
    ranking, contrasts, excluded = case_a(data)
    cases, deletions = case_c(data)
    instruments = instrument_gaps(data["district/wire.csv"])
    samples, outside, margins, decisions = screens(data)
    orders, differences = targets(samples, outside)
    climate = climate_pairs(data, samples[VARIANTS[0], ANGLES[0]][0])
    summary = {
        "source_commit": SPEC["source_commit"],
        "case_a": {
            "excluded": excluded,
            "leaders": [
                {
                    "group": group,
                    "region": region,
                    "name": name,
                    "mae_m_s": score,
                    "strict_wins_of_32": wins,
                }
                for group, region, _, name, _, rank, score, _, _, wins in ranking
                if rank == 1
            ],
        },
        "case_c": cases,
        "case_d": {
            "instrument_gaps_at_0": instruments,
            "angles_deg": ANGLES,
            "both_angles_pass": decisions,
            "outside_limit_m_s": LIMIT,
            "pairwise": orders,
            "synthetic_interval_pairs": len(climate),
            "overlaps": sum(r[-1] == "overlap" for r in climate),
        },
        "annual_ranking": None,
        "design_recommendation": None,
    }
    out.mkdir(exist_ok=True, parents=True)
    for name, header, rows in [
        (
            "case_a_ranks",
            "group region n configuration passed rank mae_m_s min_mae_m_s max_mae_m_s strict_wins_of_32",
            ranking,
        ),
        (
            "case_a_contrasts",
            "source first second n mean_abs_m_s max_abs_m_s peak_x_m peak_y_m peak_z_m",
            contrasts,
        ),
        (
            "array_omissions",
            "case passed omitted_id omitted_advantage_m_s remaining_mean_advantage_m_s",
            deletions,
        ),
        (
            "outside_margins",
            "layout angle_deg id max_rise_m_s margin_m_s radius_m_s matched_minus_original_m_s all_checks_pass",
            margins,
        ),
        (
            "target_pairs",
            "first second angle_deg omitted_id mean_delta_m_s radius_m_s",
            differences,
        ),
        (
            "climate_pairs",
            "first second id first_lo_pct first_hi_pct second_lo_pct second_hi_pct order",
            climate,
        ),
    ]:
        save(out / f"{name}.csv", header.split(), rows)
    (out / "summary.json").write_text(
        json.dumps(summary, indent=2, allow_nan=False) + "\n"
    )
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ARCHIVE)
    out = parser.parse_args().out
    report(out)
    print("Archived v0.8 comparisons in", out)
