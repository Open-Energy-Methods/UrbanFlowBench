"""Case D geometry, sign convention, matching and independent score checks."""

import csv
import json
import math
import unittest
from unittest.mock import patch
from xml.etree import ElementTree

from array_case import direction as case_c_direction
from array_report import numerical
from building_extract import interpolate, stencil
from district import (
    AF,
    ARCHIVE,
    AUDIT,
    BOXES,
    CASES,
    SPEC,
    DistrictMesh,
    direction,
    profile,
)
from district_report import compare_wire, instruments, mirror_count, positions
from district_vtk import replay
from inventory import rows


class TestDistrict(unittest.TestCase):
    def test_shells(self):
        self.assertEqual(len(BOXES), 83)
        self.assertEqual(AUDIT["triangles"], 1572)
        self.assertEqual(AUDIT["duplicate_triangles"], 576)
        self.assertEqual(AUDIT["inward_roof_triangles"], 166)
        self.assertAlmostEqual(
            AUDIT["solid_volume_m3"], 82 * 0.1 * 0.1 * 0.025 + 0.0625**2 * 0.25
        )
        self.assertEqual(
            [box for box in BOXES if box[-1] > 0.025],
            [(-0.03125, 0.03125, -0.03125, 0.03125, 0.25)],
        )
        self.assertEqual(set(BOXES), {(a, b, -d, -c, h) for a, b, c, d, h in BOXES})

    def test_frame(self):
        self.assertEqual(direction(0), (1, 0))
        self.assertGreater(direction(22.5)[1], 0)
        self.assertLess(case_c_direction(22.5)[1], 0)
        self.assertAlmostEqual(direction(45)[1], math.sqrt(0.5))
        mesh = DistrictMesh("district", 22.5)
        self.assertTrue(all(min(mesh.cells[i][:2]) == 0 for i in mesh.inlet))
        self.assertTrue(
            all(mesh.cells[i][0] == 84 or mesh.cells[i][1] == 88 for i in mesh.outlet)
        )
        self.assertEqual(len(mesh.inlet), 18 * (85 + 89))
        self.assertEqual(len(mesh.cells), 128367)

    def test_approach(self):
        for z, u, k in AF:
            self.assertEqual(profile(z)[:2], (u, k))
        self.assertAlmostEqual(profile(0.25)[0], 6.632)
        self.assertAlmostEqual(profile(0.005)[0], 3.833)
        self.assertLess(profile(0.003)[0], 3.833)
        self.assertEqual(profile(1.3)[:2], profile(1.2)[:2])

    def test_probe_reconstruction(self):
        points, _, _ = instruments()
        for name in ("district_0", "empty_45"):
            mesh = DistrictMesh(*CASES[name])
            axes = [[mesh.centres[j][ijk[j]] for ijk in mesh.cells] for j in range(3)]
            if mesh.layout == "district":
                with self.assertRaises(ValueError):
                    stencil(mesh, (0, 0, 0.005))
            else:
                self.assertEqual(len(mesh.cells), 136170)
            for p in positions(name, points).values():
                wt = stencil(mesh, p)
                self.assertLess(math.dist(interpolate(wt, axes), p), 1e-12)

    def test_observation_masks(self):
        pts, wire, therm = instruments()
        self.assertEqual((len(pts), len(wire)), (78, 33))
        self.assertEqual([len(d) for d in therm.values()], [66] * 3)
        self.assertIn(2, therm[0])
        self.assertNotIn(2, wire)
        self.assertLess(wire[5][0], 0)
        self.assertEqual(mirror_count(pts, therm[0]), 33)
        self.assertEqual(set(wire), {i for i in therm[0] if pts[i][1] > 0})

    def test_reject_shifted_id(self):
        def shifted(file):
            for row in rows(file):
                if file == "RS-T_caseD.csv" and row[0] == 1:
                    row = (*row[:2], row[2] + 0.01, *row[3:])
                yield row

        with patch("district_report.rows", shifted), self.assertRaises(ValueError):
            instruments()

    def test_wire_identity(self):
        pts, w, t = instruments()
        perfect = {i: (*v[:3], v[-1], 1.0) for i, v in w.items()}
        s, common, _ = compare_wire(pts, w, t[0], perfect)
        for key in ("U", "V", "W", "M", "k"):
            self.assertEqual(s[key]["mae"], 0.0)
        self.assertLess(common["max_wire_speed_identity_error"], 0.0005)
        self.assertLess(common["max_wire_k_identity_error"], 0.0006)
        self.assertGreater(common["mean_thermistor"], common["mean_wire_M"])

    def test_normalization(self):
        info = {
            "residual_max": dict.fromkeys(("Ux", "Uy", "Uz", "p", "k", "epsilon"), 0)
        }
        for t in ("500", "600"):
            info[t] = {"qin": 10, "qout": 10, "min_k": 1, "min_epsilon": 1}
        # 0.03 m/s passes with Case D's reference speed but fails with C's.
        probes = {1: ([0, 0, 0, 1], [0.03, 0, 0, 1])}
        self.assertTrue(numerical(info, probes, SPEC)["passed"])
        self.assertFalse(numerical(info, probes)["passed"])

    def test_independent_interpolation(self):
        values = {
            (x, y, z): (x, y, z, 1 + x * y + z)
            for x in (-1, 1)
            for y in (0, 1)
            for z in (0, 2)
        }
        row = {
            "x": 0.25,
            "y": 0.75,
            "z": 1,
            "u_600": 0.25,
            "v_600": 0.75,
            "w_600": 1,
            "k_600": 2.1875,
        }
        result = replay(values, [row])
        self.assertEqual(result["max_velocity_difference_m_s"], 0.0)
        self.assertEqual(result["max_k_difference_m2_s2"], 0.0)
        del values[1, 1, 2]
        with self.assertRaises(KeyError):
            replay(values, [row])

    def test_archive_independent_scores(self):
        _, w, t = instruments()
        summary = json.loads((ARCHIVE / "summary.json").read_text())
        self.assertEqual(summary["checks"].keys(), CASES.keys())
        for angle, obs in t.items():
            with (ARCHIVE / f"district_{angle}.csv").open() as f:
                vec = {
                    int(r["id"]): tuple(
                        float(r[k + "_600"]) for k in ("u", "v", "w", "k")
                    )
                    for r in csv.DictReader(f)
                }
            diffs = [
                math.sqrt(sum(c**2 for c in vec[i][:3])) - v for i, v in obs.items()
            ]
            sc = summary["thermistor"][str(angle)]
            self.assertAlmostEqual(sum(map(abs, diffs)) / 66, sc["mae"])
            self.assertAlmostEqual(sum(diffs) / 66, sc["bias"])
            if angle == 0:
                for j, k in enumerate(("U", "V", "W", "k")):
                    mae = (
                        sum(
                            abs(vec[i][j] - v[j if j != 3 else 7]) for i, v in w.items()
                        )
                        / 33
                    )
                    self.assertAlmostEqual(mae, summary["wire"][k]["mae"])
        for key in ("wire", "speeds", "layout"):
            ElementTree.parse(ARCHIVE / f"{key}.svg")
