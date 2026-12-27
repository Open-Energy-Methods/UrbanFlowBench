import hashlib
import unittest
import xml.etree.ElementTree as ET

import audit


class Measurements(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.af, cls.rs = audit.load()
        cls.report = audit.summarize(cls.af, cls.rs)

    def test_inventory(self):
        self.assertEqual((len(self.af), len(self.rs)), (24, 186))
        self.assertEqual(self.report["distinct_locations"], 181)
        self.assertEqual({row[0] for row in self.rs}, set(range(1, 187)))

    def test_axis_order_and_reference(self):
        self.assertEqual(self.report["dimensions_WDH_m"], [.08, .08, .16])
        self.assertEqual(self.report["U_at_H_m_s"], 4.491)
        self.assertEqual(dict(row[:2] for row in self.af)[.01], 2.935)

    def test_repeated_locations(self):
        pairs = self.report["repeated_locations"]
        self.assertEqual([p["ids"] for p in pairs],
                         [[1, 67], [27, 95], [37, 103], [47, 111], [57, 119]])
        self.assertEqual(max(p["range_UVW_m_s"][2] for p in pairs), .278)

    def test_turbulence_energy_rounding(self):
        self.assertLessEqual(self.report["max_abs_k_roundoff_m2_s2"], .0005)

    def test_repeated_id(self):
        with self.assertRaisesRegex(ValueError, "ID"):
            audit.group_points(self.rs + [self.rs[0]])

    def test_corruption(self):
        with self.assertRaisesRegex(ValueError, "differs"):
            audit.read_rows(b"garbage", audit.AF, "0"*32)

    def test_nonfinite(self):
        raw = (",".join(audit.HEADERS[audit.AF]) + "\n1,nan,1,1,1,1").encode()
        with self.assertRaisesRegex(ValueError, "nonfinite"):
            audit.read_rows(raw, audit.AF, hashlib.md5(raw, usedforsecurity=False).hexdigest())

    def test_coordinates(self):
        with self.assertRaisesRegex(ValueError, "origin"):
            audit.group_points([(1., 0, 0, .1)])

    def test_height_order(self):
        with self.assertRaisesRegex(ValueError, "strictly"):
            audit.summarize(self.af[::-1], self.rs)

    def test_display_locations(self):
        root = ET.fromstring(audit.plot(self.af, self.rs))
        samples = root.findall(".//{*}circle/{*}title")
        self.assertEqual(len(samples), 60)
        self.assertTrue(any(float(t.text) < 0 for t in samples))
