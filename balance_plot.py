"""Render the stress constraint and the local stress18 transport budgets."""

import argparse
import json
from html import escape
from pathlib import Path

from balance_data import ARCHIVE


def figure(data):
    dark, teal, orange, grey, grid = (
        "#132e43",
        "#00756c",
        "#b14419",
        "#52657a",
        "#dce4ec",
    )
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1140" height="556" viewBox="0 0 1140 556" role="img">',
        "<title>Incident stress versus ideal parallel flow, and empty-domain transport at the building station</title>",
        '<rect width="1140" height="556" fill="white"/>',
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

    label(32, 40, "Can the approach flow stay unchanged?", 26, bold=True)
    label(
        32,
        70,
        "Case A   /   Empty domain   /   Standard k–ε   /   Archived solutions at iteration 1,600",
        16,
        grey,
    )
    line(32, 90, 1108, 90)
    label(32, 126, "Incident shear stress", 21, bold=True)
    label(32, 153, "Total kinematic shear (m²/s²)", 16, grey)
    points = data["momentum"]["points"]

    def xy(r, key):
        return 95 + 1300 * r["z"], 410 - 1300 * r[key]

    for i in range(5):
        y = 410 - i * 52
        line(95, y, 485, y)
        label(83, y + 5, f"{0.04 * i:.2f}", 14, grey, "end")
    for x in range(0, 301, 50):
        label(95 + 1.3 * x, 432, x, 14, grey, "middle")
    label(290, 457, "Height above floor (mm)", 15, grey, "middle")
    for key, c, dash in (("constant", grey, "7 5"), ("top_zero", orange, "none")):
        line(*xy(points[0], key), *xy(points[-1], key), c, 2.5, dash)
    for r in points:
        x, y = xy(r, "total")
        svg.append(f'<circle cx="{x}" cy="{y}" r="4.6" fill="{teal}" stroke="white"/>')
    label(108, 186, "Tunnel estimate", 15, teal, bold=True)
    line(95, 487, 126, 487, grey, 2.5, "7 5")
    label(134, 492, "Constant fit", 14, grey)
    line(263, 487, 294, 487, orange, 2.5)
    label(302, 492, "Zero-shear top fit", 14, grey)
    line(534, 114, 534, 493)
    label(565, 126, "Turbulence balance at x = 0", 21, bold=True)
    label(565, 153, "stress18   /   % of each equation’s destruction", 16, grey)
    s = data["final"]["stress18"]["all"]
    for x, c, t in [(572, teal, "k"), (650, dark, "ε")]:
        line(x, 184, x + 20, 184, c, 10)
        label(x + 28, 190, t, 18, c, bold=True)
    for i in range(-100, 101, 50):
        x = 904 + 1.5 * i
        line(x, 207, x, 450, grey if i == 0 else grid)
        label(x, 472, i, 14, grey, "middle")
    for i, title in enumerate(
        ["Production", "Destruction", "Net diffusion", "−Advection"]
    ):
        y = 238 + i * 60
        label(565, y + 5, title, 16)
        for j, (k, color) in enumerate([("k", teal), ("epsilon", dark)]):
            r = s[k]
            v = (
                100
                * (
                    r["source"],
                    -r["sink"],
                    r["diff_h"] + r["diff_z"],
                    -r["adv_h"] - r["adv_z"],
                )[i]
            )
            end = 904 + 1.5 * v
            yy = y - 11 + j * 22
            line(904, yy, end, yy, color, 13)
            label(
                end + (6 if v > 0 else -6),
                yy + 5,
                f"{v:+.1f}",
                14,
                color,
                "start" if v > 0 else "end",
            )
    label(
        32,
        532,
        "Left   16 station-averaged estimates including molecular shear.     Right   94 cells, linear face reconstruction, signed contributions.",
        15,
        grey,
    )
    return "\n".join(svg + ["</g>", "</svg>", ""])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    folder = parser.parse_args().archive
    (folder / "budget.svg").write_text(
        figure(json.loads((folder / "summary.json").read_text()))
    )
