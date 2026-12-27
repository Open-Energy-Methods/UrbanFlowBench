import json
import math
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import replay
import sensitivity_plot
import sensitivity_report as study
import transport as tr
from experiment import input_hashes
from pilot import CMU, Z0
from sensitivity import ARCHIVE, Case, fitted_slopes, prescription


class Sensitivity(unittest.TestCase):
    def test_log_law_recovered_including_edges(self):
        z = [0.005, 0.01, 0.03, 0.05, 0.09, 0.16, 0.3]
        u = [3.5 + 0.7 * math.log(h + Z0) for h in z]
        for width in (3, 5):
            for value in fitted_slopes(z, u, width):
                self.assertAlmostEqual(value, 0.7)
        with self.assertRaises(ValueError):
            fitted_slopes(z, u, 4)

    def test_dissipation_replaces_only_epsilon(self):
        for width in (3, 5):
            for z in Case.from_name("medium").z:
                u, k, e = prescription(width, z)
                self.assertEqual((u, k), prescription(0, z)[:2])
                self.assertAlmostEqual(
                    e, math.sqrt(CMU) * k * abs(study.gradient(z, width))
                )
        for invalid in (0.0, float("nan")):
            with (
                patch("sensitivity.gradient", return_value=invalid),
                self.assertRaises(ValueError),
            ):
                prescription(5, 0.01)

    def test_native_quadratic_derivative(self):
        z = [0.01, 0.021, 0.045, 0.095, 0.16]
        u = [3 * h**2 - 2 * h + 5 for h in z]
        for i, h in enumerate(z):
            self.assertAlmostEqual(study.derivative(z, u, i), 6 * h - 2)

    def test_constant_shear_budget(self):
        z = [0.01, 0.013, 0.017, 0.022]
        for s, p, e, ratio in study.production(z, [(2 - 4 * h, 0.5, 0.6) for h in z]):
            self.assertAlmostEqual(s, -4)
            self.assertAlmostEqual(p, e)
            self.assertAlmostEqual(ratio, 1)

    def test_grids_at_common_physical_positions(self):
        for name, count in (("coarse", 25668), ("medium", 55924), ("fine", 112996)):
            g = study.grid_for(Case.from_name(name))
            self.assertEqual(g.n, count)
            self.assertEqual(g.z[g.levels[0]], 0.01)
            self.assertEqual(len(g.probes), 9 * len(g.levels))
            samples = {
                (x, y, i): (
                    1,
                    2,
                    3,
                    7 + 2 * g.x[x] + 3 * g.z[i] + g.x[x] * g.z[i],
                    0,
                    0,
                )
                for x, y, i in g.keys
            }
            for h, _, _ in tr.MEASURED:
                self.assertAlmostEqual(g.centre(samples, h, 0), 7 + 3 * h)

    def test_grid_metric_uses_local_measurements(self):
        a = [(u, k) for _, u, k in tr.MEASURED]
        b = a.copy()
        b[4] = (a[4][0] * 1.1, a[4][1] * 0.8)
        out = study.changes(a, b)
        self.assertAlmostEqual(out["U"]["max_pct"], 10)
        self.assertAlmostEqual(out["k"]["mean_pct"], 20 / 17)
        self.assertEqual(out["k"]["at_m"], tr.MEASURED[4][0])

    def test_selection_rejects_diagnostics_and_breaks_ties(self):
        r = {n: {"passed": True, "tunnel_pct": {"U": 3, "k": 10}} for n in study.ORDER}
        self.assertEqual(study.select(r), "shear5")
        r["shear3"]["tunnel_pct"] = {"U": 2, "k": 11.5}
        self.assertEqual(study.select(r), "shear3")
        r["shear3"]["passed"] = False
        self.assertEqual(study.select(r), "shear5")
        r["shear5"]["passed"] = False
        self.assertIsNone(study.select(r))

    def test_regenerated_input_files_and_wall_isolation(self):
        hashes = {}
        with tempfile.TemporaryDirectory() as root:
            for name in study.ORDER:
                path = Path(root) / name
                Case.from_name(name).setup(path)
                folder = tr.ARCHIVE / "measured" if name == "medium" else ARCHIVE / name
                hashes[name] = input_hashes(path)
                self.assertEqual(
                    hashes[name],
                    json.loads((folder / "run.json").read_text())["input_sha256"],
                )
        for a, b, changed in (
            ("smooth", "shear5", "0/nut"),
            ("rough", "shear5", "0/nut"),
            ("medium", "shear3", "0/epsilon"),
            ("shear3", "shear5", "0/epsilon"),
        ):
            self.assertEqual(
                [k for k in hashes[a] if hashes[a][k] != hashes[b][k]], [changed]
            )

    def test_archive_decision(self):
        decision, _, terms = study.compare(ARCHIVE)
        self.assertEqual(decision, json.loads((ARCHIVE / "decision.json").read_text()))
        for name in study.ORDER:
            grid = study.grid_for(Case.from_name(name))
            self.assertEqual(terms[name]["outlet"]["all"]["count"], len(grid.levels))

    def test_figure(self):
        self.assertEqual(
            sensitivity_plot.render(ARCHIVE), (ARCHIVE / "profiles.svg").read_text()
        )

    def test_replay_detects_input_difference(self):
        with tempfile.TemporaryDirectory() as d:
            base = tr.ARCHIVE / "measured"
            folder = Path(d)
            (folder / "samples.csv").write_bytes((base / "samples.csv").read_bytes())
            run = json.loads((base / "run.json").read_text())
            run["input_sha256"]["0/U"] = "different"
            (folder / "run.json").write_text(json.dumps(run))
            result = replay.compare(folder)
            self.assertFalse(result["same_inputs"])
            self.assertTrue(result["same_build"])
            self.assertTrue(result["same_checks"])
            self.assertEqual(
                max(result["max_absolute_sample_difference_SI"].values()), 0
            )

    def test_unscored_velocity_component_must_be_finite(self):
        field = "internalField nonuniform List<vector>\n1\n(\n(3 -2 1)\n)\n;"
        self.assertEqual(tr.check_velocity(field, 1), 2)
        with self.assertRaises(ValueError):
            tr.check_velocity(field.replace("-2 1", "-2 nan"), 1)
