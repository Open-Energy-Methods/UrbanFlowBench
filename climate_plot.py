"""Render the known-answer examples separately from Case D coverage."""

import argparse
import json
from pathlib import Path

from climate_report import ARCHIVE
from district_plot import INK, MUTED, ORANGE, TEAL, Drawing


def plot(out=ARCHIVE):
    data = json.loads((out / "summary.json").read_text())
    c = data["coverage"]
    n = data["total_hours"]
    fig = Drawing(960, 512, "Synthetic wind pairings and Case D coverage")
    fig.label(36, 38, "Same direction frequencies, different exposure", 26, INK, True)
    fig.label(
        36,
        69,
        f"Three synthetic climates of {n:,} hours each. Only the pairing of speed and direction changes.",
        16,
        MUTED,
    )
    fig.label(36, 112, "Hours at 4 m/s", 15, INK, True)
    for x, label, col in [(236, "22.5°", TEAL), (352, "45°", ORANGE)]:
        fig.rect(x, 99, 14, 14, col)
        fig.label(x + 23, 112, label, 15, INK, True)
    fig.label(696, 112, "Above 5 m/s", 15, INK, True, "middle")
    fig.label(867, 112, "Test grade", 15, INK, True, "middle")
    for j, row in enumerate(data["complete_fixtures"]):
        y = 128 + 48 * j
        first, second = row["fast_hours_22_5"], row["fast_hours_45"]
        split = 552 * first / (first + second)
        for x, w, num, col in [
            (36, split, first, TEAL),
            (36 + split, 552 - split, second, ORANGE),
        ]:
            fig.rect(x, y, w, 34, col)
            fig.label(x + w / 2, y + 23, num, 16, "white", True, "middle")
        fig.label(696, y + 24, f"{row['percent']:g}%", 20, INK, True, "middle")
        fig.label(867, y + 24, row["fixture_grade"], 20, INK, True, "middle")
    fig.label(
        36,
        293,
        "At 22.5° the assumed gain of 1.5 turns 4 m/s into 6 m/s. All other directions have a gain of 1.",
        15,
        MUTED,
    )
    fig.rect(0, 320, 960, 192, "#edf3f6")
    fig.label(
        36, 358, "How much of the middle climate can Case D cover?", 21, INK, True
    )
    x = 36
    for field, col in [
        ("calm_hours", "#95b5c7"),
        ("resolved_wind_hours", INK),
        ("unresolved_hours", "#d6a049"),
    ]:
        w = 888 * c[field] / n
        fig.rect(x, 378, w, 26, col)
        x += w
    fig.label(36, 432, f"{c['calm_hours']} calm", 14, INK, True)
    fig.label(133, 432, f"{c['resolved_wind_hours']} matched hours", 14, INK, True)
    fig.label(
        614,
        432,
        f"{c['unresolved_hours']} hours with no matching direction",
        15,
        INK,
        True,
        "middle",
    )
    fig.label(
        36,
        479,
        "The two simulated directions leave 14 headings unresolved. No annual comfort grade is assigned.",
        16,
        INK,
    )
    fig.save(out / "pairing.svg")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ARCHIVE)
    plot(parser.parse_args().out)
