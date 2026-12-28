import json
import math
import shutil
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree

import stress
import stress_report as report
from experiment import DATA, Z, input_hashes
from pilot import CMU
from sensitivity import gradient, prescription
from stress_plot import figure


class StressTests(unittest.TestCase):
    def test_table_coverage_and_interpolation(self):
        self.assertEqual(len(stress.HEIGHTS), 23)
        self.assertNotIn(0.23, stress.HEIGHTS)
        self.assertAlmostEqual(stress.tau(0.23), (0.153 + 0.148) / 2)
        self.assertEqual(stress.tau(0.01), 0.021)
        self.assertEqual(stress.tau(0.16), 0.142)
        self.assertEqual(stress.tau(0.001), 0.014)
        self.assertEqual(stress.tau(0.8), 0.029)
        for z in [0, -1, math.inf, math.nan]:
            with self.assertRaises(ValueError):
                stress.tau(z)
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "source.csv"
            bad.write_bytes(stress.SOURCE.read_bytes() + b"\n")
            with self.assertRaisesRegex(ValueError, "Unexpected incident"):
                stress.read_tau(bad)

    def test_dissipation_and_stress(self):
        for z in Z + [r[0] for r in DATA]:
            s = gradient(z, 5)
            u, k, eq = stress.prescribe("shear10", z)
            self.assertEqual((u, k, eq), prescription(5, z))
            match = stress.prescribe("stress18", z)[2]
            prod = stress.prescribe("production18", z)[2]
            self.assertAlmostEqual(CMU * k * k * s / match, stress.tau(z))
            self.assertAlmostEqual(eq * eq, match * prod)
            self.assertAlmostEqual(prod, stress.tau(z) * s)
            for name in stress.RUNS:
                self.assertEqual(stress.prescribe(name, z)[:2], (u, k))

    def test_input_changes(self):
        with tempfile.TemporaryDirectory() as tmp:
            reference = None
            for name in stress.RUNS:
                path = Path(tmp) / name
                stress.setup(path, name)
                hashes = input_hashes(path)
                record = json.loads((stress.ARCHIVE / name / "run.json").read_text())
                self.assertEqual(hashes, record["input_sha256"])
                if reference is None:
                    reference = hashes
                expected = set()
                if name.endswith("18"):
                    expected.add("0/nut")
                if not name.startswith("shear"):
                    expected.add("0/epsilon")
                self.assertEqual(
                    {k for k in hashes if hashes[k] != reference[k]}, expected
                )

    def test_candidate_only(self):
        runs = {name: {"passed": name != "stress18"} for name in stress.RUNS}
        self.assertIsNone(report.decision(runs))
        runs["stress18"]["passed"] = True
        self.assertEqual(report.decision(runs), "stress18")
        del runs["production10"]
        with self.assertRaises(ValueError):
            report.decision(runs)

    def test_turbulent_stress_in_linear_flow(self):
        heights = [0, 0.01, 0.03, 0.06]
        u = [[1 + 2 * z for z in heights]] * 2
        w = [[-0.03] * 4, [0.03] * 4]
        nut = [[0.2] * 4, [0.4] * 4]
        values = report.stress_column(heights, u, w, nut, 0.02)
        self.assertEqual(len(values), 2)
        for v in values:
            self.assertAlmostEqual(v, 0.3 * (2 + 3))
        with self.assertRaises(ValueError):
            report.stress_column(heights, u, w, nut, 0)

    def test_reject_incomplete_centre_stencil(self):
        original = stress.ARCHIVE / "stress18"
        samples, _ = report.tr.read(original)
        with tempfile.TemporaryDirectory() as tmp:
            rows = (original / "centre.csv").read_text().splitlines()
            (Path(tmp) / "centre.csv").write_text("\n".join(rows[:-1]))
            with self.assertRaises(ValueError):
                report.recovered(Path(tmp), samples)

    def test_rebuild_qualification_and_plot(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            for name in stress.RUNS:
                shutil.copytree(stress.ARCHIVE / name, folder / name)
            results = report.rebuild(folder)
            self.assertIsNone(results["eligible"])
            self.assertEqual(
                results["runs"]["stress18"]["checks"],
                {
                    "residual": True,
                    "flux": True,
                    "stationarity": True,
                    "drift": False,
                    "tunnel": False,
                },
            )
            self.assertEqual(
                results["replay"]["max_abs_delta"], {"U": 0, "k": 0, "epsilon": 0}
            )
            for file in ("assumptions.csv", "profiles.csv", "decision.json"):
                self.assertEqual(
                    (folder / file).read_bytes(), (stress.ARCHIVE / file).read_bytes()
                )
            svg = figure(folder)
            ElementTree.fromstring(svg)
            self.assertEqual(svg, (stress.ARCHIVE / "qualification.svg").read_text())
