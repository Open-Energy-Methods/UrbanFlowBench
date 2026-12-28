import json
import tempfile
import unittest
from pathlib import Path

import building_report as base
import diagnostics as diag
import diagnostics_plot as plot
import wake
from building_extract import POINTS, stencil
from diagnostics_extract import columns
from diagnostics_report import MONITOR, extra_rows, history, interval, native, rebuild
from experiment import input_hashes


class Diagnostics(unittest.TestCase):
    def test_vertical_refinement(self):
        for domain, count in [("building", 112952), ("empty", 115500)]:
            old = wake.grid(domain)
            new = diag.grid("lower", domain)
            self.assertEqual(len(new.cells), count)
            self.assertEqual(old.edges[:2], new.edges[:2])
            self.assertEqual(old.edges[2][14:], new.edges[2][28:])
            self.assertAlmostEqual(old.centres[2][0], 2 * new.centres[2][0])
            for point in POINTS:
                self.assertAlmostEqual(sum(w for _, w in stencil(new, point)), 1)
        self.assertEqual(len(list(columns(new))), 351)
        self.assertEqual(len(list(columns(old))), 234)
        with self.assertRaises(ValueError):
            list(columns(wake.grid("building")))

    def test_one_change_at_a_time(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name, (variant, domain) in diag.CASES.items():
                path = Path(tmp) / name
                diag.setup(path, name)
                inputs = input_hashes(path)
                self.assertEqual(
                    inputs,
                    json.loads((diag.ARCHIVE / (name + ".json")).read_text())["inputs"],
                )
                ref = "kOmegaSST" if variant in diag.SST else "kEpsilon"
                prior = json.loads((wake.ARCHIVE / f"{ref}_{domain}.json").read_text())[
                    "inputs"
                ]
                changed = {
                    k for k in set(prior) | set(inputs) if prior.get(k) != inputs.get(k)
                }
                if variant in diag.SST:
                    expected = {
                        "system/fvSolution"
                        if variant == "relaxed"
                        else "system/fvSchemes"
                    }
                else:
                    expected = {"0/U", "0/k", "0/epsilon"}
                    if variant != "equilibrium":
                        expected.add("system/blockMeshDict")
                self.assertEqual(changed, expected)
                with self.assertRaises(FileExistsError):
                    diag.setup(path, name)

    def test_fixed_hotspot_and_planes(self):
        before = dict.fromkeys(POINTS, 0)
        after = {**before, MONITOR: -0.1 * base.H, (0.16, -0.07, 0.10): 0.005 * base.H}
        change = interval(before, after)
        self.assertEqual(change["at_m"], MONITOR)
        self.assertAlmostEqual(change["peak"], 0.1)
        self.assertEqual(change["10"]["over_limit"], 1)
        self.assertEqual(change["100"]["over_limit"], 0)

    def test_reference_preserved(self):
        name = "kOmegaSST_building"
        samples, meta = base.read_samples(wake.ARCHIVE, name, "building", 81886)
        old = history(diag.ARCHIVE, name, samples)
        self.assertEqual(list(old["intervals"]), ["400", "600", "800", "1000"])
        last = old["intervals"]["1000"]
        self.assertEqual(last["at_m"], MONITOR)
        self.assertEqual(last["10"]["over_limit"], 48)
        self.assertEqual(last["100"]["over_limit"], 41)
        status = base.numerical(samples, meta, tuple(meta["residual_order"]))
        self.assertFalse(status["passed"])
        self.assertEqual(status["checkpoint"]["U"], last["peak"])

    def test_bad_extra_samples(self):
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "bad.csv"
            for rows in ("", "0,0,1,nan\n", "0,0,1,1\n0,0,1,1\n", "0,1,1,1\n"):
                file.write_text("x,y,z,U\n" + rows)
                with self.assertRaises(ValueError):
                    list(extra_rows(file, ["x", "y", "z", "U"], [(0, 0, 1)]))

    def test_native_mismatch(self):
        with self.assertRaisesRegex(ValueError, "Drift mismatch"):
            native(
                diag.ARCHIVE,
                "lower_empty",
                diag.grid("lower", "empty"),
                "lower",
                {"U": 0, "k": 0, "epsilon": 0},
            )

    def test_offline_rebuild(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            for name, (_, d) in diag.CASES.items():
                for suffix in [
                    ".json",
                    ".csv",
                    "_wall.csv",
                    "_early.csv" if d == "building" else "_native.csv",
                ]:
                    filename = name + suffix
                    (folder / filename).write_bytes(
                        (diag.ARCHIVE / filename).read_bytes()
                    )
            result = rebuild(folder)
            self.assertEqual(len(result["runs"]), 12)
            self.assertEqual(len(result["pairs"]), 5)
            self.assertFalse(result["pairs"]["kOmegaSST"]["passed"])
            for name, (_, domain) in diag.CASES.items():
                if domain == "building":
                    run = result["runs"][name]
                    self.assertEqual(
                        list(run["monitor_U"]), ["200", "400", "600", "800", "1000"]
                    )
                    self.assertEqual(
                        run["intervals"]["1000"]["peak"], run["checkpoint"]["U"]
                    )
            self.assertEqual(
                plot.figure(folder), (diag.ARCHIVE / "comparison.svg").read_text()
            )
            self.assertEqual(
                plot.profiles(folder), (diag.ARCHIVE / "profiles.svg").read_text()
            )
            for file in folder.iterdir():
                self.assertEqual(
                    file.read_bytes(), (diag.ARCHIVE / file.name).read_bytes()
                )
