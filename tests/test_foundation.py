import json
from pathlib import Path
import tempfile
import unittest
from xml.etree import ElementTree

import audit
import drift
import inventory
import pilot

RESULTS = audit.ROOT / "results"


class EvaluationFiles(unittest.TestCase):
    def test_inventory(self):
        actual = inventory.summarize()
        self.assertEqual(actual, json.loads((RESULTS/"coverage.json").read_text()))
        self.assertEqual(actual["approach_heights"], {"C": 16, "D": 13})
        g = actual["coverage_by_case_series_degrees"]
        self.assertEqual(len(g), 13)
        for h in ("0D", "1D", "2D"):
            for wd in (0, 22.5, 45):
                self.assertEqual(g[f"C/{h}/{wd}"], {"valid":120, "missing":0})
        self.assertEqual(g["D/hotwire/0"], {"valid":33, "missing":45})
        for wd in (0, 22.5, 45):
            self.assertEqual(g[f"D/thermistor/{wd}"], {"valid":66, "missing":12})

    def test_missing_is_distinct_from_reversed_flow(self):
        rows = list(inventory.rows("RS-S_caseD.csv"))
        self.assertTrue(any(r[4] is not None and r[4]<0 for r in rows))
        self.assertTrue(any(r[4] is None for r in rows))
        self.assertFalse(any(-999.9 in r for r in rows))

    def test_map_reference(self):
        doc = ElementTree.fromstring(audit.plot(*audit.load()))
        titles = doc.findall(".//{*}circle/{*}title")
        self.assertAlmostEqual(float(titles[0].text), .209/4.491, places=3)


class Foundation(unittest.TestCase):
    def test_surface(self):
        block = pilot.Block()
        self.assertEqual(block.stl(), (RESULTS/"caseA.stl").read_text())
        self.assertEqual(block.stl().count("facet normal"), 12)
        self.assertAlmostEqual(block.bounds()["blockage"], 1/126)
        self.assertAlmostEqual(block.bounds()["x"][0], -.84)
        self.assertAlmostEqual(block.bounds()["x"][1], 1.64)

    def test_clearances(self):
        with self.assertRaises(ValueError):
            pilot.Block().bounds(down=9)
        with self.assertRaises(ValueError):
            pilot.Block(width=1).bounds()
        with self.assertRaises(ValueError):
            pilot.Block(height=-1).stl()

    def test_inlet(self):
        u, k, eps = pilot.profile(.16, 4.491)
        self.assertAlmostEqual(u, 4.491)
        self.assertAlmostEqual(k, .207591752333)
        self.assertAlmostEqual(eps, .236767362225)
        with self.assertRaises(ValueError):
            pilot.profile(.01, 4.491, 0)

    def test_generation(self):
        with tempfile.TemporaryDirectory() as tmp:
            case = Path(tmp)/"abl"
            pilot.generate(case)
            self.assertIn("(124 1 240)", (case/"system/blockMeshDict").read_text())
            self.assertIn("atmBoundaryLayerInletEpsilon", (case/"0/epsilon").read_text())
            with self.assertRaises(FileExistsError):
                pilot.generate(case)
            case = Path(tmp)/"other"
            pilot.generate(case, 2400, True)
            self.assertIn("(124 1 245)", (case/"system/blockMeshDict").read_text())
            self.assertIn("endTime 2400;", (case/"system/controlDict").read_text())

    def test_heights(self):
        for refined, count in ((False,240),(True,245)):
            z = drift.heights(refined)
            self.assertEqual(len(z), count)
            self.assertEqual(z[drift.levels(z)[0]], .01)
            self.assertEqual(z[-1], .958)
            self.assertEqual(sorted(set(z)), z)

    def test_raw_parser(self):
        self.assertEqual(drift.numbers("nonuniform List<vector> 1\n(\n(-2 0 0)\n)\n;",1), [-2.])
        with self.assertRaises(ValueError):
            drift.numbers("nonuniform List<scalar> 1\n(\nnan\n)\n;",1)

    def test_archived_scores(self):
        for name in ("pilot", "extended", "refined"):
            folder = RESULTS / name
            data = drift.read(folder/"profiles.csv")
            report = json.loads((folder/"summary.json").read_text())
            self.assertEqual(drift.score(data, name=="refined"), report["drift"])
            self.assertEqual(len(report["drift"]), 2)
            self.assertTrue(all(v < 1e-5 for v in report["relative_flux_imbalance"].values()))

    def test_incomplete_or_corrupt_grid(self):
        data = drift.read(RESULTS/"pilot/profiles.csv")
        for rows in (data[1:], data + data[:1], []):
            with self.assertRaises(ValueError):
                drift.score(rows)

    def test_inlet_mismatch(self):
        from inflow import compare
        table = compare()
        self.assertEqual(table, json.loads((RESULTS/"inflow.json").read_text()))
        roof = next(r for r in table if r["z_m"] == .16)
        self.assertEqual(roof["U_bias_pct"], 0)
        self.assertLess(roof["k_bias_pct"], -65)

    def test_plot_rebuild(self):
        import compare
        self.assertEqual(compare.figure(), (RESULTS/"drift.svg").read_text())
