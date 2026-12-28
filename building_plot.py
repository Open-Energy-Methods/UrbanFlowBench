"""Generate Case A station comparisons from the archived scores."""

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path
from statistics import mean

from building import ARCHIVE

INK = "#172e44"
GRAY = "#50677a"
TEAL = "#007570"
RUST = "#b34c0b"
LIGHT = "#d4e0e8"


def figure(data):
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="566" viewBox="0 0 1080 566">',
        "<title>Case A centreline velocities above the floor and roof</title>",
        "<desc>Signed streamwise velocity at four wake stations and four roof stations for the tunnel and both fine-grid predictions.</desc>",
        '<rect width="100%" height="100%" fill="white"/>',
        '<g font-family="DejaVu Sans,sans-serif">',
    ]

    def label(x, y, t, size=15, c=INK, anchor="start", weight=400):
        parts.append(
            f'<text x="{x}" y="{y}" text-anchor="{anchor}" fill="{c}" font-size="{size}" font-weight="{weight}">{t}</text>'
        )

    def line(x, y, dx, dy, color=LIGHT, w=1, dash="none"):
        parts.append(
            f'<path d="M{x} {y} l{dx} {dy}" fill="none" stroke="{color}" stroke-width="{w}" stroke-dasharray="{dash}"/>'
        )

    def mark(i, x, y, c):
        if i == 0:
            parts.append(
                f'<circle cx="{x}" cy="{y}" r="5.6" fill="{c}" stroke="white" stroke-width="1.2"/>'
            )
        if i == 1:
            parts.append(
                f'<rect x="{x - 5}" y="{y - 5}" width="10" height="10" fill="{c}"/>'
            )
        if i == 2:
            parts.append(f'<path d="M{x} {y - 7} l6 12 h-12 Z" fill="{c}"/>')

    label(32, 40, "Where does the flow turn forward again?", 26, weight=700)
    label(
        32,
        68,
        "AIJ Case A   /   Streamwise velocity U (m/s)   /   Centreline at y = 0   /   Exploratory steady RANS",
        16,
        GRAY,
    )
    series = [
        ("Tunnel", INK, data["observed"]),
        ("Fine grid, measured inlet", TEAL, data["pairs"]["fine_measured"]["profiles"]),
        (
            "Fine grid, equilibrium inlet",
            RUST,
            data["pairs"]["fine_equilibrium"]["profiles"],
        ),
    ]
    for i, (name, c, _) in enumerate(series):
        x = [34, 215, 536][i]
        line(x, 102, 36, 0, c, 3, "7 5" if i == 2 else "none")
        mark(i, x + 18, 102, c)
        label(x + 46, 108, name, 16)
    line(32, 128, 1016, 0)
    for left, key, title, low, high, ticks in [
        (83, "wake", "Wake   /   10 mm above the floor", -2, 2, [60, 100, 160, 260]),
        (614, "roof", "Roof   /   10 mm above the roof", 0, 5, [-40, -20, 0, 40]),
    ]:
        label(left - 40, 165, title, 19, weight=700)

        def xcoord(mm, left=left, ticks=ticks):
            return round(left + (mm - ticks[0]) * 400 / (ticks[-1] - ticks[0]), 2)

        def ycoord(v, low=low, high=high):
            return round(444 - (v - low) * 244 / (high - low), 2)

        if key == "wake":
            parts.append(
                f'<rect x="{xcoord(100)}" y="200" width="120" height="244" fill="#eaf3fa"/>'
            )
        for v in range(low, high + 1):
            y = ycoord(v)
            line(left - 12, y, 424, 0, GRAY if v == 0 else LIGHT, 1.5 if v == 0 else 1)
            label(left - 22, y + 5, str(v), 14, GRAY, "end")
        for t in ticks:
            x = xcoord(t)
            line(x, 444, 0, 6, GRAY)
            label(x, 468, str(t), 14, GRAY, "middle")
        label(left + 200, 495, "x from building centre (mm)", 15, GRAY, "middle")
        for i, (_, c, profiles) in enumerate(series):
            coords = [
                (xcoord(1000 * x), ycoord(u)) for x, u in profiles[key]["x_m_U_m_s"]
            ]
            points = " ".join(f"{x},{y}" for x, y in coords)
            dash = "7 5" if i == 2 else "none"
            parts.append(
                f'<polyline points="{points}" stroke="{c}" fill="none" stroke-width="2.7" stroke-dasharray="{dash}"/>'
            )
            for x, y in coords:
                mark(i, x, y, c)
    line(32, 517, 1016, 0)
    label(
        32,
        546,
        "The shaded interval brackets the measured sign change. Lines connect sampled stations only.",
        16,
        GRAY,
    )
    return "\n".join([*parts, "</g>", "</svg>", ""])


