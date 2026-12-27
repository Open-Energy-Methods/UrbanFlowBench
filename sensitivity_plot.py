"""Draw the centre-plane k reconstruction and the separate transport checks."""

import argparse
import csv
import json
from pathlib import Path

from experiment import SPEC
from sensitivity import ARCHIVE

SERIES = (
    ("medium", "Length scale", "#33455d", ""),
    ("shear3", "3-point shear", "#bd520b", "7 4"),
    ("shear5", "5-point shear", "#00756b", ""),
)
INK = "#162d42"
MUTED = "#4d6175"
GRID = "#dce4ec"


def figure(table, decision):
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1060" height="590" viewBox="0 0 1060 590">',
        "<title>Case A empty domain, three inlet prescriptions on the medium grid</title>",
        "<desc>Left, signed k errors at the future building centre. Right, maximum profile drift across the domain, with each field’s limit.</desc>",
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        '<g font-family="DejaVu Sans,sans-serif">',
    ]

    def label(x, y, t, size=15, c=INK, anchor="start", weight=400):
        out.append(
            f'<text x="{x}" y="{y}" text-anchor="{anchor}" fill="{c}" font-size="{size}" font-weight="{weight}">{t}</text>'
        )

    def line(x, y, dx, dy, color=GRID, thick=1, dash="none"):
        out.append(
            f'<path d="M{x} {y} l{dx} {dy}" fill="none" stroke="{color}" stroke-width="{thick}" stroke-dasharray="{dash}"/>'
        )

    label(32, 40, "Can the inlet profile survive the empty tunnel?", 26, weight=700)
    label(
        32,
        68,
        "AIJ Case A   /   55,924 cells   /   Same inlet U and k, three estimates of dissipation",
        16,
        MUTED,
    )
    for i, (_, name, color, dash) in enumerate(SERIES):
        x = 34 + i * 206
        line(x, 101, 32, 0, color, 4, dash or "none")
        label(x + 41, 106, name, 16)
    line(32, 125, 996, 0)
    label(32, 161, "At the building location", 19, weight=700)
    label(32, 185, "Signed k error (%) at 17 heights, x = y = 0", 15, MUTED)
    label(563, 161, "Across the domain", 19, weight=700)
    label(563, 185, "Peak absolute drift (%) from the prescribed inlet", 15, MUTED)

    def xerr(v):
        return 342 + 10 * v

    def yheight(mm):
        return 494 - 0.9 * mm

    limit = SPEC["limits"]["tunnel_pct"]["k"]
    for mm in (10, 50, 100, 160, 200, 250, 300):
        y = yheight(mm)
        label(74, y + 5, f"{mm}", 14, MUTED, "end")
        line(85, y, 410, 0)
    label(74, 208, "mm", 13, MUTED, "end")
    for tick in (-20, -10, 0, 10):
        x = xerr(tick)
        line(x, 224, 0, 270, MUTED if tick == 0 else GRID)
        label(x, 516, str(tick), 14, MUTED, "middle")
    line(xerr(-limit), 224, 0, 270, "#984455", 2, "4 4")
    for key, _, color, dash in SERIES:
        points = []
        for r in table:
            err = 100 * (float(r[key + "_k"]) / float(r["tunnel_k"]) - 1)
            x, y = xerr(err), yheight(1000 * float(r["z_m"]))
            points.append(f"{x:.2f},{y:.2f}")
            out.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="3.3" fill="{color}"/>')
        coords = " ".join(points)
        out.append(
            f'<polyline points="{coords}" fill="none" stroke-width="2.6" stroke="{color}" stroke-dasharray="{dash or "none"}"/>'
        )
    label(
        32, 559, f"Dashed vertical line marks the −{limit}% threshold.", 15, "#984455"
    )
    for group, (field, desc) in enumerate(
        [("U", "Velocity U"), ("k", "Energy k"), ("epsilon", "Dissipation ε")]
    ):
        y = 230 + group * 100
        cutoff = SPEC["limits"]["drift_pct"][field]
        label(563, y + 20, desc, 15, weight=700)
        label(563, y + 42, f"Limit {cutoff}%", 14, MUTED)
        for j, (key, _, color, _) in enumerate(SERIES):
            value = decision["reports"][key]["drift_pct"][field]
            w = value * 5.25
            line(686, y + 23 * j, w, 0, color, 13)
            label(696 + w, y + 5 + 23 * j, f"{value:.2f}", 14, color, weight=700)
        line(686 + cutoff * 5.25, y - 11, 0, 68, INK, 2)
    label(563, 559, "Black ticks mark the three drift limits.", 15, MUTED)
    return "\n".join([*out, "</g>", "</svg>", ""])


def render(folder):
    with (folder / "plane.csv").open() as stream:
        return figure(
            list(csv.DictReader(stream)),
            json.loads((folder / "decision.json").read_text()),
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    folder = parser.parse_args().archive
    (folder / "profiles.svg").write_text(render(folder))
