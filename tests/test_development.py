"""Tests for the frozen v0.3.6 layout, contrasts, gates and evidence."""

import csv
import json
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree

import transport as tr
from development import ARCHIVE, PLAN, RUNS, WALL, setup
from development_plot import figure
from development_report import (
    STATIONS,
    compare,
    contrast,
    differences,
    evaluate,
    fingerprint,
    layout,
    pair,
    profiles,
    rebuild,
)
from experiment import FIELDS, SPEC
from stress import ARCHIVE as PRIOR


class Design(unittest.TestCase):
    def test_grid_positions(self):
        for name, (distance, _) in RUNS.items():
            g = layout(name)
            self.assertEqual(len(g.keys), 664)
            self.assertEqual(len(g.probes), 423)
            self.assertEqual(g.x[g.xs[1]], -0.02)
            self.assertEqual(g.x[-1], 1.62)
            self.assertEqual(g.nx, {0.52: 54, 0.84: 62, 1.16: 70}[distance])
            self.assertAlmostEqual(g.x[0], 0.02 - distance)
            for x in STATIONS:
                a, b = pair(g, x)
                self.assertAlmostEqual(g.x[a], x - 0.02)
                self.assertAlmostEqual(g.x[b], x + 0.02)
            self.assertEqual(pair(g, round(0.84 - distance, 2)), (20, 21))
            with self.assertRaises(ValueError):
                pair(g, 1.64)

    def test_three_distances_two_ceilings(self):
        self.assertEqual(len(RUNS), 6)
        self.assertEqual(
            {tuple(row) for row in RUNS.values()},
            {(x, top) for x in (0.52, 0.84, 1.16) for top in ("wall", "symmetryPlane")},
        )
        self.assertEqual(PLAN["inlet"], "stress18")
        self.assertEqual(PLAN["fixed_fetch_m"], 0.84)

    def test_boundary_changes_only(self):
        with tempfile.TemporaryDirectory() as work:
            for n in ("52", "84", "116"):
                a, b = Path(work) / ("sym" + n), Path(work) / ("wall" + n)
                setup(a, a.name)
                setup(b, b.name)
                for k, v in WALL.items():
                    expected = (
                        (a / "0" / k)
                        .read_text()
                        .replace(
                            "top { type symmetryPlane; }", "top { type " + v + " }"
                        )
                    )
                    self.assertIn("top { type " + v + " }", expected)
                    self.assertEqual((b / "0" / k).read_text(), expected)
                for folder in ("constant", "system"):
                    for path in (a / folder).iterdir():
                        expected = path.read_text().replace(
                            "top { type symmetryPlane;", "top { type wall;"
                        )
                        self.assertEqual((b / folder / path.name).read_text(), expected)
                with self.assertRaises(FileExistsError):
                    setup(a, a.name)

    def test_reference_hashes(self):
        source = json.loads((PRIOR / "stress18/run.json").read_text())
        self.assertEqual(fingerprint("sym84"), source["input_sha256"])

    def test_manufactured_travel(self):
        def plane(name):
            g = layout(name)
            d = RUNS[name][0]
            vals = {
                p: (1.0,) * 3
                + tuple(2 + j + (g.x[p[0]] + d) * (1 + g.z[p[2]]) for j in range(3))
                for p in g.keys
            }
            return profiles(g, vals)

        base = plane("sym84")
        for name, direction in [("sym52", -1), ("sym116", 1)]:
            p = plane(name)
            fixed = differences(p, base, 0.0)
            same = differences(p, base, -direction * 0.32)
            for q in FIELDS:
                self.assertGreater(fixed[q]["signed_pct"] * direction, 0)
                self.assertAlmostEqual(same[q]["absolute_pct"], 0.0)

    def test_signed_contrasts(self):
        a, b = [
            {"drift_pct": {"U": x}, "tunnel_pct": {"U": -x + 8}} for x in (4.0, 7.0)
        ]
        self.assertEqual(
            contrast(a, b), {"drift_pct": {"U": -3.0}, "tunnel_pct": {"U": 3.0}}
        )
        with self.assertRaises(ValueError):
            compare({}, {})


