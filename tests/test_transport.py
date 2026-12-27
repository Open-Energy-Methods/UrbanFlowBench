import copy
import json
import math
import tempfile
import unittest
from pathlib import Path

import experiment as exp
import transport as tr
import transport_plot as plot


class Inlets(unittest.TestCase):
    def test_interpolation(self):
        for z, u, k in exp.DATA:
            self.assertEqual(exp.inlet("measured", z)[:2], (u, k))
        self.assertAlmostEqual(exp.inlet("measured", 0.015)[0], (2.935 + 3.175) / 2)
        self.assertEqual(exp.inlet("measured", 0.91)[:2], exp.DATA[-1][1:])
        self.assertLess(exp.inlet("measured", 0.003)[0], exp.DATA[0][1])
        for z in [0, -1, float("nan")]:
            with self.assertRaises(ValueError):
                exp.inlet("measured", z)

    def test_sensitivities(self):
        for z in exp.Z:
            base = exp.inlet("measured", z)
            self.assertEqual(exp.inlet("rougher", z), base)
            for name, mult in [("half", 0.5), ("double", 2)]:
                alt = exp.inlet(name, z)
                self.assertEqual(alt[:2], base[:2])
                self.assertAlmostEqual(alt[2], mult * base[2])
            self.assertTrue(all(v > 0 for v in base))

    def test_equilibrium(self):
        self.assertAlmostEqual(exp.inlet("equilibrium", 0.16)[0], 4.491)
        for z in exp.Z:
            _u, k, eps = exp.inlet("equilibrium", z)
            self.assertAlmostEqual(
                eps, exp.CMU**0.75 * k**1.5 / (exp.KAPPA * (z + exp.Z0))
            )

    def test_full_domain(self):
        self.assertEqual(exp.N, 55924)
        self.assertEqual(exp.Z[tr.LEVELS[0]], 0.01)
        self.assertEqual(len(tr.MEASURED), 17)
        self.assertEqual(len(tr.PROBES), 9 * 47)
        self.assertEqual(len(tr.KEYS), 472)
        self.assertLess(exp.Z[-1], 0.96)
        self.assertEqual(exp.Z, sorted(set(exp.Z)))
        with tempfile.TemporaryDirectory() as d:
            root = Path(d) / "wall"
            exp.setup(root, "rougher")
            mesh = (root / "system/blockMeshDict").read_text()
            self.assertIn("62 11 82", mesh)
            self.assertNotIn("type empty", mesh)
            self.assertIn("z0 uniform 0.0002", (root / "0/nut").read_text())
            self.assertIn("nonuniform List<vector>\n902", (root / "0/U").read_text())
            with self.assertRaises(FileExistsError):
                exp.setup(root, "measured")

    def test_centre_interpolation(self):
        values = {
            (x, y, i): (1, 2, 3, (x - 20.5) * 0.04 + 2 * exp.Z[i], 0, 0)
            for x, y, i in tr.KEYS
        }
        for z, u, k in tr.MEASURED:
            self.assertAlmostEqual(tr.centre(values, z, 0), 2 * z)

    def test_selection_rejects_diagnostics_and_breaks_ties(self):
        reports = {
            s: {"passed": True, "tunnel_pct": {"U": 2, "k": 6}}
            for s in exp.SPEC["cases"]
        }
        self.assertEqual(tr.select(reports), "equilibrium")
        reports["measured"]["tunnel_pct"]["k"] = 5
        self.assertEqual(tr.select(reports), "measured")
        for name in ("measured", "equilibrium"):
            reports[name]["passed"] = False
        self.assertIsNone(tr.select(reports))


class Evidence(unittest.TestCase):
    def test_rebuild(self):
        self.assertEqual(
            tr.rebuild(tr.ARCHIVE),
            json.loads((tr.ARCHIVE / "decision.json").read_text()),
        )
        self.assertEqual(
            plot.figure(plot.profiles(tr.ARCHIVE)),
            (tr.ARCHIVE / "plane.svg").read_text(),
        )

    def test_solver_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name in exp.SPEC["cases"]:
                p = Path(tmp) / name
                exp.setup(p, name)
                _, run = tr.read(tr.ARCHIVE / name)
                self.assertEqual(exp.input_hashes(p), run["input_sha256"])

    def test_missing_and_duplicate(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "samples.csv"
            rows = (tr.ARCHIVE / "measured/samples.csv").read_text().splitlines()
            for altered in [rows[:-1], rows + rows[1:2]]:
                p.write_text("\n".join(altered))
                with self.assertRaises(ValueError):
                    tr.read(p.parent)

    def test_invalid_flux_and_residual(self):
        samples, run = tr.read(tr.ARCHIVE / "measured")
        for val in (0, -1, math.inf):
            with self.assertRaises(ValueError):
                tr.score("measured", samples, dict(run, q_in=val))
        bad = copy.deepcopy(run)
        bad["residuals"].pop("1600")
        with self.assertRaises(ValueError):
            tr.score("measured", samples, bad)

    def test_local_spike_fails_even_with_good_average(self):
        samples, run = tr.read(tr.ARCHIVE / "equilibrium")
        exact = {p: exp.inlet("equilibrium", exp.Z[p[-1]]) * 2 for p in samples}
        clean = tr.score("equilibrium", exact, run)
        self.assertTrue(clean["checks"]["drift"])
        self.assertFalse(clean["checks"]["tunnel"])
        key = min(tr.PROBES)
        vals = exact[key]
        exact[key] = vals[:3] + (vals[3] * 1.051,) + vals[4:]
        report = tr.score("equilibrium", exact, run)
        self.assertFalse(report["checks"]["drift"])
        self.assertFalse(report["checks"]["stationarity"])
