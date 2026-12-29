"""Case D plan views and instrument checks, using archived samples only."""

import argparse
import csv
import json
import math
from html import escape
from pathlib import Path

from district import ARCHIVE, BOXES, SPEC

INK = "#122d44"
MUTED = "#465f71"
TEAL = "#007469"
ORANGE = "#b34218"


class Drawing:
    def __init__(self, width, height, title):
        self.items = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" font-family="DejaVu Sans,sans-serif" fill="{INK}">',
            f"<title>{escape(title)}</title>",
            '<rect width="100%" height="100%" fill="white"/>',
        ]

    def label(self, x, y, text, size=14, color=INK, bold=False, anchor="start"):
        self.items.append(
            f'<text x="{x:.2f}" y="{y:.2f}" fill="{color}" font-size="{size}" font-weight="{700 if bold else 400}" text-anchor="{anchor}">{escape(str(text))}</text>'
        )

    def rect(self, x, y, w, h, fill):
        self.items.append(
            f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" fill="{fill}"/>'
        )

    def save(self, path):
        path.write_text("\n".join([*self.items, "</svg>"]) + "\n")


def color(v, limit, signed):
    if signed:
        lo = (238, 239, 235)
        hi = (176, 57, 15) if v >= 0 else (24, 69, 166)
    else:
        lo = (221, 245, 242)
        hi = (0, 67, 86)
    f = min(1.0, abs(v) / limit)
    return "#" + "".join(
        f"{round(x + f * (y - x)):02x}" for x, y in zip(lo, hi, strict=True)
    )


def legend(fig, x, y, limit, signed):
    for j in range(25):
        f = j / 12 - 1 if signed else j / 24
        fig.rect(x + 8 * j, y, 8, 12, color(limit * f, limit, signed))
    for j, v in enumerate((-limit, 0, limit) if signed else (0, limit / 2, limit)):
        fig.label(x + 100 * j, y + 29, f"{v:g}", 12, MUTED, anchor="middle")


def plan(fig, x, y):
    # The window is centred at x=12.5 mm, between the outermost probe columns.
    fig.rect(x - 162.5, y - 125, 350, 250, "#f3f6f7")
    for a, b, c, d, h in BOXES:
        left = max(-162.5, a * 1000)
        right = min(187.5, b * 1000)
        bottom = max(-125, c * 1000)
        top = min(125, d * 1000)
        if right > left and top > bottom:
            fig.rect(
                x + left,
                y - top,
                right - left,
                top - bottom,
                "#7890a0" if h > 0.1 else "#c6d0d6",
            )


def records(file):
    with file.open() as stream:
        return [{k: float(v) for k, v in row.items()} for row in csv.DictReader(stream)]


