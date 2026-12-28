import csv
import json
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from statistics import mean

from building import ARCHIVE, CASES, PLAN, Mesh, observations
from building_extract import AXIS, POINTS, T, interpolate, stencil
from building_plot import figure, sign_map
from building_report import OBS, REGIONS, numerical, read, rebuild, reversal, stats
from experiment import input_hashes


class CaseA(unittest.TestCase):
    def test_locations(self):
        self.assertEqual(len(observations()), 186)
        self.assertEqual(len(POINTS), 181)
        self.assertEqual(len(set(POINTS) | set(AXIS)), 196)
        self.assertEqual([len(g) for g in REGIONS.values()], [181, 60, 44, 40, 16])

    def test_paired_grids(self):
        for level, (_, b, _, h, _) in PLAN["grids"].items():
            empty, full = Mesh(level, "empty"), Mesh(level, "building")
            self.assertEqual(empty.edges, full.edges)
            self.assertEqual(len(empty.cells) - len(full.cells), b * b * h)
            self.assertTrue(full.index.keys() < empty.index.keys())
            self.assertNotIn("building {", empty.body)
            self.assertIn("building {", full.body)

    def test_trilinear_on_graded_grids(self):
        def function(x, y, z):
            return 1 + x - 3 * y + 4 * z + 2 * x * y * z

        for level in PLAN["grids"]:
            g = Mesh(level, "building")
            data = [
                function(*(a[i] for a, i in zip(g.centres, cell, strict=True)))
                for cell in g.cells
            ]
            for p in POINTS:
                weights = stencil(g, p)
                self.assertAlmostEqual(sum(w for _, w in weights), 1)
                self.assertAlmostEqual(interpolate(weights, [data])[0], function(*p))
            for bad in [
                (0, 0, 0.01),
                (0.04, 0, 0.12),
                (0.04, 0, 0.161),
                (0.1, 0.9, 0.05),
            ]:
                with self.assertRaises(ValueError):
                    stencil(g, bad)

    def test_location_weighting_without_error_cancellation(self):
        scores = stats([[1, -1], [4]])
        self.assertEqual(scores["mae"], 2.5)
        self.assertEqual(scores["row_mae"], 2.0)
        self.assertEqual(scores["bias"], 2.0)

    def test_reversal_bracket(self):
        stations = [
            (p[0], mean(r[4] for r in OBS[p]))
            for p in POINTS
            if p[1:] == (0, 0.01) and p[0] > 0.04
        ]
        self.assertEqual(reversal(stations), [[0.10, 0.16]])
        self.assertFalse(reversal([(0, -1), (0.1, -0.01)]))

    def test_numerical_rejections(self):
        samples, meta = read(ARCHIVE, CASES[0])
        meta["residuals"][str(T)][1] = 0.002
        meta["outflow"] *= 1.1
        samples[POINTS[0]] = (1, 1, 1, 1, 1, 2, 1, 1)
        self.assertFalse(any(numerical(samples, meta)["checks"].values()))
        meta["residuals"].pop(str(T))
        with self.assertRaises(ValueError):
            numerical(samples, meta)

    def test_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            for grid, kind, domain in CASES:
                name = f"{grid}_{kind}_{domain}"
                path = Path(tmp) / name
                Mesh(grid, domain).setup(path, kind)
                info = json.loads((ARCHIVE / (name + ".json")).read_text())
                self.assertEqual(input_hashes(path), info["inputs"])
                self.assertIn(
                    f"writeInterval {PLAN['write_interval']};",
                    (path / "system/controlDict").read_text(),
                )

    def test_archive(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            for case in CASES:
                for ext in (".csv", ".json"):
                    name = "_".join(case) + ext
                    (folder / name).write_bytes((ARCHIVE / name).read_bytes())
            result = rebuild(folder)
            for path in folder.iterdir():
                self.assertEqual(path.read_bytes(), (ARCHIVE / path.name).read_bytes())
            svg = figure(result)
            ET.fromstring(svg)
            plan = sign_map(folder)
            ET.fromstring(plan)
            self.assertEqual(plan, (ARCHIVE / "reversal.svg").read_text())
            self.assertEqual(svg, (ARCHIVE / "profiles.svg").read_text())
            self.assertEqual(len(result["changes"]), 7)
            for label in result["pairs"]:
                with (folder / (label + "_paired.csv")).open() as f:
                    rows = list(csv.DictReader(f))
                self.assertEqual([int(r["ID"]) for r in rows], list(range(1, 187)))
                for r in rows:
                    self.assertAlmostEqual(
                        float(r["U_response"]),
                        float(r["U_building"]) - float(r["U_empty"]),
                    )
                    self.assertAlmostEqual(
                        float(r["U_error"]), float(r["U_building"]) - float(r["U_obs"])
                    )
