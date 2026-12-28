import json
import math
import tempfile
import unittest
from pathlib import Path

import building_report as base
import wake
import wake_plot
from building import Mesh, axis
from building_extract import AXIS, POINTS, stencil
from experiment import input_hashes
from wake_extract import surfaces, variables
from wake_report import crossing, rebuild, spread, traction, wall


class Wake(unittest.TestCase):
    def test_band_alignment(self):
        for d in wake.PLAN["domains"]:
            m = wake.grid(d)
            original = Mesh("medium", d)
            self.assertEqual(m.edges[1], original.edges[1])
            self.assertEqual(m.edges[0][:15], original.edges[0][:15])
            self.assertEqual(m.edges[2][:15], original.edges[2][:15])
            self.assertEqual(m.edges[0][27:53:25], [0.04, 0.32])
            self.assertEqual(m.edges[2][14:27:12], [0.16, 0.28])
            for point in POINTS + (AXIS if d == "empty" else []):
                self.assertAlmostEqual(sum(w for _, w in stencil(m, point)), 1.0)
        with self.assertRaises(ValueError):
            axis((0, 1), (4,), ([[1, 2, 1]],))

    def test_wall_sign_and_distance(self):
        self.assertAlmostEqual(traction(-2, 0.000085, 0.005), -0.04)
        for args in [(1, -0.01, 0.01), (1, 0.01, 0), (math.inf, 0.01, 0.01)]:
            with self.assertRaises(ValueError):
                traction(*args)
        self.assertEqual(len(list(surfaces(wake.grid("building")))), 52)

    def test_multiple_changes_and_exact_zero(self):
        r = crossing([(1, -2), (2, 3), (3, -1), (4, 0), (5, 1)])
        self.assertTrue(r["first_negative"])
        self.assertEqual(r["separation_m"], [[2, 3]])
        self.assertEqual(r["return_m"], [[1, 2]])
        self.assertEqual(r["zero_m"], [4])
        with self.assertRaises(ValueError):
            crossing([(2, 1), (1, 1)])

    def test_equivalent_inlets(self):
        for z in wake.grid("empty").centres[2]:
            u, k, e = wake.profile("kEpsilon", z)
            us, ks, w = wake.profile("kOmegaSST", z)
            self.assertEqual((us, ks), (u, k))
            self.assertAlmostEqual(0.09 * k * w, e)
            for name in ("realizableKE", "RNGkEpsilon"):
                self.assertEqual(wake.profile(name, z), (u, k, e))

    def test_pointwise_range(self):
        data = {"a": {0: (0, 0), 1: (3, 1)}, "b": {0: (3, 1), 1: (0, 0)}}
        self.assertAlmostEqual(spread(data, [0, 1], 0)["mean"], 3 / base.H)
        self.assertAlmostEqual(spread(data, [0, 1], 1)["maximum"], 1 / base.H)

    def test_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            for model, d in wake.CASES:
                name = model + "_" + d
                folder = Path(tmp) / name
                wake.setup(folder, model, d)
                meta = json.loads((wake.ARCHIVE / (name + ".json")).read_text())
                self.assertEqual(input_hashes(folder), meta["inputs"])
                self.assertEqual(meta["residual_order"][-1], variables(model)[-1])
                self.assertEqual((folder / "0/omega").exists(), model == "kOmegaSST")
                self.assertEqual((folder / "0/epsilon").exists(), model != "kOmegaSST")

    def test_wall_rejects_missing_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            name = "kEpsilon_building"
            f = name + "_wall.csv"
            lines = (wake.ARCHIVE / f).read_text().splitlines()
            (Path(tmp) / f).write_text("\n".join(lines[:-1]))
            with self.assertRaises(ValueError):
                wall(Path(tmp), name, wake.grid("building"))

    def test_rebuild(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            for model, d in wake.CASES:
                for suffix in [".json", ".csv", "_wall.csv"]:
                    name = model + "_" + d + suffix
                    (tmp / name).write_bytes((wake.ARCHIVE / name).read_bytes())
            result = rebuild(tmp)
            self.assertEqual(len(result["runs"]), 8)
            self.assertEqual(
                result["post_hoc_passing_pairs"]["models"],
                ["kEpsilon", "realizableKE", "RNGkEpsilon"],
            )
            self.assertEqual(
                result["runs"]["kOmegaSST_building"]["checks"],
                {"residual": False, "flux": True, "checkpoint": False},
            )
            self.assertGreater(
                result["model_spread"]["all"]["occupied"]["maximum"],
                result["post_hoc_passing_pairs"]["all"]["occupied"]["maximum"],
            )
            self.assertEqual(
                wake_plot.figure(tmp), (wake.ARCHIVE / "shear.svg").read_text()
            )
            self.assertEqual(
                wake_plot.checkpoint_map(tmp), (wake.ARCHIVE / "sst.svg").read_text()
            )
            for p in tmp.iterdir():
                self.assertEqual(p.read_bytes(), (wake.ARCHIVE / p.name).read_bytes())