def speed_map(out, summary):
    rows = records(out / "thermistor.csv")
    fig = Drawing(1190, 1030, "Case D · Pedestrian speeds and differences")
    fig.label(25, 34, "Wind around the tower", 27, bold=True)
    fig.label(
        25, 60, "Case D  /  5 mm above ground  /  66 locations per direction", 15, MUTED
    )
    limit = math.ceil(max(max(r["Vs"], r["M"]) for r in rows))
    span = math.ceil(max(abs(r["M_minus_Vs"]) for r in rows))
    for x, label, scale, signed in [
        (650, "Speed", limit, False),
        (940, "Difference", span, True),
    ]:
        fig.label(x, 22, label + " (m/s)", 13, bold=True)
        legend(fig, x, 31, scale, signed)
    for col, heading in enumerate(
        [
            "Thermistor · scalar speed",
            "CFD · mean vector magnitude",
            "CFD minus thermistor",
        ]
    ):
        fig.label(260 + 368 * col, 102, heading, 17, bold=True, anchor="middle")
    for j, t in enumerate(SPEC["angles_deg"]):
        y = 248 + j * 275
        flag = (
            ""
            if all(
                summary["checks"][f"{layout}_{t}"]["passed"]
                for layout in SPEC["layouts"]
            )
            else "*"
        )
        fig.label(42, y + 32, f"{t}°{flag}", 14, bold=True, anchor="middle")
        fig.items.append(
            f'<path d="M-19 0H19M11 -6L19 0L11 6" transform="translate(42 {y - 8}) rotate({-t})" stroke="{TEAL}" stroke-width="2.8" fill="none"/>'
        )
        for col, key in enumerate(["Vs", "M", "M_minus_Vs"]):
            x = 247.5 + 368 * col
            plan(fig, x, y)
            for r in rows:
                if r["angle_deg"] != t:
                    continue
                px = x + 1000 * r["x_m"]
                py = y - 1000 * r["y_m"]
                shade = color(r[key], span if col == 2 else limit, col == 2)
                fig.items.append(
                    f'<circle cx="{px:g}" cy="{py:g}" r="8" fill="{shade}" stroke="#587182" stroke-width=".55"><title>ID {int(r["id"])} · {r[key]:.3f} m/s</title></circle>'
                )
    fig.label(
        25,
        953,
        "The dark square marks the tower. Blue means the model gave a lower speed than the thermistor, orange a higher speed.",
        15,
    )
    fig.label(
        25,
        979,
        "Arrows show flow direction. An asterisk marks a failed district or empty control check. Each panel spans 350 × 250 mm.",
        14,
        MUTED,
    )
    fig.label(
        25,
        1008,
        "UrbanFlowBench   /   AIJ Case D · Tominaga, Kikumoto and Okaze · CC BY 4.0",
        13,
        MUTED,
    )
    fig.save(out / "speeds.svg")


def wire_map(out, summary):
    rows = records(out / "wire.csv")
    fig = Drawing(
        1060, 730, "Case D · Split-fibre and modelled velocities at 0 degrees"
    )
    fig.label(28, 38, "Which way does the wind turn?", 26, bold=True)
    fig.label(
        28,
        66,
        "0° inflow along +x   /   33 split-fibre locations   /   arrows show horizontal velocity at 5 mm",
        15,
        MUTED,
    )
    length = max(
        math.hypot(r["U" + suffix], r["V" + suffix])
        for r in rows
        for suffix in ("", "_cfd")
    )
    scale = 30 / length
    for j, (suffix, heading) in enumerate(
        [("", "Split-fibre measurement"), ("_cfd", "Steady RANS")]
    ):
        x = 253 + 506 * j
        y = 287
        fig.label(x + 17, 111, heading, 18, bold=True, anchor="middle")
        fig.items.append(f'<g transform="translate({x} {y}) scale(1.35)">')
        plan(fig, 0, 0)
        fig.items.append("</g>")
        for r in rows:
            u, v = r["U" + suffix], r["V" + suffix]
            a = x + 1350 * r["x_m"]
            b = y - 1350 * r["y_m"]
            dx, dy = u * scale, -v * scale
            stroke = TEAL if u >= 0 else ORANGE
            angle = math.degrees(math.atan2(dy, dx))
            l = math.hypot(dx, dy)
            head = min(5, 0.45 * l)
            fig.items.append(
                f'<g transform="translate({a:.2f} {b:.2f}) rotate({angle:.3f})" fill="{stroke}"><title>ID {int(r["id"])} · U {u:.3f}, V {v:.3f} m/s</title><circle r="2.3"/><path d="M0 0H{l:.3f}m{-head:.3f} {-head * 0.65:.3f}L{l:.3f} 0l{-head:.3f} {head * 0.65:.3f}" stroke="{stroke}" stroke-width="2" fill="none"/></g>'
            )
    fig.label(35, 488, "Positive U", 14, TEAL, True)
    fig.label(146, 488, "Negative U", 14, ORANGE, True)
    fig.items.append(
        f'<path d="M290 483h{3 * scale:.3f}" stroke="{INK}" stroke-width="3"/>'
    )
    fig.label(302 + 3 * scale, 488, "3 m/s", 14)
    flags = [
        label
        for layout, label in [("district", "district"), ("empty", "empty control")]
        if not summary["checks"][f"{layout}_0"]["passed"]
    ]
    fig.label(
        1025,
        488,
        "Failed numerical checks · " + (", ".join(flags) if flags else "none"),
        14,
        MUTED,
        anchor="end",
    )
    fig.label(35, 536, "Mean speed at the same 33 points", 17, bold=True)
    data = summary["common"]
    for j, (key, label, fill) in enumerate(
        [
            ("mean_thermistor", "Thermistor · scalar speed", INK),
            ("mean_wire_M", "Split fibre · vector magnitude", TEAL),
            ("mean_model_M", "CFD · vector magnitude", "#4974ad"),
        ]
    ):
        value = data[key]
        width = (
            526
            * value
            / max(data["mean_thermistor"], data["mean_wire_M"], data["mean_model_M"])
        )
        y = 557 + j * 37
        fig.label(35, y + 15, label, 15)
        fig.rect(313, y, width, 19, fill)
        fig.label(325 + width, y + 15, f"{value:.3f} m/s", 14, fill, True)
    fig.label(
        35,
        684,
        "Bars use all three velocity components for vector magnitudes. Only observed split-fibre locations are plotted above.",
        14,
        MUTED,
    )
    fig.label(
        35,
        710,
        "UrbanFlowBench   /   AIJ Case D · Tominaga, Kikumoto and Okaze · CC BY 4.0",
        13,
        MUTED,
    )
    fig.save(out / "wire.svg")


