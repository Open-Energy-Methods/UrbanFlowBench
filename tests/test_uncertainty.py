"""Regression and independent arithmetic checks for the v0.8 comparison rules."""

import csv
import tempfile
import unittest
from pathlib import Path
from statistics import mean
from xml.etree import ElementTree

from uncertainty import (
    SPEC,
    case_a,
    case_c,
    interval_order,
    leader,
    omissions,
    read_inputs,
    scores,
)
from uncertainty_plot import plot
from uncertainty_report import report, screens, targets


class Rules(unittest.TestCase):
    def test_strict_order_excludes_ties_and_crossings(self):
        for v in ([0, 1], [-1, 0], [1, -1]):
            self.assertIsNone(leader(v, "a", "b"))
        self.assertEqual(leader([-2, -1], "a", "b"), "a")
        self.assertEqual(leader([2, 1], "a", "b"), "b")
        for v in ([], [float("nan")]):
            with self.assertRaises(ValueError):
                leader(v, "a", "b")

    def test_deletion_by_id(self):
        self.assertEqual(omissions({25: -4, 31: 2, 35: 2}), {25: 2, 31: -1, 35: -1})
        for v in ({}, {1: 1}, {1: 2, 2: float("inf")}):
            with self.assertRaises(ValueError):
                omissions(v)

    def test_equal_coordinate_weight_and_absolute_errors(self):
        obs = {"a": {1: -2, 2: 4}, "b": {3: 0}}
        base, alts = scores(obs, {"a": 0, "b": 0}, ["a", "b"], [{"a": 1}, {"a": 2}])
        self.assertEqual(base, 1.5)
        self.assertEqual(alts, [1, 2])

    def test_touching_intervals_are_unresolved(self):
        self.assertEqual(interval_order((1, 10), (10, 32)), "overlap")
        self.assertEqual(interval_order((1, 9), (10, 32)), "first_lower")
        self.assertEqual(interval_order((11, 50), (0, 10)), "second_lower")
        with self.assertRaises(ValueError):
            interval_order((50, 10), (0, 10))

    def test_changed_input_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / next(iter(SPEC["inputs_sha256"]))
            file.parent.mkdir(parents=True)
            file.write_text("changed")
            with self.assertRaisesRegex(ValueError, "Archive changed"):
                read_inputs(Path(tmp))


class Evidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read_inputs()

    def test_case_a_ranking_excludes_failed_sst(self):
        ranks, contrasts, excluded = case_a(self.data)
        self.assertEqual(excluded, ["kOmegaSST"])
        self.assertEqual(len(contrasts), 10)
        self.assertEqual(len(ranks), 50)
        self.assertTrue(all("kOmegaSST" not in row for row in contrasts))
        for row in ranks:
            if row[3] == "kOmegaSST":
                self.assertIsNone(row[5])
                self.assertIsNone(row[-1])
        winners = [r for r in ranks if r[5] == 1]
        self.assertEqual(len(winners), 20)
        self.assertTrue(all(r[-1] == 32 for r in winners))
        self.assertEqual(
            [r[3] for r in winners if r[0] == "closure"],
            ["kEpsilon"] * 3 + ["RNGkEpsilon"] * 2,
        )

    def test_all_720_omissions_against_direct_recalculation(self):
        cases, rows = case_c(self.data)
        for name, _, idx, _, value in rows:
            keep = [
                r
                for r in self.data["array/changes.csv"]
                if r["case"] == name and int(r["id"]) != idx
            ]
            self.assertEqual(len(keep), 119)
            zero = mean(abs(float(r["delta_Vs"])) for r in keep)
            cfd = mean(abs(float(r["delta_Vs"]) - float(r["delta_M"])) for r in keep)
            self.assertAlmostEqual(value, zero - cfd, places=12)
        self.assertEqual(len(rows), 720)
        self.assertFalse(cases["1D_0"]["passed"])
        self.assertIsNone(cases["1D_0"]["strict_leader"])
        self.assertIsNone(cases["1D_22.5"]["strict_leader"])
        self.assertEqual(
            sorted(r[2] for r in rows if r[0] == "1D_22.5" and r[-1] > 0), [59, 60, 116]
        )
        self.assertEqual(
            {k for k, v in cases.items() if v["strict_leader"] == "CFD"},
            {"2D_22.5", "2D_45"},
        )

    def test_probe_omission_changes_one_order(self):
        samples, outside, _, _ = screens(self.data)
        pairs, rows = targets(samples, outside)
        self.assertEqual(len(rows), 30)
        for a, b, angle, i, value, radius in rows:
            keep = [j for j in [25, 31, 35, 39] if j != i]
            ua, ub = [mean(samples[n, angle][1][j] for j in keep) for n in (a, b)]
            self.assertAlmostEqual(value, ua - ub)
            self.assertAlmostEqual(2 * radius, abs(value))
        self.assertEqual([(r[2], r[3]) for r in rows if r[4] < 0], [(45, 25)])
        self.assertEqual(pairs["canopy_vs_windbreak"]["full_lower"], "windbreak")
        self.assertIsNone(pairs["canopy_vs_windbreak"]["with_omissions_lower"])
        for key in ["canopy_vs_podium", "windbreak_vs_podium"]:
            self.assertEqual(pairs[key]["with_omissions_lower"], "podium")
            self.assertNotEqual(pairs[key]["lower_max_outside_rise"], "podium")

    def test_margins_and_perturbed_speeds(self):
        _, _, margins, decisions = screens(self.data)
        self.assertEqual(len(margins), 6)
        self.assertFalse(any(decisions.values()))
        for _, _, _, rise, margin, radius, _, _ in margins:
            self.assertAlmostEqual(rise + margin, 0.3833)
            self.assertAlmostEqual(2 * radius, abs(margin))
            for signed in (-0.999, 0.999):
                self.assertEqual(rise + 2 * signed * radius < 0.3833, margin > 0)

    def test_portable_report_and_climate_withholding(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            result = report(out)
            plot(out)
            ElementTree.parse(out / "tradeoffs.svg")
            self.assertEqual(len(list(out.glob("*.csv"))), 6)
            self.assertEqual(result["case_d"]["overlaps"], 198)
            self.assertIsNone(result["annual_ranking"])
            self.assertIsNone(result["design_recommendation"])
            with (out / "climate_pairs.csv").open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 198)
            self.assertEqual({r["order"] for r in rows}, {"overlap"})
