"""Render the same data primitives to PDF and to standalone SVG."""

import csv
import json
from html import escape
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent
RESULTS = HERE.parent / "results"
INK = "#18354b"
GRAY = "#506778"
SOFT = "#d8e3e7"
TEAL = "#00766b"
ORANGE = "#b8481c"
W = 480


def rows(name):
    with (RESULTS / name).open() as f:
        return list(csv.DictReader(f))


class Chart:
    def __init__(self, canvas, y, height, title):
        self.h = height
        self.c = canvas
        self.c.saveState()
        self.c.translate((canvas._pagesize[0] - W) / 2, y)
        self.svg = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="960" height="{height * 2}" viewBox="0 0 480 {height}" font-family="Liberation Sans,Arial,sans-serif"><title>{title}</title><rect width="480" height="{height}" fill="white"/>'
        ]

    def txt(self, x, y, label, size=9, col=INK, anchor="middle", bold=False):
        self.c.setFont("Bold" if bold else "Sans", size)
        self.c.setFillColor(col)
        {
            "start": self.c.drawString,
            "middle": self.c.drawCentredString,
            "end": self.c.drawRightString,
        }[anchor](x, -y, str(label))
        self.svg.append(
            f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size}" fill="{col}" font-weight="{700 if bold else 400}" text-anchor="{anchor}">{escape(str(label))}</text>'
        )

    def line(self, x, y, a, b, col=SOFT, w=0.7):
        self.c.setStrokeColor(col)
        self.c.setLineWidth(w)
        self.c.line(x, -y, a, -b)
        self.svg.append(
            f'<path d="M{x:.2f} {y:.2f}L{a:.2f} {b:.2f}" stroke="{col}" stroke-width="{w}"/>'
        )

    def rect(self, x, y, w, h, col):
        self.c.setFillColor(col)
        self.c.rect(x, -y - h, w, h, stroke=0, fill=1)
        self.svg.append(
            f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" fill="{col}"/>'
        )

    def dot(self, x, y, r, col):
        self.c.setFillColor(col)
        self.c.circle(x, -y, r, stroke=0, fill=1)
        self.svg.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r}" fill="{col}"/>')

    def finish(self, path):
        self.c.restoreState()
        path.write_text("\n".join(self.svg + ["</svg>"]) + "\n")
        return self.h


def geometry(f):
    for x, label, scale in [
        (77, "A   Isolated prism", "80 mm wide"),
        (240, "C   Array", "200 mm cubes"),
        (403, "D   District", "62.5 mm tower width"),
    ]:
        f.txt(x, 11, label, 10, bold=True)
        f.txt(x, 141, scale, 8.5, GRAY)
    f.rect(57, 49, 40, 40, INK)
    for i in [-1, 0, 1]:
        for j in [-1, 0, 1]:
            f.rect(230 + 40 * i, 59 + 40 * j, 20, 20, SOFT if i or j else INK)
    for r in rows("district/buildings.csv"):
        a, b, c, d, h = map(float, r.values())
        if a >= -0.201 and b <= 0.226 and c >= -0.176 and d <= 0.176:
            f.rect(
                403 + (a - 0.0125) * 295,
                69 - d * 295,
                (b - a) * 295,
                (d - c) * 295,
                INK if h > 0.1 else SOFT,
            )
    for x in [155, 325]:
        f.line(x, 3, x, 144)


def wake(f):
    series = []
    for inlet in ("measured", "equilibrium"):
        records = rows(f"building/fine_{inlet}_paired.csv")
        records = [
            r
            for r in records
            if float(r["y"]) == 0 and float(r["z"]) == 0.01 and float(r["x"]) > 0.04
        ]
        xs = sorted({float(r["x"]) for r in records})
        for field in ["U_obs", "U_building"] if inlet == "measured" else ["U_building"]:
            series.append(
                [
                    mean(float(r[field]) for r in records if float(r["x"]) == x)
                    for x in xs
                ]
            )
    f.txt(4, 11, "U (m/s)", 9, anchor="start", bold=True)
    for t in range(-3, 4):
        y = 86 - 19 * t
        f.line(41, y, 465, y, GRAY if not t else SOFT)
        f.txt(33, y + 3, f"{t / 2:g}", 8, GRAY, "end")
    for x in xs:
        f.txt(51 + (x - 0.06) * 2010, 161, round(x * 1000), 8.5)
    f.txt(248, 177, "Distance from building centre along +x (mm)", 9)
    for j, (label, col, x0) in enumerate(
        [
            ("Tunnel", INK, 91),
            ("Measured inlet", TEAL, 184),
            ("Equilibrium inlet", ORANGE, 324),
        ]
    ):
        f.line(x0, 8, x0 + 14, 8, col, 1.8)
        f.txt(x0 + 20, 11, label, 9, col, "start", True)
        prev = None
        for x, v in zip(xs, series[j], strict=True):
            point = (51 + (x - 0.06) * 2010, 86 - 38 * v)
            if prev:
                f.line(*prev, *point, col, 1.65)
            prev = point
            f.dot(*point, 3.2, col)


