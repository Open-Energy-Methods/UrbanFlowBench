"""Show checkpoint stability and the last measured wake station side by side."""

import argparse
import csv
import json
from pathlib import Path
from statistics import mean

import building_report as base
from diagnostics import ARCHIVE

INK = "#142e43"
MUTED = "#4d6576"
RUST = "#a33b17"
GREEN = "#00665f"
NAMES = [
    ("kOmegaSST", "SST reference"),
    ("relaxed", "SST lower relaxation"),
    ("upwind", "SST first-order upwind"),
    ("kEpsilon", "Standard k–ε reference"),
    ("lower", "Standard k–ε finer z"),
]


def figure(folder):
    data = json.loads((folder / "summary.json").read_text())
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1160" height="592" viewBox="0 0 1160 592">',
        "<title>Case A solver stability and downstream flow direction</title>",
        "<desc>Maximum absolute change in streamwise velocity over 181 points between iterations. The right panel shows final U at 260 mm downstream of the building centre and 10 mm above the floor.</desc>",
        '<rect width="100%" height="100%" fill="white"/><g font-family="DejaVu Sans,sans-serif">',
    ]

    def text(x, y, t, size=15, c=INK, bold=False, anchor="start"):
        svg.append(
            f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" fill="{c}" font-weight="{700 if bold else 400}">{t}</text>'
        )

    def line(x, y, w, h, c="#d7e3ea", stroke=1):
        svg.append(
            f'<path d="M{x} {y} l{w} {h}" stroke="{c}" stroke-width="{stroke}" fill="none"/>'
        )

    text(
        32, 43, "Does a steadier solution get the wake direction right?", 27, bold=True
    )
    text(
        32,
        73,
        "Case A   /   Building runs   /   Numerical checks include all velocity components, turbulence, residuals and flux",
        16,
        MUTED,
    )
    text(32, 121, "Configuration", 17, bold=True)
    text(264, 121, "Peak change in U  (% of roof-height speed)", 17, bold=True)
    text(773, 121, "Final U at x = 260 mm  (m/s)", 17, bold=True)
    for i, t in enumerate(("200–400", "400–600", "600–800", "800–1000")):
        text(319 + 114 * i, 153, t, 14, MUTED, False, "middle")
    text(32, 153, "Building checks", 14, MUTED)
    text(773, 153, "Centreline, 10 mm above the floor", 14, MUTED)
    vals = [data["pairs"][m]["wake_U"][-1][1] for m, _ in NAMES]
    tunnel = mean(row[4] for row in base.OBS[(0.26, 0.0, 0.01)])
    radius = max(2, 1 + int(max(map(abs, [tunnel, *vals]))))
    scale = 163 / radius
    for tick in range(-radius, radius + 1):
        x = 935 + scale * tick
        line(x, 184, 0, 292, "#7893a3" if not tick else "#d7e3ea")
        text(x, 176, str(tick), 13, MUTED, False, "middle")
    obs = 935 + scale * tunnel
    svg.append(
        f'<path d="M{obs} 184 v292" stroke="{GREEN}" stroke-width="2" stroke-dasharray="4 4"/>'
    )
    text(obs, 500, f"Tunnel +{tunnel:.2f}", 14, GREEN, True, "middle")
    for j, ((model, label), u) in enumerate(zip(NAMES, vals, strict=True)):
        run = data["runs"][model + "_building"]
        y = 208 + 60 * j
        text(32, y, label, 16, bold=True)
        passed = run["passed"]
        text(
            32, y + 21, "Passed" if passed else "Failed", 14, GREEN if passed else RUST
        )
        for i, k in enumerate(("400", "600", "800", "1000")):
            x = 264 + 114 * i
            pct = 100 * run["intervals"][k]["peak"]
            fill, color = ("#d7eeeb", GREEN) if pct <= 1 else ("#fce5d8", RUST)
            value = "&lt;0.01" if pct < 0.01 else f"{pct:.2f}"
            svg.append(
                f'<rect x="{x}" y="{y - 16}" width="110" height="47" rx="4" fill="{fill}"/>'
            )
            text(x + 55, y + 13, value, 16, color, True, "middle")
        pos = 935 + scale * u
        line(935, y + 7, scale * u, 0, INK, 3)
        svg.append(f'<circle cx="{pos:.1f}" cy="{y + 7}" r="5" fill="{INK}"/>')
        text(
            pos + (-10 if u < 0 else 10),
            y + 12,
            f"{u:+.2f}",
            14,
            INK,
            True,
            "end" if u < 0 else "start",
        )
    line(32, 515, 1096, 0)
    text(
        32,
        544,
        "Teal cells meet the 1% U change limit. Only the last interval enters the numerical decision. Each interval covers 200 iterations.",
        15,
    )
    text(
        32,
        570,
        "Negative U indicates reverse flow. The dashed line marks the tunnel mean. Solver iterations have no physical time scale.",
        15,
        MUTED,
    )
    return "\n".join([*svg, "</g></svg>", ""])


