"""Replay v0.7 known answers and audit archived Case D directional coverage."""

import argparse
import json
from pathlib import Path

from array_extract import digest
from array_report import norm, numerical, read_probes, save
from audit import ROOT
from climate import SPEC, THRESHOLD, evaluate, fixture
from interventions import ARCHIVE as PRIOR
from interventions import CASES, points
from interventions import SPEC as V06

ARCHIVE = ROOT / "results/climate"


def responses(source):
    pts = points()
    record = json.loads((source / "evidence.json").read_text())
    if (
        record.keys() != CASES.keys()
        or V06["angles_deg"] != SPEC["paired_angles_deg"]
        or V06["reference_m_s"] != SPEC["reference_m_s"]
        or any(p[2] != SPEC["sample_height_m"] for p in pts.values())
    ):
        raise ValueError("Unexpected Case D input set")
    gains = {(layout, i): {} for layout in V06["layouts"] for i in pts}
    factors = []
    for name, (layout, angle) in CASES.items():
        file = source / f"{name}.csv"
        info = record[name]
        if digest(file) != info["sample_sha256"]:
            raise ValueError(f"Changed samples in {name}")
        probes = read_probes(file, pts)
        if not numerical(info, probes, V06)["passed"]:
            raise ValueError(f"Unresolved numerical failure in {name}")
        for i in pts:
            speed = norm(probes[i][1])
            k = speed / SPEC["reference_m_s"]
            gains[layout, i][angle] = k
            factors.append([layout, i, angle, speed, k, THRESHOLD / k if k else None])
    if len(factors) != 528 or len(gains) != 264:
        raise ValueError("Incomplete matrix")
    return gains, factors


def report(out=ARCHIVE, source=PRIOR):
    scenarios = []
    joint = []
    for fast, expected, grade in zip(
        SPEC["fast_hours_first_sector"],
        SPEC["expected_exceed_hours"],
        SPEC["expected_grades"],
        strict=True,
    ):
        bins, gains = fixture(fast)
        result = evaluate(bins, gains)
        if (
            result.total != SPEC["total_hours"]
            or result.exceed != expected
            or result.fixture_grade != grade
        ):
            raise ValueError("Known-answer check failed")
        scenarios.append(
            {
                "fast_hours_22_5": fast,
                "fast_hours_45": SPEC["fast_hours_total"] - fast,
                "exceed_hours": result.exceed,
                "percent": float(100 * result.probability),
                "fixture_grade": result.fixture_grade,
            }
        )
        joint.extend(
            [fast, b.direction, b.speed, b.hours, gains.get(b.direction)] for b in bins
        )

    bins, _ = fixture(SPEC["coverage_fast_hours_first_sector"])
    responses_by_id, factors = responses(source)
    coverage = evaluate(bins, dict.fromkeys(SPEC["paired_angles_deg"], 0))
    rows = []
    for (layout, i), gains in responses_by_id.items():
        r = evaluate(bins, gains)
        if (
            set(gains) != set(SPEC["paired_angles_deg"])
            or r.unresolved != SPEC["expected_unresolved_hours"]
            or r.total != SPEC["total_hours"]
            or r.probability is not None
            or r.fixture_grade is not None
        ):
            raise ValueError("Unexpected coverage or grade")
        lo, hi = r.bounds
        rows.append(
            [
                layout,
                i,
                r.total,
                r.calm,
                r.resolved_wind,
                r.unresolved,
                r.exceed,
                float(lo * 100),
                float(hi * 100),
            ]
        )

    summary = {
        "climate": "synthetic",
        "total_hours": SPEC["total_hours"],
        "strict_threshold_m_s": THRESHOLD,
        "complete_fixtures": scenarios,
        "coverage": {
            "fast_hours_22_5": SPEC["coverage_fast_hours_first_sector"],
            "directional_factors": len(factors),
            "layout_probe_pairs": len(rows),
            "angles_deg": SPEC["paired_angles_deg"],
            "calm_hours": coverage.calm,
            "resolved_wind_hours": coverage.resolved_wind,
            "unresolved_hours": coverage.unresolved,
            "bound_width_percentage_points": 100 * coverage.unresolved / coverage.total,
        },
        "annual_estimate": None,
        "annual_grade": None,
        "blockers": [
            "no site wind climate or reference transfer",
            "missing directional responses",
            "unqualified approach flow",
            "different pedestrian height",
            "steady vector magnitude used as scalar speed proxy",
        ],
    }
    out.mkdir(parents=True, exist_ok=True)
    save(
        out / "joint.csv",
        [
            "fixture_fast_hours_22_5",
            "flow_to_deg",
            "reference_m_s",
            "hours",
            "fixture_gain",
        ],
        joint,
    )
    save(
        out / "critical_speeds.csv",
        [
            "layout",
            "id",
            "flow_to_deg",
            "model_speed_m_s",
            "gain",
            "critical_reference_m_s",
        ],
        factors,
    )
    save(
        out / "coverage.csv",
        [
            "layout",
            "id",
            "total_hours",
            "calm_hours",
            "resolved_wind_hours",
            "unresolved_hours",
            "known_exceed_hours",
            "lower_percent",
            "upper_percent",
        ],
        rows,
    )
    (out / "summary.json").write_text(
        json.dumps(summary, indent=2, allow_nan=False) + "\n"
    )
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ARCHIVE)
    print(json.dumps(report(parser.parse_args().out), indent=2))