def sign_map(folder):
    """Match flow direction at the sampled positions without filling data gaps."""
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="492" viewBox="0 0 1080 492">',
        "<title>Flow direction at 60 locations at 10 mm on the two fine grids</title>",
        '<rect width="100%" height="100%" fill="white"/>',
        '<g font-family="DejaVu Sans,sans-serif">',
    ]

    def label(x, y, t, size=15, c=INK, anchor="start", weight=400):
        out.append(
            f'<text x="{x}" y="{y}" text-anchor="{anchor}" fill="{c}" font-size="{size}" font-weight="{weight}">{t}</text>'
        )

    def symbol(x, y, i):
        if i == 0:
            out.append(f'<circle cx="{x}" cy="{y}" r="4" fill="#879bae"/>')
        if i == 1:
            out.append(
                f'<rect x="{x - 5}" y="{y - 5}" width="10" height="10" fill="{TEAL}"/>'
            )
        if i == 2:
            out.append(
                f'<path d="M{x - 5} {y - 5} l10 10 m-10 0 l10 -10" stroke="{RUST}" stroke-width="3"/>'
            )
        if i == 3:
            out.append(f'<circle cx="{x}" cy="{y}" r="5" fill="#693fa6"/>')

    label(32, 38, "Where does the model predict extra reverse flow?", 25, weight=700)
    label(
        32,
        66,
        "Plan view   /   z = 10 mm   /   Sampled half of the tunnel   /   Wind toward positive x",
        16,
        GRAY,
    )
    for i, (x, name) in enumerate(
        [
            (39, "Both forward"),
            (228, "Both reverse"),
            (425, "Only CFD reverses"),
            (679, "Only tunnel reverses"),
        ]
    ):
        symbol(x, 99, i)
        label(x + 16, 104, name)
    for x0, kind in [(150, "measured"), (678, "equilibrium")]:
        groups = defaultdict(list)
        with (folder / f"fine_{kind}_paired.csv").open() as stream:
            for r in csv.DictReader(stream):
                if float(r["z"]) == 0.01:
                    groups[
                        round(1000 * float(r["x"])), round(1000 * float(r["y"]))
                    ].append((float(r["U_obs"]), float(r["U_building"])))
        label(x0 - 75, 150, f"Fine grid, {kind} inlet", 18, weight=700)
        for t in (0, -40, -80, -120, -160):
            y = 189 - 1.25 * t
            label(x0 - 89, y + 5, str(t), 13, GRAY, "end")
            out.append(f'<path d="M{x0 - 80} {y}h415" stroke="{LIGHT}"/>')
        for t in (-60, 0, 60, 100, 160, 260):
            label(x0 + 1.25 * t, 416, str(t), 13, GRAY, "middle")
        out.append(
            f'<rect x="{x0 - 50}" y="189" width="100" height="50" fill="#dee6ee" stroke="#30455b"/>'
        )
        label(x0, 219, "Block", 14, INK, "middle")
        counts = [0] * 4
        for (x, y), rows in groups.items():
            measured = mean(a for a, b in rows) < 0
            cfd = rows[0][1] < 0
            category = {
                (False, False): 0,
                (True, True): 1,
                (False, True): 2,
                (True, False): 3,
            }[measured, cfd]
            counts[category] += 1
            symbol(x0 + 1.25 * x, 189 - 1.25 * y, category)
        label(
            x0 - 75,
            455,
            f"{counts[1]} shared reversals, {counts[2]} additional CFD reversals",
            16,
        )
    label(
        32,
        482,
        "Coordinates in mm from the block centre. Symbols show the sign of U at individual stations.",
        14,
        GRAY,
    )
    return "\n".join([*out, "</g>", "</svg>", ""])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    folder = parser.parse_args().archive
    (folder / "profiles.svg").write_text(
        figure(json.loads((folder / "summary.json").read_text()))
    )
    (folder / "reversal.svg").write_text(sign_map(folder))