class Evidence(unittest.TestCase):
    def test_rebuild(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            for name in RUNS:
                (folder / name).mkdir()
                for fn in ("samples.csv", "run.json"):
                    (folder / name / fn).write_bytes((ARCHIVE / name / fn).read_bytes())
            stats = rebuild(folder)
            svg = figure(stats)
            ElementTree.fromstring(svg)
            self.assertEqual(svg, (ARCHIVE / "comparison.svg").read_text())
            self.assertEqual(stats["limits"], SPEC["limits"])
            self.assertEqual(len(stats["change_pp"]), 7)
            self.assertEqual(len(stats["distance_control"]), 4)
            self.assertEqual(
                stats["passed_screen"],
                [n for n in RUNS if all(stats["runs"][n]["checks"].values())],
            )
            for fn in ("summary.json", "profiles.csv"):
                self.assertEqual(
                    (folder / fn).read_bytes(), (ARCHIVE / fn).read_bytes()
                )

    def test_profiles(self):
        raw = json.loads((ARCHIVE / "summary.json").read_text())
        with (ARCHIVE / "profiles.csv").open() as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual(len(rows), 306)
        for name, (d, _) in RUNS.items():
            selected = [r for r in rows if r["case"] == name]
            self.assertEqual(
                {(float(r["x_m"]), float(r["z_m"])) for r in selected},
                {(x, z) for x in STATIONS for z, _, _ in tr.MEASURED},
            )
            for r in selected:
                self.assertAlmostEqual(
                    d + float(r["x_m"]), float(r["distance_from_inlet_m"])
                )
                if float(r["x_m"]) != 0:
                    self.assertFalse(r["k_centre_error_pct"] or r["U_centre_error_pct"])
            for q in FIELDS[:2]:
                peak = max(
                    abs(float(r[q + "_centre_error_pct"]))
                    for r in selected
                    if float(r["x_m"]) == 0.0
                )
                self.assertAlmostEqual(peak, raw["runs"][name]["tunnel_pct"][q])

    def test_reject_bad_evidence(self):
        name = "wall52"
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            (root / name).mkdir()
            path = root / name / "samples.csv"
            data = (ARCHIVE / name / "samples.csv").read_text()
            path.write_text(data)
            meta = json.loads((ARCHIVE / name / "run.json").read_text())
            run = root / name / "run.json"
            run.write_text(json.dumps({**meta, "input_sha256": {}}))
            with self.assertRaisesRegex(ValueError, "Unexpected inputs"):
                evaluate(name, root)
            run.write_text(json.dumps(meta))
            path.write_text(data.rsplit("\n", 2)[0])
            with self.assertRaisesRegex(ValueError, "probes"):
                evaluate(name, root)
            path.write_text(data)
            meta["mesh"]["top"] = "symmetryPlane"
            run.write_text(json.dumps(meta))
            with self.assertRaisesRegex(ValueError, "mesh"):
                evaluate(name, root)

    def test_reference_is_same_experiment(self):
        new, _ = evaluate("sym84", ARCHIVE)
        original = json.loads((PRIOR / "decision.json").read_text())["runs"]["stress18"]
        self.assertTrue(new["replay"]["same_inputs"])
        self.assertEqual(new["replay"]["overlapping_cells"], 472)
        self.assertEqual(new["checks"], original["checks"])

    def test_fixed_distance_uses_shifted_rows(self):
        d = json.loads((ARCHIVE / "summary.json").read_text())["distance_control"]
        with (ARCHIVE / "profiles.csv").open() as stream:
            records = list(csv.DictReader(stream))
        for name, stats in d.items():
            ref = stats["reference"]
            self.assertEqual(RUNS[ref][1], RUNS[name][1])
            for q in FIELDS:

                def profile_at_distance(n, key=q):
                    return {
                        row["z_m"]: float(row[key])
                        for row in records
                        if row["case"] == n and row["distance_from_inlet_m"] == "0.84"
                    }

                a, b = profile_at_distance(name), profile_at_distance(ref)
                self.assertEqual(len(a), 17)
                expected = max(100 * abs(a[z] - b[z]) / b[z] for z in a)
                self.assertAlmostEqual(
                    expected, stats["fixed_fetch"][q]["absolute_pct"]
                )
