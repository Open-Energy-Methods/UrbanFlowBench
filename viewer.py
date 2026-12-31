"""Build the portable benchmark explorer and engineering report from v0.8."""

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

from audit import ROOT
from engineering import render_report

WEB = ROOT / "web"
PUBLIC = ROOT / "docs"
MANIFEST = json.loads((WEB / "inputs.json").read_text())
REPO = "https://github.com/Open-Energy-Methods/UrbanFlowBench"
SOURCE = REPO + "/blob/" + MANIFEST["commit"] + "/"


def load(root=ROOT):
    data = {}
    for path, sha in MANIFEST["files"].items():
        file = root / path
        if hashlib.sha256(file.read_bytes()).hexdigest() != sha:
            raise ValueError(f"Unverified input {path}")
        with file.open(newline="") as stream:
            data[path] = (
                list(csv.DictReader(stream))
                if file.suffix == ".csv"
                else json.load(stream)
            )
    return data


def prepare(data):
    """Use a common numeric schema in the plot, source table and CSV export."""

    def rows(name):
        return data[f"results/{name}.csv"]

    def summary(name):
        return data[f"results/{name}/summary.json"]

    groups = {}

    def add(key, items, cols, n, stats=None):
        values = [[int(r[cols[0]]), *(float(r[c]) for c in cols[1:])] for r in items]
        if (
            len(values) != n
            or len({r[0] for r in values}) != n
            or not all(math.isfinite(x) for r in values for x in r)
        ):
            raise ValueError(f"Bad sample set {key}")
        for row in values:
            if abs(row[4] - row[3] - row[5]) > 1e-7:
                raise ValueError(f"Inconsistent difference in {key}")
        groups[key] = {"points": values, "stats": stats or {}}

    # Keep both IDs for co-located measurements, averaging the readings only
    # for the plan view. Case A scores in the report weight within-point errors.
    locations = {}
    for r in rows("building/fine_measured_paired"):
        if float(r["z"]) == 0.01:
            locations.setdefault((r["x"], r["y"]), []).append(r)
    ids = {}
    plane = []
    for group in locations.values():
        first = group[0]
        ids[first["ID"]] = [int(r["ID"]) for r in group]
        observed = sum(float(r["U_obs"]) for r in group) / len(group)
        velocity = float(first["U_building"])
        if any(float(r["U_building"]) != velocity for r in group):
            raise ValueError("Repeated probe predictions differ")
        plane.append({**first, "obs": observed, "error": velocity - observed})
    add("A", plane, ["ID", "x", "y", "obs", "U_building", "error"], 60, {"ids": ids})

    common = ["id", "x_m", "y_m"]
    u = summary("uncertainty")
    for name, pair in summary("array")["paired"].items():
        subset = [
            {**r, "error": float(r["delta_M"]) - float(r["delta_Vs"])}
            for r in rows("array/changes")
            if r["case"] == name
        ]
        evidence = u["case_c"][name]
        if any(int(r["pair_pass"]) != evidence["passed"] for r in subset):
            raise ValueError("Case C status mismatch")
        add(
            name,
            subset,
            [*common, "delta_Vs", "delta_M", "error"],
            120,
            {**pair, **evidence},
        )
    district = summary("district")
    for angle, s in district["thermistor"].items():
        subset = [r for r in rows("district/thermistor") if r["angle_deg"] == angle]
        add(
            "district_" + angle,
            subset,
            [*common, "Vs", "M", "M_minus_Vs"],
            66,
            {
                **s,
                "run": district["checks"]["district_" + angle],
                "control": district["checks"]["empty_" + angle],
            },
        )
    for name, s in summary("interventions")["pairs"].items():
        subset = [
            r
            for r in rows("interventions/changes")
            if r["layout"] + "_" + r["angle_deg"] == name
        ]
        add(
            name,
            subset,
            [
                *common,
                "baseline_m_s",
                "variant_m_s",
                "delta_m_s",
                "target",
                "excess_rise",
                "new_hotspot",
            ],
            66,
            s,
        )
    if len(groups) != 16:
        raise ValueError("Expected 16 plan views")
    config = data["experiments/protocol_06.json"]
    boxes = [
        [float(r[k]) for k in ("xmin_m", "xmax_m", "ymin_m", "ymax_m", "height_m")]
        for r in rows("district/buildings")
    ]
    return {
        "cases": groups,
        "boxes": boxes,
        "bounds": config["bounds_m"],
        "limit": config["max_outside_rise_over_reference"] * config["reference_m_s"],
        "source": SOURCE,
        "files": list(data),
    }


def build(out=PUBLIC):
    data = load()
    model = prepare(data)
    html_report, markdown = render_report(data, SOURCE)
    body = (WEB / "index.html").read_text()
    for tag, value in {
        "STYLE": (WEB / "style.css").read_text(),
        "REPORT": html_report,
        "SCRIPT": (WEB / "app.js").read_text(),
        "LICENSE": (ROOT / "LICENSE").read_text(),
        "MODEL": json.dumps(model, allow_nan=False, separators=(",", ":")).replace(
            "<", "\\u003c"
        ),
    }.items():
        if body.count("@@" + tag + "@@") != 1:
            raise ValueError(f"Missing template slot {tag}")
        body = body.replace("@@" + tag + "@@", value)
    out.mkdir(exist_ok=True, parents=True)
    (out / "UrbanFlowBench.html").write_text(body, encoding="utf-8")
    (out / "ENGINEERING_REPORT.md").write_text(markdown, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=PUBLIC)
    build(parser.parse_args().out)
