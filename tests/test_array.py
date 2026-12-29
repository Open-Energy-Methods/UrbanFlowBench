"""Case C transfer invariants, independent of OpenFOAM."""

import csv
import json
import math
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree

from array_case import AF, ARCHIVE, CASES, ArrayMesh, direction, profile
from array_extract import HEADER, interpolate, measurements, positions, stencil
from array_report import REF, interval, numerical, paired, read_probes, score


class TestCaseC(unittest.TestCase):
    def test_geometry(self):
        for layout, count in [
            ("empty", 64152),
            ("0D", 61848),
            ("1D", 61560),
            ("2D", 61380),
        ]:
            m = ArrayMesh(layout, 0)
            self.assertEqual(len(m.cells), count)
            self.assertEqual(len(m.index), count)
            self.assertEqual(len(m.inlet), 54 * 22)
            self.assertTrue(all(m.cells[j][0] == 0 for j in m.inlet))

    def test_direction(self):
        self.assertEqual(direction(0), (1, 0))
        dx, dy = direction(45)
        self.assertAlmostEqual(dx, -dy)
        self.assertLess(direction(22.5)[1], 0)
        m = ArrayMesh("2D", 22.5)
        self.assertEqual(len(m.inlet), 2 * 54 * 22)
        self.assertTrue(all(m.cells[j][0] == 0 or m.cells[j][1] == 53 for j in m.inlet))
        self.assertEqual([m.cells[j][2] for j in m.inlet[1020:1028]], list(range(8)))

    def test_approach(self):
        self.assertEqual(profile(0.02)[0], REF)
        for z, u, rms in AF:
            self.assertEqual(profile(z)[:2], (u, 1.5 * rms**2))
        self.assertEqual(profile(2)[:2], profile(1.2)[:2])
        self.assertLess(profile(2)[2], profile(1.2)[2])
        self.assertLess(profile(0.005)[0], profile(0.01)[0])

    def test_interpolation(self):
        pts, _ = measurements()
        for name in ["2D_45", "empty_22.5"]:
            m = ArrayMesh(*CASES[name])
            axes = [[m.centres[j][cell[j]] for cell in m.cells] for j in range(3)]
            for p in positions(name, pts).values():
                wt = stencil(m, p)
                self.assertAlmostEqual(sum(v for _, v in wt), 1)
                self.assertLess(math.dist(interpolate(wt, axes), p), 1e-12)
        with self.assertRaises(ValueError):
            stencil(ArrayMesh("2D", 0), (0, 0, 0.02))

    def test_matrix(self):
        pts, data = measurements()
        self.assertEqual((len(pts), len(data), len(CASES)), (120, 9, 12))
        self.assertEqual(
            set(range(1, 133)) - pts.keys(),
            {1, 2, 3, 34, 35, 36, 37, 46, 55, 100, 101, 102},
        )

    def test_moments(self):
        self.assertEqual(interval([3, 4, 0, 0]), (5, 5))
        self.assertEqual(interval([0, 0, 0, 2]), (0, 2))
        s = score([(1, 2, 3), (4, 2, 3), (2, 2, 2)])
        self.assertEqual((s["below"], s["above"], s["mae"]), (1, 1, 1))
        self.assertAlmostEqual(s["bias"], -1 / 3)
        self.assertAlmostEqual(s["rmse"], math.sqrt(5 / 3))

    def test_signs_and_zero_baseline(self):
        s = paired([(1, 2), (-1, 1), (0, 1), (1, 0)])
        self.assertEqual((s["matches"], s["opposite"], s["ties"]), (1, 1, 2))
        self.assertEqual(s["zero_change_mae"], 0.75)
        self.assertEqual(s["change_mae"], 1.25)

    def test_thresholds(self):
        info = {
            "residual_max": dict.fromkeys(
                ["Ux", "Uy", "Uz", "p", "k", "epsilon"], 0.001
            )
        }
        for t in ("500", "600"):
            info[t] = {"qin": 10, "qout": 10, "min_k": 1, "min_epsilon": 1}
        probes = {1: ([1, 0, 0, 1], [1, 0, 0, 1])}
        self.assertTrue(numerical(info, probes)["passed"])
        info["residual_max"]["p"] = 0.00101
        info["500"]["qout"] = 9
        info["600"]["min_k"] = 0
        probes[1][1][1] = 0.1
        probes[1][1][3] = 0.1
        self.assertEqual(
            set(numerical(info, probes)["failed"]),
            {"residual", "flux_error", "positivity", "velocity_change", "k_change"},
        )

    def test_bad_checkpoint(self):
        with TemporaryDirectory() as work:
            path = Path(work) / "example.csv"
            path.write_text(
                ",".join(HEADER) + "\n1,0,0,0.02," + ",".join(["1"] * 10) + "\n"
            )
            with self.assertRaises(ValueError):
                read_probes(path, {2: (0, 0, 0.02)})

    def test_reconstruct_paired_errors_from_components(self):
        # Independent calculation without the report's norm, pairing or score functions.
        summary = json.loads((ARCHIVE / "summary.json").read_text())
        _, observations = measurements()
        estimate = {}
        for case, values in observations.items():
            with (ARCHIVE / f"{case}.csv").open() as f:
                for row in csv.DictReader(f):
                    estimate[case, int(row["id"])] = math.sqrt(
                        sum(float(row[c + "_600"]) ** 2 for c in "uvw")
                    )
            total = sum(abs(estimate[case, i] - v) for i, v in values.items())
            self.assertAlmostEqual(total / 120, summary["scores"][case]["mae"])
        for case, row in summary["paired"].items():
            base = "0D_" + case.split("_")[1]
            differences = [
                (value - observations[base][i], estimate[case, i] - estimate[base, i])
                for i, value in observations[case].items()
            ]
            self.assertAlmostEqual(
                sum(abs(a - b) for a, b in differences) / 120, row["change_mae"]
            )
            self.assertEqual(sum(a * b > 0 for a, b in differences), row["matches"])

    def test_archived_scores(self):
        s = json.loads((ARCHIVE / "summary.json").read_text())
        self.assertEqual(s["pooled"]["n"], 1080)
        self.assertEqual(len(s["paired"]), 6)
        for row in s["paired"].values():
            self.assertEqual(row["matches"] + row["opposite"] + row["ties"], 120)
        for key in ["comparison", "changes"]:
            ElementTree.parse(ARCHIVE / f"{key}.svg")
