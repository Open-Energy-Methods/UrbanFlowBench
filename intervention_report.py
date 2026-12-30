"""Recompute the frozen intervention decisions at all common Case D probes."""

import argparse
import csv
import json
import math
from pathlib import Path
from statistics import mean

from array_extract import digest, extract_matrix, verify_inputs
from array_report import norm, numerical, read_probes, save
from district import ARCHIVE as PRIOR
from district_report import instruments
from district_vtk import fields, replay
from interventions import ARCHIVE, CASES, SPEC, ScenarioMesh, points

TARGET = frozenset(SPEC["target_ids"])
REF = SPEC["reference_m_s"]
HOT = SPEC["hotspot_over_reference"] * REF
LIMIT = SPEC["max_outside_rise_over_reference"] * REF
ANGLES = SPEC["angles_deg"]
VARIANTS = SPEC["layouts"][1:]


def region(speed, ids):
    peak = max(ids, key=lambda i: (speed[i], -i))
    return {"mean": mean(speed[i] for i in ids), "peak": speed[peak], "peak_id": peak}


def compare(base, variant, numerical_ok):
    if base.keys() != variant.keys() or not TARGET < base.keys():
        raise ValueError("Unmatched intervention points")
    if not all(
        math.isfinite(v) and v >= 0 for data in (base, variant) for v in data.values()
    ):
        raise ValueError("Invalid magnitude")
    outside = sorted(base.keys() - TARGET)
    before = region(base, TARGET)
    after = region(variant, TARGET)
    if before["mean"] == 0:
        raise ValueError("No target reference")
    changes = {i: variant[i] - base[i] for i in outside}
    largest = max(changes, key=changes.get)
    new = [i for i in outside if base[i] < HOT <= variant[i]]
    excess = [i for i in outside if changes[i] > LIMIT]
    reduction = (before["mean"] - after["mean"]) / before["mean"]
    criteria = {
        "numerical": numerical_ok,
        "target_mean": after["mean"]
        <= before["mean"] * (1 - SPEC["min_target_reduction"]),
        "target_peak": after["peak"] <= before["peak"],
        "outside_rise": not excess,
        "new_hotspots": not new,
    }
    return {
        "target_before": before,
        "target_after": after,
        "mean_reduction": reduction,
        "outside_before": region(base, outside),
        "outside_after": region(variant, outside),
        "largest_outside_change": changes[largest],
        "largest_change_id": largest,
        "excess_rise_ids": excess,
        "new_hotspot_ids": new,
        "criteria": criteria,
        "passed": all(criteria.values()),
    }


def baseline_change(out, speeds, pts):
    prior = json.loads((PRIOR / "evidence.json").read_text())
    summary = {}
    table = []
    for angle in ANGLES:
        name = f"district_{angle}"
        file = PRIOR / f"{name}.csv"
        if digest(file) != prior[name]["sample_sha256"]:
            raise ValueError("Prior baseline changed")
        original = read_probes(file, instruments()[0])
        before = {i: norm(original[i][1]) for i in pts}
        after = speeds[f"baseline_{angle}"]
        delta = {i: after[i] - before[i] for i in pts}
        for i in pts:
            table.append([angle, i, before[i], after[i], delta[i]])
        j = max(pts, key=lambda i: abs(delta[i]))
        summary[str(angle)] = {
            "mean_abs": mean(map(abs, delta.values())),
            "max_abs": abs(delta[j]),
            "max_abs_id": j,
            "target_mean_change": mean(delta[i] for i in TARGET),
        }
    save(
        out / "baseline_shift.csv",
        ["angle_deg", "id", "original_m_s", "matched_m_s", "delta_m_s"],
        table,
    )
    return summary


def report(out=ARCHIVE):
    pts = points()
    record = json.loads((out / "evidence.json").read_text())
    if record.keys() != CASES.keys():
        raise ValueError("Missing or unexpected runs")
    checks = {}
    speeds = {}
    axes = None
    for name, args in CASES.items():
        m = ScenarioMesh(*args)
        if axes is not None and axes != m.edges:
            raise ValueError("Background grids differ")
        axes = m.edges
        info = record[name]
        file = out / f"{name}.csv"
        if (
            info["inputs"] != verify_inputs(m)
            or digest(file) != info["sample_sha256"]
            or info["mesh"]["cells"] != len(m.cells)
            or not math.isclose(info["mesh"]["volume"], m.volume(), rel_tol=1e-10)
        ):
            raise ValueError(f"Cannot verify {name}")
        probes = read_probes(file, pts)
        checks[name] = numerical(info, probes, SPEC)
        speeds[name] = {i: norm(pair[1]) for i, pair in probes.items()}
    result = {
        "numerical": checks,
        "baseline_shift": baseline_change(out, speeds, pts),
        "pairs": {},
        "both_angles": {},
    }
    table = []
    for variant in VARIANTS:
        for angle in ANGLES:
            name = f"{variant}_{angle}"
            baseline = f"baseline_{angle}"
            ok = checks[name]["passed"] and checks[baseline]["passed"]
            base = speeds[baseline]
            current = speeds[name]
            pair = compare(base, current, ok)
            result["pairs"][name] = pair
            for i, (x, y, _) in pts.items():
                table.append(
                    [
                        variant,
                        angle,
                        i,
                        x,
                        y,
                        int(i in TARGET),
                        base[i],
                        current[i],
                        current[i] - base[i],
                        int(i in pair["new_hotspot_ids"]),
                        int(i in pair["excess_rise_ids"]),
                        int(ok),
                    ]
                )
        result["both_angles"][variant] = all(
            result["pairs"][f"{variant}_{angle}"]["passed"] for angle in ANGLES
        )
    save(
        out / "changes.csv",
        [
            "layout",
            "angle_deg",
            "id",
            "x_m",
            "y_m",
            "target",
            "baseline_m_s",
            "variant_m_s",
            "delta_m_s",
            "new_hotspot",
            "excess_rise",
            "numerical_pass",
        ],
        table,
    )
    (out / "summary.json").write_text(
        json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n"
    )
    return result


def vtk_check(root, out):
    """Use only the exported mesh and fields to check all final probe estimates."""
    results = {}
    for name in CASES:
        (file,) = (root / name / "VTK").glob("*/internal.vtu")
        with (out / f"{name}.csv").open() as stream:
            samples = list(csv.DictReader(stream))
        if len(samples) != 66 or {int(r["id"]) for r in samples} != points().keys():
            raise ValueError("Invalid probe list")
        results[name] = replay(fields(file), samples)
    (out / "vtk_check.json").write_text(
        json.dumps(results, indent=2, sort_keys=True, allow_nan=False) + "\n"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--extract", type=Path)
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    parser.add_argument("--vtk", type=Path)
    args = parser.parse_args()
    if (args.extract or args.vtk) and args.archive.resolve() == ARCHIVE.resolve():
        parser.error("Choose a separate --archive for fresh solver output")
    if args.extract:
        extract_matrix(
            args.extract,
            args.archive,
            points(),
            CASES,
            ScenarioMesh,
            lambda _name, pts: pts,
        )
    print(json.dumps(report(args.archive)["both_angles"], indent=2))
    if args.vtk:
        vtk_check(args.vtk, args.archive)