def profiles(folder):
    """Separate the prescribed k profile from subsequent change in the empty box."""
    with (folder / "approach.csv").open() as f:
        rows = list(csv.DictReader(f))
    colors = ("#182f43", "#a04416", "#007572")
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1110" height="586" viewBox="0 0 1110 586">',
        "<title>Measured, imposed and transported k profiles at 17 tunnel levels</title>",
        '<rect width="100%" height="100%" fill="white"/><g font-family="DejaVu Sans,sans-serif">',
    ]

    def text(x, y, t, size=15, c=INK, bold=False, anchor="start"):
        svg.append(
            f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" fill="{c}" font-weight="{700 if bold else 400}">{t}</text>'
        )

    def line(x, y, w, h, c="#d7e3ea", stroke=1, dash="none"):
        svg.append(
            f'<path d="M{x} {y} l{w} {h}" stroke="{c}" stroke-width="{stroke}" stroke-dasharray="{dash}" fill="none"/>'
        )

    text(32, 40, "Where does the turbulence profile change?", 26, bold=True)
    text(
        32,
        69,
        "Empty domain   /   Standard k–ε   /   Each curve connects the same 17 heights",
        16,
        MUTED,
    )
    text(32, 106, "Tunnel", 15, colors[0], True)
    text(145, 106, "14 lower cells", 15, colors[1], True)
    text(308, 106, "28 lower cells", 15, colors[2], True)
    line(545, 100, 43, 0, MUTED, 2, "5 4")
    text(600, 106, "Imposed inlet")
    line(807, 100, 43, 0, MUTED, 2.5)
    text(865, 106, "At building centre")
    for left, title, variants in [
        (86, "Measured inlet", ("kEpsilon", "lower")),
        (619, "Equilibrium inlet", ("equilibrium", "equilibriumLower")),
    ]:
        text(left, 151, title, 19, bold=True)
        for t in range(0, 301, 50):
            line(left, 470 - t, 430, 0)
            text(left - 10, 475 - t, str(t), 14, MUTED, anchor="end")
        for tick in range(9):
            x = left + 430 * tick / 8
            line(x, 170, 0, 300)
            text(x, 495, f"{tick / 10:.1f}", 14, MUTED, anchor="middle")
        text(left + 215, 523, "Turbulent kinetic energy k (m²/s²)", 15, anchor="middle")
        svg.append(
            f'<text transform="translate({left - 52},320) rotate(-90)" text-anchor="middle" fill="{MUTED}" font-size="15">Height (mm)</text>'
        )
        for key in ("k_inlet", "k_empty", "k_obs"):
            for i, var in enumerate(variants, 1):
                obs = key == "k_obs"
                if obs and i > 1:
                    continue
                points = [
                    (left + 430 * float(r[key]) / 0.8, 470 - 1000 * float(r["z_m"]))
                    for r in rows
                    if r["variant"] == var
                ]
                if len(points) != 17 or not all(
                    left <= x <= left + 430 for x, _ in points
                ):
                    raise ValueError("Check profile plot range")
                coords = " ".join(f"{x:.2f},{y:.2f}" for x, y in points)
                color = colors[0 if obs else i]
                dash = "5 4" if key == "k_inlet" else "none"
                if not obs:
                    svg.append(
                        f'<polyline points="{coords}" fill="none" stroke="{color}" stroke-width="2.4" stroke-dasharray="{dash}"/>'
                    )
                else:
                    for x, y in points:
                        svg.append(
                            f'<circle cx="{x:.2f}" cy="{y:.2f}" r="3.6" fill="{color}" stroke="white" stroke-width="0.9"/>'
                        )
    text(
        32,
        565,
        "The tunnel points inform the measured inlet. Overlapping dashed lines indicate similar imposed values on the two grids.",
        15,
        MUTED,
    )
    return "\n".join([*svg, "</g></svg>", ""])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    folder = parser.parse_args().archive
    (folder / "comparison.svg").write_text(figure(folder))
    (folder / "profiles.svg").write_text(profiles(folder))
