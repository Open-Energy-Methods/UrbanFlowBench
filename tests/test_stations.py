"""Protect the three-station comparison and its distinction from qualification."""

import csv
import json
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree

import stations as st
from stations_plot import figure
from stations_report import differences, peak, rebuild
from stations_verify import value
from stress import RUNS


class Interpolation(unittest.TestCase):
    def test_linear_flow_cancels(self):
        r = differences((1, 2, 3), 2)
        self.assertEqual(r["end_change_pct"], 100)
        self.assertEqual(r["mean_shift_pct"], 0)
        self.assertEqual(r["shift_pp"], 0)

    def test_denominators(self):
        r = differences((2, 4, 9), 8)
        self.assertEqual(r["centre_error_pct"], -50)
        self.assertEqual(r["mean_error_pct"], -37.5)
        self.assertEqual(r["mean_shift_pct"], 25)
        self.assertEqual(r["shift_pp"], 12.5)
        self.assertIsNone(differences((2, 4, 9))["shift_pp"])

    def test_graded_bilinear(self):
        def exact(x, z):
            return 4.2 + 3 * x - z + 6 * x * z

        data = {(x, y, z): (exact(st.GRID.x[x], st.GRID.z[z]),) for x, y, z in st.KEYS}
        for x in st.STATIONS:
            for z in st.PLAN["heights_m"]:
                self.assertAlmostEqual(st.sample(data, x, z, 0), exact(x, z), places=12)
        with self.assertRaises(ValueError):
            st.sample(data, 0.0, 0.31, 0)
        with self.assertRaises(ValueError):
            st.bracket(-0.9)

    def test_vertical_first(self):
        field = [float(i % 62) + 2 * (i // 682) for i in range(682 * 3)]
        self.assertAlmostEqual(value(field, 21, 0.06, [0.01, 0.04, 0.12]), 20.5 + 2.5)

    def test_invalid_data(self):
        for v in (0, -1, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                differences((1, v, 2))
            with self.assertRaises(ValueError):
                differences((1, 1, 2), v)

    def test_peak_keeps_sign_and_height(self):
        a = peak([{"z_m": 1, "d": -3}, {"z_m": 2, "d": 2}], "d")
        self.assertEqual(a, {"z_m": 1, "signed": -3, "absolute": 3})


class Evidence(unittest.TestCase):
    def test_archive_geometry(self):
        self.assertEqual(
            [st.bracket(x) for x in st.STATIONS], [(12, 13), (20, 21), (28, 29)]
        )
        for name in RUNS:
            samples = st.load(st.ARCHIVE, name)
            self.assertEqual(len(samples), 288)
            old, _ = st.tr.read(st.PRIOR / name)
            self.assertEqual(len(old.keys() & samples.keys()), 96)

    def test_incomplete_or_corrupt(self):
        name = "stress18"
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            path = folder / f"{name}.csv"
            lines = (st.ARCHIVE / path.name).read_text().splitlines()
            for bad in (
                lines[:-1],
                lines + [lines[-1]],
                lines[:1] + [lines[2]] + lines[2:],
            ):
                path.write_text("\n".join(bad))
                with self.assertRaises(ValueError):
                    st.load(folder, name)
            i = next(i for i, row in enumerate(lines) if row.startswith("20,"))
            for val in ("nan", "-1", "9"):
                bad = lines[:]
                bad[i] = lines[i].rsplit(",", 1)[0] + "," + val
                path.write_text("\n".join(bad))
                with self.assertRaises(ValueError):
                    st.load(folder, name)

    def test_historical_and_averaged_profiles(self):
        with (st.PRIOR / "profiles.csv").open() as stream:
            old = {(r["case"], r["z_m"]): r for r in csv.DictReader(stream)}
        with (st.ARCHIVE / "profiles.csv").open() as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual(len(rows), 306)
        for r in rows:
            q = r["field"]
            self.assertEqual(
                float(r["centre"]), float(old[r["case"], r["z_m"]][q + "_centre"])
            )
            a, b, c = (float(r[k]) for k in ("upstream", "centre", "downstream"))
            self.assertAlmostEqual((a + b + c) / 3, float(r["mean"]))
            if q == "epsilon":
                self.assertTrue(
                    all(
                        not r[v]
                        for v in (
                            "observed",
                            "shift_pp",
                            "mean_error_pct",
                            "centre_error_pct",
                        )
                    )
                )
            else:
                self.assertAlmostEqual(
                    float(r["mean_error_pct"]) - float(r["centre_error_pct"]),
                    float(r["shift_pp"]),
                )

    def test_regeneration(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            for name in RUNS:
                path = folder / f"{name}.csv"
                path.write_bytes((st.ARCHIVE / path.name).read_bytes())
            stats = rebuild(folder)
            self.assertEqual(stats["primary"], "stress18")
            self.assertEqual(set(stats["runs"]), set(RUNS))
            self.assertEqual(
                stats, json.loads((st.ARCHIVE / "summary.json").read_text())
            )
            for f in ("summary.json", "profiles.csv"):
                self.assertEqual(
                    (folder / f).read_bytes(), (st.ARCHIVE / f).read_bytes()
                )
            svg = figure(folder)
            ElementTree.fromstring(svg)
            self.assertEqual(svg, (st.ARCHIVE / "comparison.svg").read_text())
