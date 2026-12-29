"""Draw the Case C probes without filling unsampled locations."""

import argparse
import csv
import json
import math
from pathlib import Path

from array_case import ARCHIVE, SPEC, direction


def blend(value, limit, change):
    f = min(1.0, abs(value) / limit)
    if change:
        a = (230, 235, 239)
        b = (187, 52, 16) if value >= 0 else (18, 81, 172)
    else:
        a, b = (224, 241, 247), (12, 49, 114)
    return "#" + "".join(
        f"{round(x + (y - x) * f):02x}" for x, y in zip(a, b, strict=True)
    )


def plot(out, change):
    key = "changes" if change else "comparison"
    with (out / f"{key}.csv").open() as f:
        rows = list(csv.DictReader(f))
    cols = ["delta_Vs", "delta_M"] if change else ["Vs", "M"]
    limit = math.ceil(2 * max(abs(float(row[k])) for row in rows for k in cols)) / 2
    checks = json.loads((out / "summary.json").read_text())["numerical"]
    groups = ["1D", "2D"] if change else ["0D", "1D", "2D"]
    size = 220 if change else 172
    w = 100 + 2 * len(groups) * size
    h = 200 + 3 * size
    title = (
        "Effect of adding the centre building"
        if change
        else "Wind speeds at pedestrian height"
    )
    subtitle = (
        "Change from the open centre at the same probe and wind direction"
        if change
        else "Three centre heights at z = 20 mm. Each panel shows the same 120 locations."
    )
    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" font-family="DejaVu Sans,sans-serif" fill="#162e46">',
        f"<title>AIJ Case C · {title}</title>",
        f'<rect width="{w}" height="{h}" fill="white"/>',
    ]

    def label(x, y, s, fs=14, bold=False, anchor="middle"):
        svg.append(
            f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{fs}" font-weight="{700 if bold else 400}">{s}</text>'
        )

    label(22, 34, title, 24, True, "start")
    label(22, 58, subtitle, 14, False, "start")
    for j in range(13):
        v = limit * (j / 6 - 1 if change else j / 12)
        svg.append(
            f'<rect x="{w - 267 + j * 16}" y="14" width="16" height="14" fill="{blend(v, limit, change)}"/>'
        )
    for x, s in [
        (w - 267, f"{-limit:g}" if change else "0"),
        (w - 163, "0" if change else f"{limit / 2:g}"),
        (w - 59, f"{limit:g} m/s"),
    ]:
        label(x, 45, s, 12)
    for g, layout in enumerate(groups):
        left = 82 + 2 * size * g
        label(left + size, 91, layout + (" minus 0D" if change else ""), 17, True)
        for col, heading in enumerate(["Tunnel · Vs", "CFD · |U|"]):
            label(left + size * (col + 0.5), 114, heading, 14)
        for row, theta in enumerate(SPEC["angles_deg"]):
            name = f"{layout}_{theta}"
            y = 121 + row * size
            if g == 0:
                label(40, y + size // 2 - 10, f"{theta}°", 16, True)
                dx, dy = direction(theta)
                svg.append(
                    f'<path d="M-19 0H19M11 -6L19 0L11 6" transform="translate(40 {y + size // 2 + 14}) rotate({math.degrees(math.atan2(-dy, dx)):.1f})" fill="none" stroke="#146767" stroke-width="2.5"/>'
                )
            for col, k in enumerate(cols):
                x = left + col * size
                svg.append(
                    f'<g transform="translate({x + size / 2} {y + size / 2}) scale({(size - 12) / 80})"><rect x="-40" y="-40" width="80" height="80" fill="#f7f9fa"/>'
                )
                for i in (-40, 0, 40):
                    for j in (-40, 0, 40):
                        if (i or j) or layout != "0D":
                            svg.append(
                                f'<rect x="{max(-40, i - 10)}" y="{max(-40, j - 10)}" width="{10 if i else 20}" height="{10 if j else 20}" fill="#9ca9b3"/>'
                            )
                bins = {}
                for r in rows:
                    if r["case"] == name:
                        px = round(float(r["x_m"]) * 100)
                        py = -round(float(r["y_m"]) * 100)
                        color = blend(float(r[k]), limit, change)
                        bins.setdefault(color, []).append(f"M{px} {py}h.01")
                for color, paths in bins.items():
                    svg.append(
                        f'<path d="{"".join(paths)}" stroke="{color}" stroke-width="4.3" stroke-linecap="round"/>'
                    )
                if col and (
                    not checks[name]["passed"]
                    or (change and not checks[f"0D_{theta}"]["passed"])
                ):
                    label(34, -31, "*", 9, True)
                svg.append("</g>")
    label(
        22,
        h - 45,
        "Grey blocks mark building footprints. Arrows show flow direction. An asterisk marks a failed numerical check.",
        13,
        False,
        "start",
    )
    label(
        22,
        h - 20,
        "AIJ Case C · Nonomura et al. · CC BY 4.0   /   UrbanFlowBench · steady RANS · scalar speed versus mean-vector magnitude",
        12,
        False,
        "start",
    )
    (out / f"{key}.svg").write_text("\n".join([*svg, "</svg>"]) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    args = parser.parse_args()
    for change in (True, False):
        plot(args.archive, change)
