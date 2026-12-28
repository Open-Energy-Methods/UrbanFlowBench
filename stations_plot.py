"""Generate the v0.3.5 primary-case comparison without plotting dependencies."""

import argparse
import csv
import itertools
from html import escape
from pathlib import Path

from stations import ARCHIVE, PLAN


def figure(archive):
    with (archive / "profiles.csv").open() as stream:
        rows = [
            r
            for r in csv.DictReader(stream)
            if r["case"] == PLAN["primary"] and r["field"] == "k"
        ]
    if [float(r["z_m"]) for r in rows] != PLAN["heights_m"]:
        raise ValueError("Missing or unordered k profiles")
    dark, teal, orange, grey, grid = (
        "#132e43",
        "#00756c",
        "#ad401a",
        "#52657a",
        "#dce4ec",
    )
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1140" height="586" viewBox="0 0 1140 586" role="img">',
        "<title>Simulated turbulent kinetic energy rises downstream at 20 mm and falls at 160 mm. Both averages fall below the tunnel reference.</title>",
        '<rect width="1140" height="586" fill="white"/>',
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
        32, 40, "A three-station average can hide changes along the flow", 26, bold=True
    )
    label(
        32,
        70,
        "Case A   /   Empty domain   /   stress18   /   Turbulent kinetic energy k (m²/s²)",
        16,
        grey,
    )
    for i, (name, col, dash) in enumerate(
        [
            ("Simulated at each station", teal, "none"),
            ("Simulation average", dark, "8 4"),
            ("Tunnel average", orange, "none"),
        ]
    ):
        x = 33 + i * 350
        line(x, 105, x + 37, 105, col, 3, dash)
        label(x + 48, 110, name, 16, col)
    line(32, 131, 1108, 131)
    line(570, 150, 570, 515)
    for j, height in enumerate((0.02, 0.16)):
        r = next(r for r in rows if float(r["z_m"]) == height)
        offset = 35 + 550 * j
        label(
            offset,
            170,
            ("20 mm above the floor", "160 mm at roof height")[j],
            21,
            bold=True,
        )
        a = offset + 62
        b = a + 375

        def ordinate(v):
            return 440 - (v - 0.2) * 480

        for n in range(2, 8):
            y = ordinate(n / 10)
            line(a, y, b, y)
            label(a - 12, y + 5, f"{n / 10:.1f}", 14, grey, "end")
        for key, col, dash in (("observed", orange, "none"), ("mean", dark, "8 4")):
            v = float(r[key])
            y = ordinate(v)
            line(a, y, b, y, col, 2.4, dash)
            label(b + 15, y + 5, f"{v:.3f}", 14, col, bold=True)
        pts = [
            (a + 187.5 * i, ordinate(float(r[k])))
            for i, k in enumerate(("upstream", "centre", "downstream"))
        ]
        for p, q in itertools.pairwise(pts):
            line(*p, *q, teal, 3)
        for (x, y), name in zip(pts, ("−320", "0", "+320"), strict=True):
            svg.append(
                f'<circle cx="{x}" cy="{y}" r="6.5" fill="{teal}" stroke="white" stroke-width="1.5"/>'
            )
            label(x, 465, name, 15, grey, "middle")
        label((a + b) / 2, 491, "Streamwise position (mm)", 15, grey, "middle")
        label(
            offset,
            531,
            f"End to end   {float(r['end_change_pct']):+.2f}%",
            16,
            teal,
            bold=True,
        )
        label(
            offset + 230,
            531,
            f"Mean vs centre   {float(r['mean_shift_pct']):+.2f}%",
            16,
            dark,
            bold=True,
        )
    label(
        32,
        569,
        "Both changes use the centre value as denominator. Only the tunnel average is available at each height.",
        16,
        grey,
    )
    return "\n".join(svg + ["</g>", "</svg>", ""])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    folder = parser.parse_args().archive
    (folder / "comparison.svg").write_text(figure(folder))
