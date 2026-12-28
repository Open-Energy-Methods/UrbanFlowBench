"""Case A v0.3.3. Test three dissipation assumptions against the empty-domain gates."""

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

from audit import ROOT
from experiment import BANDS, DATA, NX, NY, Z, inlet, linear, solve, write_case
from pilot import CMU
from sensitivity import gradient

PLAN = json.loads((ROOT / "experiments/protocol_033.json").read_text())
RUNS = PLAN["runs"]
SOURCE = ROOT / "experiments/meng_hibi_tau.csv"
ARCHIVE = ROOT / "results/stress"


def read_tau(path=SOURCE):
    if hashlib.sha256(path.read_bytes()).hexdigest() != PLAN["tau_sha256"]:
        raise ValueError("Unexpected incident shear stress input")
    with path.open() as stream:
        values = {
            float(z): float(v) if v else None for z, v in list(csv.reader(stream))[1:]
        }
    if list(values) != [z for z, _, _ in DATA] or [
        z for z, v in values.items() if v is None
    ] != [0.23]:
        raise ValueError("Unexpected heights or missing observations")
    pairs = [(z, v) for z, v in values.items() if v is not None]
    if not all(math.isfinite(v) and v > 0 for _, v in pairs):
        raise ValueError("Expected positive finite stress")
    return tuple(zip(*pairs, strict=True))


HEIGHTS, STRESS = read_tau()


def tau(z):
    if not math.isfinite(z) or z <= 0:
        raise ValueError("Expected a positive height")
    return linear(min(max(z, HEIGHTS[0]), HEIGHTS[-1]), HEIGHTS, STRESS)


def prescribe(name, z):
    rule, _ = RUNS[name]
    u, k, _ = inlet("measured", z)
    s = gradient(z, 5)
    if rule == "equilibrium":
        eps = math.sqrt(CMU) * k * abs(s)
    elif rule == "stress":
        eps = CMU * k * k * s / tau(z)
    elif rule == "production":
        eps = tau(z) * s
    else:
        raise ValueError("Unknown rule")
    if s <= 0 or not math.isfinite(eps) or eps <= 0:
        raise ValueError("Invalid shear or dissipation")
    return u, k, eps


def setup(path, name):
    write_case(
        path, name, NX, NY, BANDS, RUNS[name][1], [prescribe(name, z) for z in Z]
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("name", choices=RUNS)
    args = parser.parse_args()
    path = args.root / args.name
    setup(path, args.name)
    solve(path, args.name, NX, NY, Z)
