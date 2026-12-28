"""Interior finite volume checks and offline archive contract."""

import json
import shutil
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree

import balance as b
import balance_data as d
import balance_report as report
from balance_plot import figure
from stress import RUNS


class Operator(unittest.TestCase):
    def test_strain(self):
        for grad in (
            [[0, 2, 0], [-2, 0, 0], [0, 0, 0]],
            [[2, 0, 0], [0, 2, 0], [0, 0, 2]],
        ):
            self.assertAlmostEqual(b.production(grad, 0.2), 0)
        self.assertAlmostEqual(
            b.production([[0, 0, 3], [0, 0, 0], [0, 0, 0]], 0.2), 1.8
        )

    def test_stretched_mesh(self):
        self.assertAlmostEqual(sum(b.DZ), 0.96)
        z = 0.0
        for h, c in zip(b.DZ, b.Z, strict=True):
            self.assertAlmostEqual(z + h / 2, c, places=12)
            z += h
        # A linear shear and constant diffusivity give exact production on the graded grid.
        rows = b.vertical(lambda z: (2 + 3 * z, 1.0, 0.45))
        for r, v, m in rows.values():
            self.assertAlmostEqual(r["k"]["source"], 1.8, places=9)
            self.assertEqual(r["epsilon"]["diff_z"], 0.0)

    def test_diffusion_and_face_orientation(self):
        p = (0, 0, 1)
        cells = {p: (1.0, 0.0, 0.0, 10.0, 10.0, 1.0)}
        flux = {}
        for a in range(3):
            for side in (-1, 1):
                q = d.shift(p, a, side)
                # k = 10 + 3x + 2z^2. The two z neighbours have unequal widths.
                x = q[0]
                z = {0: -0.75, 1: 0, 2: 1.25}[q[2]]
                cells[q] = (1.0, 0.0, 0.0, 10 + 3 * x + 2 * z * z, 10.0, 1.0)
                flux[(*(p if side == 1 else q), a)] = -2.0 if a == 0 else 0.0

        def spacing(q, a):
            return [0.5, 1.0, 1.5][q[2]] if a == 2 else 1.0

        t, v, net = b.evaluate(p, cells, flux, spacing=spacing, nu=0.0)
        self.assertEqual((v, net), (1.0, 0.0))
        for key, value in {
            "diff_z": 4.0,
            "adv_h": -6.0,
            "up_h": -6.0,
            "balance": 0.0,
        }.items():
            self.assertAlmostEqual(t["k"][key], value)
        flux[(*p, 0)] = 1.0
        self.assertEqual(b.evaluate(p, cells, flux, spacing=spacing)[2], 1.0)

    def test_control_refinement(self):
        cases = b.control()
        self.assertAlmostEqual(cases["compatible"]["exact_epsilon_balance"], 0)
        self.assertAlmostEqual(
            cases["configured"]["exact_epsilon_balance"], -0.0255074786
        )
        for c in cases.values():
            for key, expected in (("k", 0.0), ("epsilon", c["exact_epsilon_balance"])):
                err = [abs(t[key] - expected) for t in c["grids"].values()]
                self.assertLess(err[1], err[0] / 3.9)
                self.assertLess(err[2], err[1] / 3.9)
                self.assertLess(err[2], 0.001)

    def test_shear_constraints(self):
        m = report.momentum()
        pts = m["points"]
        self.assertEqual(len(pts), 16)
        self.assertNotIn(0.23, [r["z"] for r in pts])
        self.assertAlmostEqual(sum(r["constant"] - r["total"] for r in pts), 0)
        self.assertAlmostEqual(
            sum((m["top_m"] - r["z"]) * (r["top_zero"] - r["total"]) for r in pts), 0
        )
        for r in pts:
            self.assertAlmostEqual(r["top_zero"], m["dp_kin_dx"] * (r["z"] - 0.96))


class Evidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = report.build()

    def test_complete_domain(self):
        self.assertEqual((len(d.CORE), len(d.CELLS), len(d.FACES)), (94, 380, 425))
        self.assertEqual(set(self.data["final"]), set(RUNS))
        for name, stats in self.data["final"].items():
            self.assertLess(stats["all"]["max_relative_flux_mismatch"], 1e-10)
            for key, v in stats.items():
                for f, refined in self.data["parallel"][RUNS[name][0]].items():
                    self.assertEqual(refined[key]["faces_m"], v["faces_m"])
                    self.assertEqual(refined[key]["count"] * 2, v["count"] * int(f))

    def test_balance_identity(self):
        for stats in self.data["final"].values():
            for v in stats.values():
                for key in ("k", "epsilon"):
                    r = v[key]
                    self.assertAlmostEqual(r["sink"], 1.0)
                    for method, res in (("adv", "balance"), ("up", "upwind_balance")):
                        self.assertAlmostEqual(
                            r[res],
                            r["source"]
                            - 1
                            + r["diff_h"]
                            + r["diff_z"]
                            - r[method + "_h"]
                            - r[method + "_z"],
                        )
                        self.assertGreaterEqual(
                            r["absolute_" + res] + 1e-12, abs(r[res])
                        )

    def test_reject_corruption(self):
        name = "stress18"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for kind in ("faces", "cells"):
                shutil.copy(d.ARCHIVE / f"{name}_{kind}.csv", root)
            path = root / f"{name}_faces.csv"
            lines = path.read_text().splitlines()
            for bad in (
                lines[:-1],
                lines + [lines[-1]],
                lines[:1] + [lines[1].rsplit(",", 1)[0] + ",nan"] + lines[2:],
            ):
                path.write_text("\n".join(bad))
                with self.assertRaises(ValueError):
                    d.load(root, name)
            shutil.copy(d.ARCHIVE / path.name, path)
            path = root / f"{name}_cells.csv"
            lines = path.read_text().splitlines()
            row = 1 + d.CELLS.index(d.CORE[0])
            values = lines[row].split(",")
            values[3] = "99"
            lines[row] = ",".join(values)
            path.write_text("\n".join(lines))
            with self.assertRaisesRegex(ValueError, "Mismatch"):
                d.load(root, name)

    def test_report_and_figure(self):
        text = report.render(self.data)
        self.assertEqual(text, (d.ARCHIVE / "summary.json").read_text())
        svg = figure(json.loads(text))
        ElementTree.fromstring(svg)
        self.assertEqual(svg, (d.ARCHIVE / "budget.svg").read_text())
