"""Generate an offline figure comparing each run with the frozen screening limits."""

import argparse
import json
from html import escape
from pathlib import Path

from development import ARCHIVE, RUNS


def figure(data):
    dark, teal, orange, grey, grid = (
        "#132e43",
        "#00756c",
        "#ad401a",
        "#52657a",
        "#dce4ec",
    )
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1160" height="700" viewBox="0 0 1160 700" role="img">',
        "<title>Five approach flow checks across three inlet distances and two ceiling conditions, with an equal distance comparison for k</title>",
        '<rect width="1160" height="700" fill="white"/>',
        '<g font-family="DejaVu Sans, sans-serif">',
    ]

    def label(x, y, s, size=15, color=dark, anchor="start", bold=False):
        svg.append(
            f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" font-weight="{700 if bold else 400}" fill="{color}">{escape(str(s))}</text>'
        )

    def line(x, y, x2, y2, color=grid, w=1):
        svg.append(
            f'<line x1="{x}" y1="{y}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="{w}"/>'
        )

    label(32, 42, "Does moving the inlet preserve the approach flow?", 27, bold=True)
    label(
        32,
        72,
        "Case A   /   Empty domain   /   Maximum absolute departures (%)   /   Each bar uses the scale of its column",
        16,
        grey,
    )
    line(32, 94, 1128, 94)
    label(32, 133, "Ceiling", 15, bold=True)
    label(162, 133, "Inlet", 15, bold=True)
    names = list(RUNS)
    for i, name in enumerate(names):
        y = 177 + 37 * i
        dist, top = RUNS[name]
        label(32, y, "Symmetry" if top == "symmetryPlane" else "Smooth wall", 15)
        label(162, y, f"{dist:.2f} m")
    line(32, 265, 1128, 265)
    for j, (metric, q) in enumerate(
        [
            ("drift_pct", "U"),
            ("drift_pct", "k"),
            ("drift_pct", "epsilon"),
            ("tunnel_pct", "U"),
            ("tunnel_pct", "k"),
        ]
    ):
        x = 258 + 177 * j
        limit = data["limits"][metric][q]
        title = ("Drift in " if metric == "drift_pct" else "Tunnel error in ") + (
            "ε" if q == "epsilon" else q
        )
        label(x, 122, title, 15, bold=True)
        label(x, 143, f"Limit {limit}%", 14, grey)
        values = [data["runs"][n][metric][q] for n in names]
        scale = 91 / max([limit, *values])
        for i, v in enumerate(values):
            y = 172 + 37 * i
            col = orange if v > limit else teal
            line(x, y, x + v * scale, y, col, 11)
            label(x + 153, y + 5, f"{v:.2f}", 15, col, "end", True)
        line(x + scale * limit, 158, x + scale * limit, 370, dark, 2)
    for x, col, title in [(32, teal, "Within limit"), (205, orange, "Above limit")]:
        line(x, 399, x + 26, 399, col, 11)
        label(x + 36, 404, title, 15, grey)
    line(392, 389, 392, 409, dark, 2)
    label(404, 404, "Limit for each column", 15, grey)
    if all(
        not data["runs"][n]["checks"]["residual"] for n in names if n.startswith("wall")
    ):
        label(
            1128,
            404,
            "All smooth-wall runs failed the Uy residual check.",
            15,
            orange,
            "end",
            True,
        )
    line(32, 427, 1128, 427)
    label(
        32, 461, "What changes when the flow travels the same distance?", 21, bold=True
    )
    label(
        32,
        490,
        "Largest difference in k from the 0.84 m reference with the same ceiling, across 17 heights",
        16,
        grey,
    )
    controls = data["distance_control"]

    def change(n, key):
        return controls[n][key]["k"]["absolute_pct"]

    high = max(change(n, k) for n in controls for k in ("fixed_x", "fixed_fetch"))
    scale = 315 / high if high else 0
    for j, (key, title) in enumerate(
        [
            ("fixed_x", "At the building location"),
            ("fixed_fetch", "After 0.84 m of travel"),
        ]
    ):
        x = 257 + 452 * j
        label(x, 521, title, 15, bold=True)
        for i, n in enumerate(controls):
            y = 548 + i * 33
            if j == 0:
                d, ceiling = RUNS[n]
                label(
                    32,
                    y + 5,
                    ("Symmetry" if ceiling == "symmetryPlane" else "Smooth wall")
                    + f"   {d:.2f} m",
                )
            v = change(n, key)
            line(x, y, x + v * scale, y, dark if j == 0 else teal, 10)
            label(
                x + 405,
                y + 5,
                (f"{v:.6f}%" if v < 0.001 else f"{v:.3g}%"),
                15,
                dark,
                "end",
                True,
            )
    label(
        32,
        681,
        "The lower panels share a scale. Very small differences can be narrower than a pixel.",
        14,
        grey,
    )
    return "\n".join(svg + ["</g>", "</svg>", ""])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    folder = parser.parse_args().archive
    (folder / "comparison.svg").write_text(
        figure(json.loads((folder / "summary.json").read_text()))
    )