def advantage(f):
    cases = json.loads((RESULTS / "uncertainty/summary.json").read_text())["case_c"]

    def bar(x0, y, s, case, col):
        x1 = x0 + s * case["min_m_s"]
        x2 = x0 + s * case["max_m_s"]
        f.line(x1, y, x2, y, col, 1.7)
        for x in [x1, x2]:
            f.line(x, y - 4, x, y + 4, col, 1.2)
        f.dot(x0 + s * case["advantage_m_s"], y, 3.1, col)

    f.txt(4, 11, "Centre · wind", 9, bold=True, anchor="start")
    f.txt(282, 11, "Mean advantage of CFD, G (m/s)", 9, bold=True)
    for tick in [-0.05, 0, 0.05, 0.1, 0.15, 0.2, 0.25, 0.3]:
        x = 151 + tick * 1010
        f.line(x, 18, x, 114, GRAY if not tick else SOFT)
        f.txt(x, 125, f"{tick:g}", 8)
    for i, (name, case) in enumerate((n, s) for n, s in cases.items() if s["passed"]):
        y = 27 + i * 19
        f.txt(
            4,
            y + 3,
            name.replace("1D", "D").replace("_", " · ") + "°",
            9,
            anchor="start",
        )
        bar(151, y, 1010, case, TEAL if case["strict_leader"] == "CFD" else ORANGE)
    f.rect(0, 135, 480, 38, "#eff4f5")
    f.txt(7, 150, "D · 22.5° enlarged", 9, anchor="start", bold=True)
    f.txt(7, 163, "Omission range crosses zero", 8, GRAY, "start")
    for i in range(-2, 2):
        x = 361 + 102 * i
        f.line(x, 140, x, 155, GRAY if i == 0 else SOFT)
        f.txt(x, 166, f"{i / 100:g}", 8)
    bar(361, 148, 10200, cases["1D_22.5"], ORANGE)


def podium(f):
    records = rows("interventions/changes.csv")
    palette = ["#045e5b", "#1d9e91", "#aec1c9", "#ec9554", "#ae391b"]
    for ox, angle in [(110, "22.5"), (359, "45")]:
        f.txt(ox, 11, f"Flow angle {angle}°", 10, bold=True)
        f.rect(ox - 28.5, 60.5, 57, 57, SOFT)
        f.rect(ox - 17.8, 71.2, 35.6, 35.6, INK)
        series = [
            r for r in records if r["layout"] == "podium" and r["angle_deg"] == angle
        ]
        peak = max(series, key=lambda r: float(r["delta_m_s"]))
        for r in series:
            x = ox + 570 * float(r["x_m"])
            y = 89 - 570 * float(r["y_m"])
            v = float(r["delta_m_s"])
            col = palette[sum(v >= b for b in (-1, -0.1, 0.1, 1))]
            if r == peak:
                f.dot(x, y, 6.6, INK)
                f.dot(x, y, 5.2, "#ffffff")
            if r["target"] == "1":
                f.rect(x - 4, y - 4, 8, 8, col)
            else:
                f.dot(x, y, 3.9, col)
    for i, label in enumerate(
        ["< −1", "−1 to −0.1", "−0.1 to 0.1", "0.1 to 1", "≥ 1 m/s"]
    ):
        f.dot(29 + 91 * i, 173, 4, palette[i])
        f.txt(37 + 91 * i, 176, label, 9, anchor="start")
    f.line(237, 15, 237, 157)


CHARTS = {
    "geometry": (geometry, 148),
    "wake": (wake, 182),
    "advantage": (advantage, 176),
    "podium": (podium, 182),
}
