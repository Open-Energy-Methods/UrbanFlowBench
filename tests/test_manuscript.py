"""Recalculate the three research tables and central comparisons."""

import csv
import json
import unittest
from pathlib import Path
from statistics import mean
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
PAPER = (ROOT / "paper/manuscript.md").read_text()
TABLES = [
    [[x.strip() for x in line.strip("|").split("|")] for line in block.splitlines()[2:]]
    for block in PAPER.split("\n\n")
    if block.startswith("|")
]


def rows(path):
    with (ROOT / "results" / path).open() as f:
        return list(csv.DictReader(f))


def fmt(v, n):
    return f"{v:+.{n}f}".replace("-", "−")


class ResearchTables(unittest.TestCase):
    def test_inlet_table(self):
        decision = json.loads((ROOT / "results/transport/decision.json").read_text())
        self.assertIsNone(decision["selected"])
        for i, k in enumerate(("equilibrium", "measured"), 1):
            case = decision["reports"][k]
            values = [case["drift_pct"][v] for v in ("U", "k", "epsilon")] + [
                case["tunnel_pct"][v] for v in ("U", "k")
            ]
            self.assertEqual(TABLES[0][i][1:], [f"{v:.2f}" for v in values])

    def test_paired_advantages(self):
        source = rows("array/changes.csv")
        improvements = []
        for layout, angle, cfd, zero, g, signs in TABLES[1]:
            key = ("1D" if layout == "D" else layout) + "_" + angle.rstrip("°*")
            pts = [r for r in source if r["case"] == key]
            self.assertEqual(len(pts), 120)
            self.assertEqual(
                {r["pair_pass"] for r in pts}, {"0" if angle.endswith("*") else "1"}
            )
            observed = [float(r["delta_Vs"]) for r in pts]
            pred = [float(r["delta_M"]) for r in pts]
            a = mean(abs(m - o) for m, o in zip(pred, observed, strict=True))
            b = mean(map(abs, observed))
            self.assertEqual([cfd, zero, g], [f"{a:.3f}", f"{b:.3f}", fmt(b - a, 4)])
            self.assertEqual(
                int(signs), sum(o * m > 0 for m, o in zip(pred, observed, strict=True))
            )
            if b > a:
                improvements.append(f"{1 - a / b:.1%}")
        self.assertEqual(improvements, ["41.1%", "41.4%"])
        self.assertIn(" and ".join(improvements), PAPER)

    def test_district_screen(self):
        source = rows("interventions/changes.csv")
        for layout, angle, change, peak, excess, hot in TABLES[2]:
            pts = [
                r
                for r in source
                if r["layout"] == layout.lower() and r["angle_deg"] + "°" == angle
            ]
            inner = [r for r in pts if r["target"] == "1"]
            outer = [r for r in pts if r["target"] == "0"]
            self.assertEqual((len(inner), len(outer)), (4, 62))
            ratio = mean(float(r["variant_m_s"]) for r in inner) / mean(
                float(r["baseline_m_s"]) for r in inner
            )
            rises = [float(r["variant_m_s"]) - float(r["baseline_m_s"]) for r in outer]
            self.assertEqual(change, fmt(100 * (ratio - 1), 1) + "%")
            self.assertEqual(peak, f"{max(rises):.4f}")
            self.assertEqual(int(excess), sum(v > 0.3833 for v in rises))
            self.assertEqual(
                int(hot),
                sum(
                    float(r["baseline_m_s"]) < 4.79125 <= float(r["variant_m_s"])
                    for r in outer
                ),
            )

    def test_wake_sign(self):
        pts = [
            r
            for r in rows("building/fine_measured_paired.csv")
            if r["x"] == "0.26" and r["z"] == "0.01" and r["y"] == "0"
        ]
        self.assertEqual(len(pts), 2)
        self.assertIn(fmt(mean(float(r["U_obs"]) for r in pts), 4), PAPER)
        self.assertIn(fmt(float(pts[0]["U_building"]), 3), PAPER)

    def test_figures_and_scope(self):
        self.assertEqual(len(TABLES), 3)
        figures = sorted((ROOT / "paper").glob("*.svg"))
        self.assertEqual(len(figures), 4)
        for f in figures:
            self.assertIn(f"({f.name})", PAPER)
            ElementTree.parse(f)
        self.assertIn("has not undergone peer review", PAPER)
        self.assertIn("cannot yield an annual site grade", PAPER)
        self.assertTrue(
            (ROOT / "paper/UrbanFlowBench-v1.0.0.pdf").read_bytes().startswith(b"%PDF-")
        )