def layout_map(out):
    from district_report import instruments

    points, wire, therm = instruments()
    fig = Drawing(1120, 565, "Case D · geometry and measurement masks")
    fig.label(25, 36, "One tower, 82 low buildings", 25, bold=True)
    fig.label(25, 64, "District footprint  /  1.40 × 1.35 m at model scale", 15, MUTED)
    for a, b, c, d, h in BOXES:
        fig.rect(
            250 + 300 * a,
            295 - 300 * d,
            300 * (b - a),
            300 * (d - c),
            INK if h > 0.1 else "#bccbd3",
        )
    fig.items.append(
        f'<rect x="201.25" y="257.5" width="105" height="75" fill="none" stroke="{TEAL}" stroke-width="2.5"/>'
    )
    fig.label(496, 37, "Pedestrian probes", 23, bold=True)
    fig.label(
        496, 63, "View around the tower  /  z = 5 mm  /  wind along +x at 0°", 15, MUTED
    )
    fig.items.append('<g transform="translate(775 295) scale(1.65)">')
    plan(fig, 0, 0)
    fig.items.append("</g>")
    for i, (x, y, _) in points.items():
        px = 775 + 1650 * x
        py = 295 - 1650 * y
        shade = TEAL if i in wire else "#3661ba" if i in therm[0] else "#ffffff"
        edge = shade if i in therm[0] else MUTED
        fig.items.append(
            f'<circle cx="{px:g}" cy="{py:g}" r="7" stroke="{edge}" stroke-width="1.5" fill="{shade}"><title>ID {i}</title></circle>'
        )
    fig.label(775, 292, "Tower", 15, "white", True, "middle")
    fig.label(775, 313, "250 mm", 14, "white", False, "middle")
    fig.label(35, 524, "Green box shows the detail at right", 14, TEAL, True)
    fig.label(35, 548, "+x points right and +y points up", 14, MUTED)
    fig.label(510, 529, "Both sensors · 33", 14, TEAL, True)
    fig.label(696, 529, "Thermistor only · 33", 14, "#3661ba", True)
    fig.label(895, 529, "Unmeasured · 12", 14, MUTED, True)
    fig.label(
        510,
        551,
        "0° coverage   /   AIJ Case D · Tominaga, Kikumoto and Okaze · CC BY 4.0",
        12,
        MUTED,
    )
    fig.save(out / "layout.svg")


def plot(out=ARCHIVE):
    layout_map(out)
    summary = json.loads((out / "summary.json").read_text())
    speed_map(out, summary)
    wire_map(out, summary)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    plot(parser.parse_args().archive)
