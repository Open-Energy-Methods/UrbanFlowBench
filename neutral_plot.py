"""Render centre k profiles and the two distinct sets of comparisons."""

import argparse
import csv
import json
from html import escape
from pathlib import Path

from neutral import ARCHIVE, RUNS


def figure(folder):
    report = json.loads((folder / "summary.json").read_text())
    with (folder / "profiles.csv").open() as stream:
        rows = list(csv.DictReader(stream))
    dark, teal, orange, grey, grid = (
        "#132e43",
        "#00756c",
        "#ad401a",
        "#52657a",
        "#dce4ec",
    )
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1170" height="600" viewBox="0 0 1170 600" role="img">',
        "<title>Centre-plane turbulent kinetic energy against the tunnel data and maximum errors for all seven neutral-layer tests</title>",
        '<rect width="1170" height="600" fill="white"/>',
        '<g font-family="DejaVu Sans, sans-serif">',
    ]

    def label(x, y, s, size=15, color=dark, anchor="start", bold=False):
        svg.append(
            f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" font-weight="{700 if bold else 400}" fill="{color}">{escape(str(s))}</text>'
        )

    def line(x, y, x2, y2, color=grid, w=1, dash="none"):
        svg.append(
            f'<line x1="{x}" y1="{y}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="{w}" stroke-dasharray="{dash}"/>'
        )

    label(
        32, 42, "Can a steady log layer reproduce the tunnel turbulence?", 26, bold=True
    )
    label(
        32,
        74,
        "Case A   /   Empty domain   /   1,600 iterations   /   Unchanged acceptance limits",
        16,
        grey,
    )
    line(32, 93, 1138, 93)
    label(32, 126, "Turbulent kinetic energy at x = 0", 20, bold=True)
    label(32, 154, "Height (mm)", 15, grey)

    def px(k):
        return 84 + (k - 0.1) * 650

    def py(z):
        return 454 - z * 910

    for i in range(7):
        y = py(i * 0.05)
        label(73, y + 5, i * 50, 14, grey, "end")
        line(84, y, 474, y)
        label(px((i + 1) / 10), 476, f"{(i + 1) / 10:.1f}", 14, grey, "middle")
    label(279, 500, "k (m²/s²)", 15, grey, "middle")
    for j, (name, key, color, legend, dash) in enumerate(
        [
            ("logMatched", "k", dark, "logMatched", "none"),
            ("stressMatched", "k", teal, "stressMatched", "6 3"),
            ("stressMatched", "k_obs", orange, "Tunnel", "none"),
        ]
    ):
        points = [
            (px(float(r[key])), py(float(r["z_m"]))) for r in rows if r["case"] == name
        ]
        coords = " ".join(f"{x:.3f},{y:.3f}" for x, y in points)
        svg.append(
            f'<polyline points="{coords}" fill="none" stroke="{color}" stroke-width="2.5" stroke-dasharray="{dash}"/>'
        )
        if key == "k_obs":
            for x, y in points:
                svg.append(f'<circle cx="{x}" cy="{y}" r="3.5" fill="{color}"/>')
        x = (32, 179, 357)[j]
        line(x, 530, x + 23, 530, color, 3, dash)
        label(x + 30, 535, legend, 14, color, bold=True)
    line(506, 115, 506, 542)
    label(533, 126, "Maximum absolute error (%)", 20, bold=True)
    label(
        533,
        153,
        "Drift uses the inlet target. Tunnel errors use the measured profile.",
        15,
        grey,
    )
    label(533, 193, "Case", 15, bold=True)
    names = list(RUNS)
    for i, name in enumerate(names):
        y = 258 + i * 36 + (12 if i >= 4 else 0)
        label(533, y, name, 15, bold=name.endswith("Matched"))
        if not report["runs"][name]["checks"]["residual"]:
            label(665, y, "*", 16, orange, bold=True)
    line(533, 386, 1138, 386)
    for i, (metric, key, title) in enumerate(
        [
            ("drift_pct", "U", "U drift"),
            ("drift_pct", "k", "k drift"),
            ("drift_pct", "epsilon", "ε drift"),
            ("tunnel_pct", "U", "U tunnel"),
            ("tunnel_pct", "k", "k tunnel"),
        ]
    ):
        x = 721 + i * 92
        label(x, 193, title, 15, dark, "middle", True)
        limit = report["limits"][metric][key]
        label(x, 215, f"≤ {limit}%", 14, grey, "middle")
        for j, name in enumerate(names):
            v = report["runs"][name][metric][key]
            y = 258 + j * 36 + (12 if j >= 4 else 0)
            label(x, y, f"{v:.2f}", 16, teal if v <= limit else orange, "middle", True)
    line(533, 227, 1138, 227)
    label(533, 535, "Within limit", 15, teal, bold=True)
    label(675, 535, "Above limit", 15, orange, bold=True)
    if any(not r["checks"]["residual"] for r in report["runs"].values()):
        label(820, 535, "* Residual check failed", 15, grey)
    line(32, 553, 1138, 553)
    label(
        32,
        582,
        "Matched cases use the adjusted ε equation and wall treatment. Only the log-law series imposes shear at the top after its baseline.",
        15,
        grey,
    )
    return "\n".join(svg + ["</g>", "</svg>", ""])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    folder = parser.parse_args().archive
    (folder / "comparison.svg").write_text(figure(folder))
