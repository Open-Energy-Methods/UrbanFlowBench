"""Portable artefacts, paired data and failure labels."""

import json
import re
import tempfile
import unittest
from pathlib import Path
from statistics import mean
from zipfile import ZipFile

from viewer import MANIFEST, PUBLIC, build, load, prepare


class ViewerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = load()
        cls.model = prepare(cls.data)
        cls.cases = cls.model["cases"]

    def test_hash_rejection(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / next(iter(MANIFEST["files"]))
            src.parent.mkdir(parents=True)
            src.write_text("changed")
            with self.assertRaisesRegex(ValueError, "Unverified"):
                load(Path(tmp))

    def test_regeneration_and_embedding(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            build(out)
            for name in ("UrbanFlowBench.html", "ENGINEERING_REPORT.md"):
                self.assertEqual(
                    (out / name).read_bytes(), (PUBLIC / name).read_bytes()
                )
            text = (out / "UrbanFlowBench.html").read_text()
            self.assertNotIn("@@", text)
            self.assertNotIn("fetch(", text)
            self.assertNotRegex(text, r"<(?:script|link) [^>]*(?:src|href)=")
            embedded = re.search(
                r'<script id="model" type="application/json">(.*?)</script>', text
            ).group(1)
            self.assertEqual(json.loads(embedded), self.model)

    def test_complete_sample_sets(self):
        self.assertEqual(len(self.cases), 16)
        self.assertEqual(sum(len(s["points"]) for s in self.cases.values()), 1374)
        self.assertEqual(len(self.model["boxes"]), 83)
        for group in self.cases.values():
            self.assertEqual(
                len({(p[1], p[2]) for p in group["points"]}), len(group["points"])
            )
            for p in group["points"]:
                self.assertAlmostEqual(p[4] - p[3], p[5], places=7)

    def test_repeated_readings(self):
        a = self.cases["A"]
        self.assertEqual(sum(map(len, a["stats"]["ids"].values())), 65)
        self.assertEqual(a["stats"]["ids"]["57"], [57, 119])
        row = next(p for p in a["points"] if p[0] == 57)
        self.assertAlmostEqual(row[3], 1.3865)
        self.assertLess(row[4], 0)

    def test_array_scores_and_failures(self):
        for name, group in self.cases.items():
            if name.startswith(("1D_", "2D_")):
                s = group["stats"]
                self.assertAlmostEqual(
                    s["change_mae"], mean(abs(r[5]) for r in group["points"])
                )
                self.assertEqual(s["passed"], name != "1D_0")
        self.assertFalse(self.cases["district_0"]["stats"]["control"]["passed"])
        self.assertTrue(self.cases["district_0"]["stats"]["run"]["passed"])

    def test_intervention_decisions(self):
        for name, group in self.cases.items():
            if name.startswith(("canopy_", "podium_", "windbreak_")):
                s = group["stats"]
                inside = [p for p in group["points"] if p[6]]
                self.assertEqual(len(inside), 4)
                self.assertAlmostEqual(
                    1 - mean(p[4] for p in inside) / mean(p[3] for p in inside),
                    s["mean_reduction"],
                )
                self.assertEqual(
                    [p[0] for p in group["points"] if p[7]], s["excess_rise_ids"]
                )
                self.assertEqual(
                    [p[0] for p in group["points"] if p[8]], s["new_hotspot_ids"]
                )
                self.assertFalse(s["passed"])

    def test_report_and_viewer_agree(self):
        for name in ["ENGINEERING_REPORT.md", "UrbanFlowBench.html"]:
            report = (PUBLIC / name).read_text()
            for item in [
                "28.8%",
                "33.1%",
                "2.4998",
                "700 of 1,000",
                "Failed numerics",
                "CC BY 4.0",
                MANIFEST["commit"],
            ]:
                self.assertIn(item, report)

    def test_published_bundle_matches_reviewed_files(self):
        with ZipFile(PUBLIC / "UrbanFlowBench-v0.9.zip") as bundle:
            expected = ["UrbanFlowBench.html", "UrbanFlowBench-report.pdf"]
            self.assertEqual(bundle.namelist(), expected)
            for name in expected:
                self.assertEqual(bundle.read(name), (PUBLIC / name).read_bytes())
            self.assertTrue(bundle.read(expected[1]).startswith(b"%PDF-"))
