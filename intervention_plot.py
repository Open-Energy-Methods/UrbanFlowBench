"""Plan, side elevations and paired wind changes for the three massing scenarios."""

import argparse
import csv
import json
import math
from pathlib import Path

from district_plot import INK, MUTED, TEAL, Drawing, color, legend, plan
from intervention_report import ANGLES, TARGET, VARIANTS
from interventions import ARCHIVE, SPEC, points

ADD = "#f0ac48"
TOWER = "#49647a"


def geometry(out):
    fig = Drawing(1120, 656, "Three separate interventions at the Case D tower")
    fig.label(28, 38, "Three ways to shelter the north side", 25, bold=True)
    fig.label(
        28,
        65,
        "The same four pedestrian probes are evaluated in every layout. North is +y on this plan.",
        15,
        MUTED,
    )
    for j, key in enumerate(VARIANTS):
        x = 196 + 364 * j
        a, b, c, d, e, f = [1000 * v for v in SPEC["bounds_m"][key]]
        fig.label(x, 109, key.capitalize(), 19, bold=True, anchor="middle")
        fig.rect(x - 171, 123, 342, 440, "#f4f7f9")
        fig.label(x - 151, 148, "PLAN", 12, MUTED, True)
        y = 301
        scale = 1.68
        fig.rect(x + a * scale, y - d * scale, (b - a) * scale, (d - c) * scale, ADD)
        fig.rect(
            x - 31.25 * scale, y - 31.25 * scale, 62.5 * scale, 62.5 * scale, TOWER
        )
        fig.label(x, y + 5, "Tower", 15, "white", True, "middle")
        for i, (px, py, _) in points().items():
            if i in TARGET:
                sx = x + 1000 * px * scale
                sy = y - 1000 * py * scale
                fig.items.append(
                    f'<circle cx="{sx}" cy="{sy}" r="6" fill="{TEAL}" stroke="white" stroke-width="1.5"/>'
                )
                fig.label(sx, sy - 13, i, 12, TEAL, True, "middle")
        fig.label(x - 151, 395, "ELEVATION   /   +y to the right", 12, MUTED, True)
        origin = x - 36
        y = 523
        fig.rect(origin - 31.25 * scale, y - 102, 62.5 * scale, 102, TOWER)
        fig.rect(
            origin + c * scale, y - f * scale, (d - c) * scale, (f - e) * scale, ADD
        )
        fig.rect(x - 143, y, 286, 1, MUTED)
        fig.items.append(
            f'<circle cx="{origin + 62.5 * scale}" cy="{y - 5 * scale}" r="4.5" fill="{TEAL}" stroke="white"/>'
        )
        fig.label(
            x,
            548,
            ["5 m clear below the canopy", "5 m high solid screen", "10 m high base"][
                j
            ],
            14,
            INK,
            True,
            "middle",
        )
    fig.label(
        27,
        595,
        "Orange shows added solids. Green dots mark the 2 m sampling height in the side views, where the four points overlap.",
        14,
    )
    fig.label(
        27,
        622,
        "Dimensions are full-scale equivalents. The views crop the upper tower and omit nearby buildings for clarity.",
        14,
        MUTED,
    )
    fig.label(
        27,
        643,
        "UrbanFlowBench   /   Geometry adapted from AIJ Case D · Tominaga, Kikumoto and Okaze · CC BY 4.0",
        12,
        MUTED,
    )
    fig.save(out / "layouts.svg")


def maps(out):
    with (out / "changes.csv").open() as stream:
        rows = list(csv.DictReader(stream))
    data = json.loads((out / "summary.json").read_text())
    scale = math.ceil(2 * max(abs(float(r["delta_m_s"])) for r in rows)) / 2 or 0.5
    fig = Drawing(1184, 888, "Pedestrian speed change relative to the matched baseline")
    fig.label(28, 39, "Where did wind speeds change?", 26, bold=True)
    fig.label(
        28,
        68,
        "Blue shows slower flow. Orange shows faster flow. Each dot compares the same location.",
        15,
        MUTED,
    )
    fig.label(921, 24, "Change in speed (m/s)", 14, bold=True)
    legend(fig, 921, 36, scale, True)
    for col, key in enumerate(VARIANTS):
        x = 249 + 368 * col
        fig.label(x + 12.5, 110, key.capitalize(), 19, bold=True, anchor="middle")
        for j, t in enumerate(ANGLES):
            y = 256 + 331 * j
            if col == 0:
                fig.label(42, y + 32, f"{t}°", 15, INK, True, "middle")
                fig.items.append(
                    f'<path d="M-19 0H19M11 -6L19 0L11 6" transform="translate(42 {y - 8}) rotate({-t})" stroke="{TEAL}" stroke-width="2.8" fill="none"/>'
                )
            plan(fig, x, y)
            fig.items.append(
                f'<rect x="{x - 50}" y="{y - 74}" width="100" height="23" rx="8" fill="none" stroke="{TEAL}" stroke-width="2"/>'
            )
            for r in rows:
                if r["layout"] != key or float(r["angle_deg"]) != t:
                    continue
                px = x + 1000 * float(r["x_m"])
                py = y - 1000 * float(r["y_m"])
                delta = float(r["delta_m_s"])
                special = int(r["new_hotspot"]) or int(r["excess_rise"])
                line = INK if special else "#8d9fab"
                width = 2.7 if special else 0.6
                fig.items.append(
                    f'<circle cx="{px:g}" cy="{py:g}" r="8" fill="{color(delta, scale, True)}" stroke="{line}" stroke-width="{width}"><title>ID {r["id"]} · {delta:+.3f} m/s</title></circle>'
                )
            p = data["pairs"][f"{key}_{t}"]
            label = "Pass" if p["passed"] else "Fail"
            if not p["criteria"]["numerical"]:
                label = "Numerical failure"
            fig.label(
                x + 12.5,
                y + 148,
                f"Target mean {(-100 * p['mean_reduction']):+.1f}%   /   {label}",
                15,
                TEAL if p["passed"] else INK,
                True,
                "middle",
            )
            fig.label(
                x + 12.5,
                y + 169,
                f"Largest rise elsewhere  {p['largest_outside_change']:+.3f} m/s   ·   ID {p['largest_change_id']}",
                13,
                MUTED,
                False,
                "middle",
            )
    fig.label(
        25,
        804,
        "The green outline marks the four target probes. Dark rings mark new hotspots or excessive increases elsewhere.",
        15,
    )
    fig.label(
        25,
        831,
        "Grey footprints show the original layout. Arrows indicate flow direction. These are modelled changes at pedestrian height.",
        14,
        MUTED,
    )
    fig.label(
        25,
        864,
        "UrbanFlowBench   /   Directional scenarios using AIJ Case D · Tominaga, Kikumoto and Okaze · CC BY 4.0",
        13,
        MUTED,
    )
    fig.save(out / "changes.svg")


def plot(out=ARCHIVE):
    geometry(out)
    maps(out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    plot(parser.parse_args().archive)
