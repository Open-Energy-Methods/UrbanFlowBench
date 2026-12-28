"""Plot the signed wall samples without fitting a reattachment location."""

import argparse
import json
from pathlib import Path

import building_report as base
from wake import ARCHIVE, MODELS, grid
from wake_report import wall

NAMES = ["Standard k–ε", "Realizable k–ε", "RNG k–ε", "k–ω SST"]
INK = "#172e44"
GRAY = "#50677a"
TEAL = "#007570"
RUST = "#bc4d1f"


def figure(folder):
    g = grid("building")
    summary = json.loads((folder / "summary.json").read_text())
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="580" viewBox="0 0 1120 580">',
        "<title>Wall shear direction at two iterations on the roof and the downstream floor</title>",
        "<desc>Each point represents one face centre. Triangles pointing left indicate reversed wall shear. Failed cases are marked.</desc>",
        '<rect width="100%" height="100%" fill="white"/>',
        '<g font-family="DejaVu Sans,sans-serif">',
    ]

    def label(x, y, t, size=15, color=INK, anchor="start", weight=400):
        svg.append(
            f'<text x="{x}" y="{y}" text-anchor="{anchor}" fill="{color}" font-size="{size}" font-weight="{weight}">{t}</text>'
        )

    def line(x, y, dx, dy):
        svg.append(f'<path d="M{x} {y} l{dx} {dy}" stroke="#d9e3eb" fill="none"/>')

    def mark(x, y, value):
        if value < 0:
            svg.append(f'<path d="M{x - 5:.2f} {y} l9 -5 v10 Z" fill="{RUST}"/>')
        elif value > 0:
            svg.append(f'<circle cx="{x:.2f}" cy="{y}" r="4" fill="{TEAL}"/>')
        else:
            svg.append(
                f'<rect x="{x - 3:.2f}" y="{y - 3}" width="6" height="6" fill="{INK}"/>'
            )

    label(30, 40, "Where does the wall shear reverse?", 26, weight=700)
    label(
        30,
        69,
        "Case A   /   Estimated streamwise traction at centreline wall faces   /   Flow toward positive x",
        16,
        GRAY,
    )
    mark(36, 103, 1)
    label(50, 108, "Forward", 16)
    mark(170, 103, -1)
    label(184, 108, "Reverse", 16)
    label(348, 108, "Diagnostic = building case failed a numerical check", 15, RUST)
    line(30, 128, 1060, 0)
    label(30, 160, "Model", 16, weight=700)
    label(212, 160, "Step", 16, anchor="end", weight=700)
    panels = [
        ("roof", "Roof", 242, 310, -40, 40, [-40, -20, 0, 20, 40]),
        (
            "wake",
            "Floor behind the block",
            620,
            455,
            40,
            500,
            [40, 100, 200, 300, 400, 500],
        ),
    ]
    for key, title, x, w, a, b, ticks in panels:
        label(x, 160, title, 17, weight=700)
        for t in ticks:
            xx = x + w * (t - a) / (b - a)
            line(xx, 175, 0, 287)
            label(xx, 485, str(t), 14, GRAY, "middle")
    for j, (model, title) in enumerate(zip(MODELS, NAMES, strict=True)):
        name = model + "_building"
        rows = wall(folder, name, g)
        y = 200 + 72 * j
        label(30, y + 6, title, 16, weight=700)
        ok = summary["runs"][name]["passed"]
        label(
            30,
            y + 28,
            "Checks passed" if ok else "Diagnostic",
            14,
            TEAL if ok else RUST,
        )
        for i, step in enumerate(("800", "1000")):
            yy = y + 22 * i
            label(212, yy + 5, step, 14, GRAY, "end")
            for key, _, x, w, a, b, _ticks in panels:
                for pos, value in rows[step][key]:
                    t = 1000 * pos
                    if a <= t <= b:
                        mark(x + w * (t - a) / (b - a), yy, value)
        line(30, y + 46, 1060, 0)
    label(
        560,
        514,
        "x from building centre (mm)   /   Panels use different scales",
        15,
        GRAY,
        "middle",
    )
    label(
        30,
        554,
        "A sign change between faces brackets a transition. The complete downstream series is available in traction.csv.",
        15,
    )
    return "\n".join([*svg, "</g>", "</svg>", ""])


