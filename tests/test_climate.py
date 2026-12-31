"""Known answers and safeguards against accidental annual estimates."""

import csv
import shutil
import tempfile
import unittest
from collections import Counter
from fractions import Fraction
from pathlib import Path

from climate import Bin, evaluate, fixture
from climate_report import PRIOR, report


class ClimateTests(unittest.TestCase):
    def test_fixed_marginals_with_different_joint_outcomes(self):
        for fast, grade in ((10, "A"), (60, "C"), (110, "D")):
            bins, gains = fixture(fast)
            hours = [(b.direction, b.speed) for b in bins for _ in range(b.hours)]
            self.assertEqual(Counter(u for _, u in hours), {0: 60, 2: 820, 4: 120})
            directions = {22.5 * i: 50 for i in range(16)}
            directions.update({None: 60, 22.5: 120, 45: 120})
            self.assertEqual(Counter(d for d, _ in hours), directions)
            direct = sum(u * (1.5 if d == 22.5 else 1) > 5 for d, u in hours)
            self.assertEqual(direct, fast)
            result = evaluate(bins, gains)
            self.assertEqual(result.probability, Fraction(direct, 1000))
            self.assertEqual(result.fixture_grade, grade)

    def test_exact_threshold_is_excluded(self):
        r = evaluate(
            [Bin(0, 4, 50), Bin(0, 4.001, 1), Bin(45, 99, 10)], {0: 1.25, 45: 0}
        )
        self.assertEqual(r.probability, Fraction(1, 61))

    def test_grade_edges(self):
        for n, grade in [
            (0, "A"),
            (24, "A"),
            (25, "B"),
            (49, "B"),
            (50, "C"),
            (99, "C"),
            (100, "D"),
            (200, "D"),
            (201, "E"),
            (1000, "E"),
        ]:
            r = evaluate([Bin(0, 6, n), Bin(None, 0, 1000 - n)], {0: 1})
            self.assertEqual(r.fixture_grade, grade)

    def test_incomplete_coverage_keeps_all_hours(self):
        bins = [Bin(None, 0, 3), Bin(90, 6, 2), Bin(270, 6, 5)]
        r = evaluate(bins, {90: 1})
        self.assertEqual(r.bounds, (Fraction(1, 5), Fraction(7, 10)))
        self.assertIsNone(r.probability)
        self.assertIsNone(r.fixture_grade)
        self.assertEqual(r.calm + r.resolved_wind + r.unresolved, 10)
        self.assertEqual(evaluate(bins, {}).bounds, (0, Fraction(7, 10)))

    def test_even_one_missing_hour_blocks_grade(self):
        r = evaluate([Bin(None, 0, 999), Bin(315, 1, 1)], {})
        self.assertIsNone(r.fixture_grade)
        self.assertIsNone(r.probability)

    def test_zero_weight_and_calms(self):
        r = evaluate([Bin(None, 0, 60), Bin(0, 5, 0)], {})
        self.assertEqual(r.probability, 0)
        self.assertEqual(r.unresolved, 0)
        self.assertEqual(r.calm, 60)

    def test_invalid_bins(self):
        for bins in (
            [],
            [Bin(None, 0, 0)],
            [Bin(None, 1, 1)],
            [Bin(0, 0, 1)],
            [Bin(0, 3, -1)],
            [Bin(0, 3, True)],
            [Bin(0, 3, 1.5)],
            [Bin(360, 2, 1)],
            [Bin(-1, 2, 1)],
            [Bin(0, -1, 1)],
            [Bin(float("nan"), 1, 1)],
            [Bin(0, float("inf"), 1)],
        ):
            with self.subTest(bins=bins), self.assertRaises(ValueError):
                evaluate(bins, {})

    def test_invalid_gains(self):
        for gains in (
            {None: 1},
            {-1: 0},
            {360: 1},
            {0: True},
            {0: -1},
            {0: float("nan")},
            {0: float("inf")},
        ):
            with self.subTest(gains=gains), self.assertRaises(ValueError):
                evaluate([Bin(0, 2, 1)], gains)

    def test_changed_probe_file_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp)
            shutil.copy(PRIOR / "evidence.json", src)
            (src / "baseline_22.5.csv").write_text("changed")
            with self.assertRaisesRegex(ValueError, "Changed samples"):
                report(src / "out", src)
            self.assertFalse((src / "out/summary.json").exists())

    def test_archive_coverage_and_no_site_grades(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            result = report(out)
            self.assertIsNone(result["annual_grade"])
            self.assertIsNone(result["annual_estimate"])
            self.assertEqual(result["coverage"]["bound_width_percentage_points"], 70)
            with (out / "critical_speeds.csv").open() as f:
                factors = list(csv.DictReader(f))
            with (out / "coverage.csv").open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(factors), 528)
            self.assertEqual(len(rows), 264)
            known = Counter()
            for item in factors:
                k = float(item["model_speed_m_s"]) / 3.833
                self.assertAlmostEqual(
                    k * float(item["critical_reference_m_s"]), 5, places=7
                )
                known[item["layout"], item["id"]] += 60 * (k * 2 > 5) + 60 * (k * 4 > 5)
            self.assertEqual(len(known), 264)
            for row in rows:
                h = known[row["layout"], row["id"]]
                self.assertEqual(int(row["known_exceed_hours"]), h)
                self.assertEqual(float(row["lower_percent"]), h / 10)
                self.assertEqual(float(row["upper_percent"]), 70 + h / 10)
                self.assertEqual(int(row["unresolved_hours"]), 700)
                self.assertNotIn("grade", row)
