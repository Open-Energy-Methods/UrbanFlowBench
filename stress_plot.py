"""Render inlet qualification and signed profile errors from the offline scores."""

import argparse
import csv
import json
from pathlib import Path

from stress import ARCHIVE

INK = "#142e43"
MUTED = "#4d6576"
RUST = "#a23819"
TEAL = "#05645d"


def figure(folder):
    report = json.loads((folder / "decision.json").read_text())
    lim = report["limits"]
    candidate = report["candidate"]
    with (folder / "profiles.csv").open() as stream:
        samples = [row for row in csv.DictReader(stream) if row["case"] == candidate]
    if len(samples) != 17:
        raise ValueError("Incomplete profile")
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="650" viewBox="0 0 1120 650">',
        "<title>Inlet qualification against the frozen Case A limits</title>",
        "<desc>Peak drift and reconstruction errors for six empty domains, followed by signed velocity and turbulent energy errors at 17 heights for the primary candidate.</desc>",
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

    text(32, 40, "Can the empty domain preserve the approach flow?", 26, bold=True)
    text(
        32,
        68,
        "Peak absolute errors in percent   /   Teal meets the limit   /   Rust exceeds it   /   The asterisk marks the candidate",
        15,
        MUTED,
    )
    text(32, 108, "Run", 16, bold=True)
    line(32, 119, 150, 0)
    for x, label, w in [
        (199, "Profile drift", 396),
        (615, "Tunnel reconstruction", 264),
        (900, "Numerics", 178),
    ]:
        text(x + w / 2, 108, label, 16, INK, True, "middle")
        line(x, 119, w, 0)
    cols = []
    for group, x in [("drift_pct", 199), ("tunnel_pct", 615)]:
        for i, (key, value) in enumerate(lim[group].items()):
            label = "ε" if key == "epsilon" else key
            text(
                x + i * 132 + 66,
                142,
                f"{label} ≤ {value:g}%",
                14,
                MUTED,
                False,
                "middle",
            )
            cols.append((x + i * 132, group, key, value))
    text(989, 142, "All checks", 14, MUTED, False, "middle")
    for j, (name, r) in enumerate(report["runs"].items()):
        y = 169 + j * 33
        text(
            32,
            y + 5,
            name + (" *" if name == candidate else ""),
            16,
            INK,
            name == candidate,
        )
        for x, group, key, limit in cols:
            v = r[group][key]
            bg, c = ("#d7eeeb", TEAL) if v <= limit else ("#fce5d8", RUST)
            svg.append(
                f'<rect x="{x}" y="{y - 15}" width="130" height="30" fill="{bg}"/>'
            )
            text(x + 65, y + 5, f"{v:.2f}", 15, c, True, "middle")
        passed = all(r["checks"][k] for k in ("flux", "stationarity", "residual"))
        text(
            989,
            y + 5,
            "Pass" if passed else "Fail",
            15,
            TEAL if passed else RUST,
            True,
            "middle",
        )
    line(32, 370, 1046, 0)
    text(
        32,
        400,
        f"{candidate}   /   Signed error in the empty domain at x = y = 0",
        19,
        bold=True,
    )
    for left, key, label in [
        (84, "U", "Mean velocity U"),
        (644, "k", "Turbulent kinetic energy k"),
    ]:
        text(left, 433, label, 16, bold=True)
        for pct in (-40, -20, 0, 20):
            y = 498 - pct * 2.35
            line(left, y, 424, 0, MUTED if pct == 0 else "#e2eaef")
            text(left - 10, y + 5, f"{pct}%", 13, MUTED, anchor="end")
        for t in (0, 50, 100, 150, 200, 250, 300):
            x = left + 424 * t / 300
            text(x, 614, str(t), 13, MUTED, False, "middle")
        pts = []
        for r in samples:
            t = 1000 * float(r["z_m"])
            err = float(r[key + "_error_pct"])
            if not -40 <= err <= 20:
                raise ValueError("Profile outside plotted range")
            pts.append((left + 424 * t / 300, 498 - err * 2.35, err))
        coords = " ".join(f"{x:.2f},{y:.2f}" for x, y, _ in pts)
        svg.append(
            f'<polyline points="{coords}" fill="none" stroke="{INK}" stroke-width="2"/>'
        )
        for x, y, err in pts:
            c = TEAL if abs(err) <= lim["tunnel_pct"][key] else RUST
            svg.append(
                f'<circle cx="{x:.2f}" cy="{y:.2f}" r="4.3" fill="{c}" stroke="white" stroke-width="0.8"/>'
            )
    text(
        560,
        640,
        "Height above floor (mm)   /   Positive means the simulation exceeds the measured value",
        14,
        MUTED,
        False,
        "middle",
    )
    return "\n".join([*svg, "</g></svg>", ""])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    folder = parser.parse_args().archive
    (folder / "qualification.svg").write_text(figure(folder))