def checkpoint_map(folder):
    """Show changes on the measured half-planes, without spatial interpolation."""
    samples, _ = base.read_samples(
        folder, "kOmegaSST_building", "building", len(grid("building").cells)
    )
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="505" viewBox="0 0 1120 505">',
        "<title>Change in SST streamwise velocity at horizontal measurement locations</title>",
        "<desc>Absolute change between solver steps 800 and 1000 as a percentage of approach velocity at roof height. Only the sampled half of the domain is shown.</desc>",
        '<rect width="100%" height="100%" fill="white"/><g font-family="DejaVu Sans,sans-serif">',
    ]

    def text(x, y, value, size=15, color=INK, bold=False, anchor="start"):
        svg.append(
            f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" fill="{color}" font-weight="{700 if bold else 400}">{value}</text>'
        )

    text(
        32, 40, "SST building run   /   Change away from the centreline", 25, bold=True
    )
    text(
        32,
        69,
        "Absolute change in U between steps 800 and 1,000 as a percentage of roof-height approach speed",
        16,
        GRAY,
    )
    bins = [
        (1, TEAL, "≤ 1%"),
        (5, "#f1ba55", "1–5%"),
        (15, "#df7824", "5–15%"),
        (float("inf"), "#9b3038", "over 15%"),
    ]
    for j, (_, c, t) in enumerate(bins):
        x = 39 + j * 123
        svg.append(f'<circle cx="{x}" cy="101" r="7" fill="{c}"/>')
        text(x + 16, 106, t)
    text(
        573,
        106,
        "Flow toward +x     /     Grey area shows the building footprint",
        15,
        GRAY,
    )
    for left, z in [(76, 0.01), (618, 0.1)]:
        data = {
            (x, y): 100 * abs(row[4] - row[0]) / base.H
            for (x, y, h), row in samples.items()
            if h == z
        }
        text(left, 150, f"z = {z * 1000:.0f} mm", 18, bold=True)
        text(
            left + 450,
            150,
            f"{sum(v > 1 for v in data.values())} of {len(data)} exceed 1%",
            16,
            RUST,
            True,
            "end",
        )
        for mm in [-60, 0, 40, 100, 160, 260]:
            x = left + (mm + 60) * 1.4
            svg.append(f'<path d="M{x} 180 v224" stroke="#d9e3eb"/>')
            text(x, 430, str(mm), 14, GRAY, anchor="middle")
        for mm in [0, -40, -80, -120, -160]:
            y = 180 - 1.4 * mm
            svg.append(f'<path d="M{left} {y} h448" stroke="#d9e3eb"/>')
            text(left - 16, y + 5, str(mm), 14, GRAY, anchor="end")
        svg.append(
            f'<rect x="{left + 28}" y="180" width="112" height="56" fill="#cbd6df"/>'
        )
        for (xp, yp), v in data.items():
            color = next(c for limit, c, _ in bins if v <= limit)
            svg.append(
                f'<circle cx="{left + (xp + 0.06) * 1400:.1f}" cy="{180 - yp * 1400:.1f}" r="6.3" fill="{color}"><title>{xp * 1000:.0f}, {yp * 1000:.0f} mm / {v:.2f}%</title></circle>'
            )
        text(left + 224, 457, "x (mm)", 14, GRAY, anchor="middle")
    text(
        32,
        488,
        "Vertical axis shows y in mm. Each dot is a sampled location. The top row is the centreline at y = 0.",
        15,
    )
    return "\n".join([*svg, "</g></svg>", ""])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    folder = parser.parse_args().archive
    (folder / "shear.svg").write_text(figure(folder))
    (folder / "sst.svg").write_text(checkpoint_map(folder))
