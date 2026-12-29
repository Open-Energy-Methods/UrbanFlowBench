"""Analytic controls, OpenFOAM inputs and the separation of profile and tunnel checks."""

import csv
import json
import math
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree

import neutral as n
import neutral_report as r
from experiment import SPEC
from neutral_plot import figure
from neutral_wall import wall_summary


class Physics(unittest.TestCase):
    def test_constant_bound(self):
        data = r.constant_k_bound()
        self.assertGreater(data["required_lower"], data["required_upper"])
        best = data["minimax_constant"]

        def peak(x):
            return max(100 * abs(x / k - 1) for _, _, k in r.tr.MEASURED)

        self.assertAlmostEqual(peak(best), data["minimax_error_pct"])
        self.assertGreater(peak(best - 0.001), peak(best))
        self.assertGreater(peak(best + 0.001), peak(best))

    def test_interior(self):
        ctrl = n.control()["interior"]
        self.assertAlmostEqual(ctrl["stock"]["exact"]["epsilon"], -0.02550747863248)
        self.assertEqual(ctrl["compatible"]["exact"]["epsilon"], 0)
        for t in ctrl.values():
            for q, v in t["exact"].items():
                a, b, c = [abs(row[q] - v) for row in t["levels"]]
                self.assertLess(c, 0.001)
                self.assertGreater(a / b, 3.8)
                self.assertGreater(b / c, 3.8)

    def test_source_balance(self):
        for z in (0.01, 0.16, 0.3):
            _, k, e = n.profile("logSource", z)
            shear = n.USTAR / (0.41 * (z + 0.0001))
            nut = 0.09 * k * k / e
            self.assertAlmostEqual(nut * shear**2, e)
            diffusion = n.USTAR**4 / (1.3 * (z + 0.0001) ** 2)
            self.assertAlmostEqual(
                diffusion + (1.44 - n.C2_EQ) * e**2 / k, 0, places=10
            )

    def test_wall_momentum_and_destruction(self):
        for y in (0.00075, n.Z[0], 0.004):
            for z0 in n.ROUGH.values():
                kw, zw = n.wall(z0, y)
                self.assertAlmostEqual(kw * y, 0.41 * (y + z0), places=14)
                self.assertAlmostEqual(
                    kw / math.log1p(y / zw), 0.41 / math.log1p(y / z0)
                )
                self.assertEqual(n.wall(z0, y, False), (0.41, z0))
        for bad in (-1, 0, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                n.wall(bad, 0.001)

    def test_only_declared_changes(self):
        hashes = {name: r.fingerprint(name) for name in n.RUNS}
        for a, b in r.PAIRS:
            changes = {q for q in hashes[a] if hashes[a][q] != hashes[b][q]}
            if a == "logTop":
                expected = {
                    "0/U",
                    "0/k",
                    "0/nut",
                    "0/p",
                    "0/epsilon",
                    "system/blockMeshDict",
                }
            elif a.endswith("Source"):
                expected = {"constant/turbulenceProperties"}
            else:
                expected = {"0/nut"}
            self.assertEqual(changes, expected)
            for z in n.Z:
                self.assertEqual(n.profile(a, z), n.profile(b, z))
        for name, path in r.BASELINES.items():
            self.assertEqual(
                hashes[name],
                json.loads((path / "run.json").read_text())["input_sha256"],
            )

    def test_wrong_coefficient(self):
        stock = {k: v for k, v in n.C.items() if k != "kappa"}
        r.check_coeffs("logBase", stock)
        with self.assertRaises(ValueError):
            r.check_coeffs("logMatched", stock)
        with self.assertRaises(ValueError):
            r.check_coeffs("stressSource", {})


class Evidence(unittest.TestCase):
    def test_rebuild(self):
        with tempfile.TemporaryDirectory() as work:
            path = Path(work)
            for name in n.RUNS:
                (path / name).mkdir()
                for fn in ("samples.csv", "wall.csv", "run.json"):
                    (path / name / fn).write_bytes((n.ARCHIVE / name / fn).read_bytes())
            stats = r.rebuild(path)
            self.assertEqual(stats["limits"], SPEC["limits"])
            self.assertEqual(len(stats["change_pp"]), 5)
            self.assertEqual(
                stats["passed_screen"],
                [x for x in n.RUNS if all(stats["runs"][x]["checks"].values())],
            )
            for fn in ("profiles.csv", "summary.json"):
                self.assertEqual(
                    (path / fn).read_bytes(), (n.ARCHIVE / fn).read_bytes()
                )
            svg = figure(path)
            ElementTree.fromstring(svg)
            self.assertEqual(svg, (n.ARCHIVE / "comparison.svg").read_text())
            meta = path / "stressSource/run.json"
            data = json.loads(meta.read_text())
            data["coefficients"]["C2"] = 1.92
            meta.write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError, "coefficient"):
                r.evaluate(path, "stressSource")

    def test_floor_and_top(self):
        for name, (rule, top, _, matched) in n.RUNS.items():
            data = wall_summary(n.ARCHIVE / name, name)
            self.assertEqual(data["faces"], 682)
            self.assertLess(max(abs(v) for v in data["drag_law_pct"].values()), 1e-6)
            factor = 1 if matched else 1 + n.ROUGH[rule] / n.Z[0]
            self.assertAlmostEqual(
                data["epsilon_vs_shifted_pct"]["mean"] + 100,
                factor * (100 + data["epsilon_vs_configured_pct"]["mean"]),
                places=8,
            )
            if top == "shear":
                self.assertAlmostEqual(
                    data["top_shear_m2_s2"]["mean"], n.USTAR**2, places=6
                )

    def test_bad_wall_rows(self):
        with tempfile.TemporaryDirectory() as work:
            src = (n.ARCHIVE / "logBase/wall.csv").read_text().splitlines()
            for lines in (
                src[:-1],
                src + [src[-1]],
                src[:1] + [src[2]] + src[2:],
                src[:1] + [src[1].rsplit(",", 1)[0] + ",nan"] + src[2:],
            ):
                (Path(work) / "wall.csv").write_text("\n".join(lines))
                with self.assertRaises(ValueError):
                    wall_summary(Path(work), "logBase")

    def test_tunnel_scores(self):
        with (n.ARCHIVE / "profiles.csv").open() as stream:
            rows = list(csv.DictReader(stream))
        stats = json.loads((n.ARCHIVE / "summary.json").read_text())
        self.assertEqual(len(rows), 119)
        for name in n.RUNS:
            selected = [row for row in rows if row["case"] == name]
            self.assertEqual(len(selected), 17)
            for q in ("U", "k"):
                maximum = max(
                    100 * abs(float(row[q]) / float(row[q + "_obs"]) - 1)
                    for row in selected
                )
                self.assertAlmostEqual(maximum, stats["runs"][name]["tunnel_pct"][q])
