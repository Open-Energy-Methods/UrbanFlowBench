"""Draw the Case D target contrasts and the separate outside-rise check."""

import argparse
import csv
from collections import defaultdict
from pathlib import Path

from district_plot import INK, MUTED, ORANGE, TEAL, Drawing
from intervention_report import LIMIT
from uncertainty import ARCHIVE


def axis(fig, y, bottom, scale, ticks):
    for tick in ticks:
        x = scale(tick)
        fig.rect(x - 0.6, y, 1.2, bottom - y, "#90a4ae" if tick == 0 else "#d7e1e6")
        fig.label(x, y - 9, f"{tick:g}", 13, MUTED, anchor="middle")


def plot(out=ARCHIVE):
    pairs = defaultdict(list)
    with (out / "target_pairs.csv").open() as f:
        for r in csv.DictReader(f):
            key = r["first"], r["second"], r["angle_deg"]
            pairs[key].append((r["omitted_id"], float(r["mean_delta_m_s"])))
    with (out / "outside_margins.csv").open() as f:
        margins = list(csv.DictReader(f))
    fig = Drawing(
        990, 805, "Case D paired target sensitivity and largest outside speed increases"
    )
    fig.label(32, 40, "Which layout slows the wind at the four targets?", 25, INK, True)
    fig.label(
        32,
        72,
        "First layout minus second in m/s. Positive values favour the second layout.",
        16,
        MUTED,
    )
    fig.label(
        32,
        100,
        "Squares use all four probes. Lines span the results after dropping each probe in turn.",
        15,
        MUTED,
    )

    def target_x(v):
        return 420 + 216 * v

    axis(fig, 146, 365, target_x, [-0.4, 0, 0.5, 1, 1.5, 2])
    fig.label(32, 137, "Paired layouts", 14, MUTED, True)
    fig.label(250, 137, "Flow", 14, MUTED, True)
    fig.label(950, 137, "All four", 14, MUTED, True, "end")
    for j, ((a, b, angle), points) in enumerate(pairs.items()):
        y = 164 + 36 * j
        full = next(v for i, v in points if not i)
        omissions = [v for i, v in points if i]
        lo, hi = min(omissions), max(omissions)
        color = ORANGE if lo <= 0 <= hi else TEAL
        fig.label(32, y + 5, f"{a.title()} − {b.title()}", 15, INK, True)
        fig.label(250, y + 5, f"{angle}°", 15, MUTED)
        fig.rect(target_x(lo), y - 2, target_x(hi) - target_x(lo), 4, color)
        for v in (lo, hi):
            fig.rect(target_x(v) - 1, y - 7, 2, 14, color)
        fig.rect(target_x(full) - 5, y - 5, 10, 10, INK)
        fig.label(950, y + 5, f"{full:+.3f}", 15, INK, True, "end")
    fig.label(
        32,
        395,
        "Omitting probe 25 at 45° reverses the canopy–windbreak order. The podium stays slower at the targets.",
        15,
        INK,
    )
    fig.rect(32, 417, 926, 1, "#c9d6dd")
    fig.label(
        32,
        456,
        "Where does wind speed rise the most outside the target?",
        23,
        INK,
        True,
    )
    fig.label(
        32,
        485,
        "Largest local rise over the matched baseline across 62 probes, in m/s. Orange bars exceed the study limit.",
        15,
        MUTED,
    )

    def rise_x(v):
        return 324 + 214 * v

    axis(fig, 531, 750, rise_x, [0, 0.5, 1, 1.5, 2, 2.5])
    fig.label(32, 522, "Layout", 14, MUTED, True)
    fig.label(153, 522, "Probe", 14, MUTED, True)
    fig.label(250, 522, "Flow", 14, MUTED, True)
    fig.label(950, 522, "Rise", 14, MUTED, True, "end")
    for j, r in enumerate(margins):
        y = 549 + j * 36
        rise = float(r["max_rise_m_s"])
        fig.label(32, y + 5, r["layout"].title(), 15, INK, True)
        fig.label(153, y + 5, r["id"], 15, MUTED)
        fig.label(250, y + 5, r["angle_deg"] + "°", 15, MUTED)
        fig.rect(
            rise_x(0),
            y - 8,
            rise_x(rise) - rise_x(0),
            16,
            ORANGE if rise > LIMIT else TEAL,
        )
        fig.label(950, y + 5, f"{rise:.4f}", 15, INK, True, "end")
    fig.rect(rise_x(LIMIT) - 1, 530, 2, 221, INK)
    fig.label(rise_x(LIMIT), 775, f"Limit {LIMIT:.4f} m/s", 14, INK, True, "middle")
    fig.save(out / "tradeoffs.svg")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ARCHIVE)
    plot(parser.parse_args().out)
