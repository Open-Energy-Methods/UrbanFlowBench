"""Generate and run the fixed grid, shear and rough-wall matrix for v0.2.1."""

import argparse
import json
import math
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from statistics import mean

from audit import ROOT
from experiment import BANDS, DATA, centres, inlet, linear, solve, write_case
from pilot import CMU, Z0

PLAN = json.loads((ROOT / "experiments/protocol_021.json").read_text())
AXIS, SPEEDS, ENERGY = zip(*DATA)
ARCHIVE = ROOT / "results" / "sensitivity"


def fitted_slopes(axis, speeds, width):
    """OLS slope per unit natural-log height. Endpoint windows shift inwards."""
    if width not in (3, 5) or len(axis) != len(speeds) or len(axis) < width:
        raise ValueError("Invalid gradient window")
    logs = [math.log(z + Z0) for z in axis]
    slopes = []
    for i in range(len(logs)):
        start = min(max(i - width // 2, 0), len(logs) - width)
        xs = logs[start : start + width]
        ys = speeds[start : start + width]
        xbar, ybar = mean(xs), mean(ys)
        slopes.append(
            sum((x - xbar) * (y - ybar) for x, y in zip(xs, ys))
            / sum((x - xbar) ** 2 for x in xs)
        )
    return slopes


@lru_cache
def gradient(z, width):
    slopes = fitted_slopes(AXIS, SPEEDS, width)
    at = min(max(z, AXIS[0]), AXIS[-1])
    return linear(at, AXIS, slopes) / (z + Z0)


def prescription(width, z):
    u, k, e = inlet("measured", z)
    if width:
        e = math.sqrt(CMU) * k * abs(gradient(z, width))
    if not math.isfinite(e) or e <= 0:
        raise ValueError("Invalid dissipation")
    return u, k, e


@dataclass(frozen=True)
class Case:
    name: str
    nx: int
    ny: int
    bands: tuple
    width: int
    rough: float

    @classmethod
    def from_name(cls, name):
        if name == "medium":
            grid, width, rough = "medium", 0, Z0
        else:
            grid, width, rough = PLAN["runs"][name]
        nx, ny, *counts = PLAN["grids"][grid]
        bands = tuple((a, n, c) for (a, _, c), n in zip(BANDS, counts, strict=True))
        return cls(name, nx, ny, bands, width, rough)

    @property
    def z(self):
        return centres(self.bands)

    @property
    def values(self):
        return [prescription(self.width, z) for z in self.z]

    def setup(self, path):
        label = "measured" if self.name == "medium" else self.name
        write_case(path, label, self.nx, self.ny, self.bands, self.rough, self.values)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("name", choices=PLAN["runs"])
    args = parser.parse_args()
    cfg = Case.from_name(args.name)
    case = args.root / args.name
    cfg.setup(case)
    solve(case, cfg.name, cfg.nx, cfg.ny, cfg.z)
