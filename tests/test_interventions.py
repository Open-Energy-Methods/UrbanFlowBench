"""Geometry invariants, decision boundaries and independent Case D pair checks."""

import csv
import json
import math
import unittest
from xml.etree import ElementTree

from building import axis
from building_extract import stencil
from intervention_report import HOT, LIMIT, TARGET, compare
from interventions import ARCHIVE, CASES, SPEC, ScenarioMesh, added_volume, points


class TestInterventions(unittest.TestCase):
    def test_single_cell_bands(self):
        self.assertEqual(axis([0, 1, 2], [1, 2], [1, 1]), [0, 1, 1.5, 2])
        for count, ratio in ((1, 2), (0, 1)):
            with self.assertRaises(ValueError):
                axis([0, 1], [count], [ratio])

    def test_matched_geometry(self):
        base = ScenarioMesh("baseline", 45)
        for layout, count in [("canopy", 15), ("windbreak", 6), ("podium", 325)]:
            m = ScenarioMesh(layout, 45)
            self.assertEqual(base.edges, m.edges)
            self.assertTrue(m.index.keys() < base.index.keys())
            removed = base.index.keys() - m.index.keys()
            self.assertEqual(len(removed), count)
            volume = math.fsum(
                math.prod(m.edges[j][i + 1] - m.edges[j][i] for j, i in enumerate(ijk))
                for ijk in removed
            )
            self.assertAlmostEqual(volume, added_volume(layout), places=13)
            bounds = SPEC["bounds_m"][layout]
            for ijk in removed:
                for j, i in enumerate(ijk):
                    self.assertTrue(bounds[2 * j] < m.centres[j][i] < bounds[2 * j + 1])
            for p in points().values():
                # Identical physical cells and weights, even when cell labels differ.
                def physical(mesh, point):
                    return [(mesh.cells[i], w) for i, w in stencil(mesh, point)]

                self.assertEqual(physical(base, p), physical(m, p))

    def test_masks(self):
        self.assertEqual(TARGET, {25, 31, 35, 39})
        self.assertTrue(TARGET < points().keys())
        self.assertEqual(len(points().keys() - TARGET), 62)
        self.assertEqual(len(CASES), 8)

    def test_screen_boundaries(self):
        base = {**dict.fromkeys(TARGET, 5.0), 1: 0.0, 2: HOT}
        candidate = {**dict.fromkeys(TARGET, 4.5), 1: LIMIT, 2: HOT}
        self.assertTrue(compare(base, candidate, True)["passed"])
        self.assertFalse(compare(base, candidate, False)["passed"])
        candidate[1] = math.nextafter(LIMIT, math.inf)
        self.assertEqual(compare(base, candidate, True)["excess_rise_ids"], [1])
        candidate[1] = 0.0
        base[2] = HOT - 0.01
        result = compare(base, candidate, True)
        self.assertEqual(result["new_hotspot_ids"], [2])
        self.assertFalse(result["passed"])

    def test_peak_can_fail_with_mean_reduction(self):
        base = {**dict.fromkeys(TARGET, 4.0), 1: 1.0}
        candidate = {**dict.fromkeys(TARGET, 2.0), 1: 1.0, 31: 4.1}
        result = compare(base, candidate, True)
        self.assertTrue(result["criteria"]["target_mean"])
        self.assertFalse(result["criteria"]["target_peak"])
        self.assertFalse(result["passed"])

    def test_invalid_points(self):
        base = {**dict.fromkeys(TARGET, 4.0), 1: 1.0}
        for data in (
            dict.fromkeys(TARGET, 4.0),
            {**base, 1: float("nan")},
            {**base, 1: -1},
        ):
            with self.assertRaises(ValueError):
                compare(base, data, True)

    def test_scores_from_components(self):
        summary = json.loads((ARCHIVE / "summary.json").read_text())
        self.assertEqual(summary["numerical"].keys(), CASES.keys())
        speeds = {}
        for name in CASES:
            with (ARCHIVE / f"{name}.csv").open() as f:
                speeds[name] = {
                    int(row["id"]): math.sqrt(
                        sum(float(row[k + "_600"]) ** 2 for k in "uvw")
                    )
                    for row in csv.DictReader(f)
                }
            self.assertEqual(speeds[name].keys(), points().keys())
        for name, (layout, angle) in CASES.items():
            if layout == "baseline":
                continue
            b = speeds[f"baseline_{angle}"]
            c = speeds[name]
            s = summary["pairs"][name]
            self.assertAlmostEqual(
                s["mean_reduction"],
                1 - sum(c[i] for i in TARGET) / sum(b[i] for i in TARGET),
            )
            outside = sorted(c.keys() - TARGET)
            self.assertEqual(
                s["excess_rise_ids"], [i for i in outside if c[i] - b[i] > 0.3833]
            )
            self.assertEqual(
                s["new_hotspot_ids"], [i for i in outside if b[i] < 4.79125 <= c[i]]
            )
            self.assertAlmostEqual(
                s["largest_outside_change"], max(c[i] - b[i] for i in outside)
            )
        self.assertEqual(
            summary["both_angles"],
            dict.fromkeys(("canopy", "windbreak", "podium"), False),
        )

    def test_evidence(self):
        vtk = json.loads((ARCHIVE / "vtk_check.json").read_text())
        self.assertEqual(vtk.keys(), CASES.keys())
        self.assertEqual(sum(r["points"] for r in vtk.values()), 528)
        for key in ["changes", "layouts"]:
            ElementTree.parse(ARCHIVE / f"{key}.svg")
        with (ARCHIVE / "changes.csv").open() as f:
            data = list(csv.DictReader(f))
        self.assertEqual(len(data), 396)
        self.assertEqual(
            len({(r["layout"], r["angle_deg"], r["id"]) for r in data}), 396
        )
