"""Case A v0.3.7. Neutral log-law verification and prescribed OpenFOAM cases."""

import argparse
import json
import math
from pathlib import Path

from audit import ROOT
from balance import aggregate, vertical
from development import replace_top
from experiment import BANDS, NX, NY, U_H, Z, inlet, solve, write_case
from pilot import HEIGHT, Z0
from stress import RUNS as STRESS_RUNS
from stress import prescribe

PLAN = json.loads((ROOT / "experiments/protocol_037.json").read_text())
ARCHIVE = ROOT / "results/neutral"
RUNS = PLAN["runs"]
C = PLAN["coefficients"]
K = C["kappa"]
USTAR = K * U_H / math.log1p(HEIGHT / Z0)
C2_EQ = C["C1"] + K**2 / (C["sigmaEps"] * math.sqrt(C["Cmu"]))
H = sum(row[0] for row in BANDS)
ROUGH = {"equilibrium": Z0, "stress18": STRESS_RUNS["stress18"][1]}


def wall(z0, y, matched=True):
    """Match the wall destruction length without changing effective momentum drag."""
    if min(z0, y) <= 0 or not all(map(math.isfinite, (z0, y))):
        raise ValueError("Invalid wall geometry")
    if not matched:
        return K, z0
    kw = K * (1 + z0 / y)
    return kw, y / math.expm1((kw / K) * math.log1p(y / z0))


def control():
    opts = PLAN["control"]
    walls = {}
    for name, z0 in ROUGH.items():
        y = Z[0]
        kw, zw = wall(z0, y)
        drag_ratio = (kw / math.log1p(y / zw)) / (K / math.log1p(y / z0))
        length_ratio = kw * y / (K * (y + z0))
        if (
            max(abs(x - 1) for x in (drag_ratio, length_ratio))
            > opts["wall_relative_tolerance"]
        ):
            raise ValueError("Wall identities failed")
        walls[name] = {
            "kappa_wall": kw,
            "z0_wall_m": zw,
            "drag_ratio": drag_ratio,
            "length_ratio": length_ratio,
        }
    cases = {}
    for label, c2 in (("stock", C["C2"]), ("compatible", C2_EQ)):
        exact = {"k": 0.0, "epsilon": (C2_EQ - c2) / c2}
        levels = []
        for factor in opts["factors"]:
            rows = vertical(lambda z: inlet("equilibrium", z), factor, nu=0.0)
            stats = aggregate(rows, (0.01, 0.30))
            # Only destruction changes, so undo normalization before replacing it.
            e = stats["epsilon"]
            levels.append(
                {
                    "factor": factor,
                    "k": stats["k"]["balance"],
                    "epsilon": (e["source"] + e["diff_z"]) * C["C2"] / c2 - 1,
                }
            )
        for q, target in exact.items():
            errors = [abs(r[q] - target) for r in levels]
            if not (
                errors[0] > errors[1] > errors[2]
                and errors[2] < opts["max_normalized_error"]
            ):
                raise ValueError(f"{label} {q} failed refinement: {errors}")
        cases[label] = {"C2": c2, "exact": exact, "levels": levels}
    return {"ustar": USTAR, "walls": walls, "interior": cases}


def profile(name, z):
    rule = RUNS[name][0]
    return inlet(rule, z) if rule == "equilibrium" else prescribe(rule, z)


def setup(case, name):
    rule, top, source, match = RUNS[name]
    z0 = ROUGH[rule]
    write_case(case, name, NX, NY, BANDS, z0, [profile(name, z) for z in Z])
    if source:
        replace_top(
            case / "constant/turbulenceProperties",
            "printCoeffs on;",
            f"printCoeffs on; kEpsilonCoeffs {{ C2 {C2_EQ:.16g}; }}",
        )
    if match:
        kw, zw = wall(z0, Z[0])
        replace_top(
            case / "0/nut",
            f"z0 uniform {z0};",
            f"z0 uniform {zw:.16g}; kappa {kw:.16g};",
        )
    if top == "shear":
        if rule != "equilibrium":
            raise ValueError("Shear control requires known reference shear")
        replace_top(
            case / "system/blockMeshDict",
            "top { type symmetryPlane;",
            "top { type patch;",
        )
        bc = {
            "U": f"fixedShearStress; tau ({USTAR**2:.16g} 0 0);",
            "p": "zeroGradient;",
            "k": "zeroGradient;",
            "epsilon": f"fixedValue; value uniform {profile(name, H)[2]:.16g};",
            "nut": "calculated; value uniform 0;",
        }
        for q, v in bc.items():
            replace_top(
                case / "0" / q, "top { type symmetryPlane; }", "top { type " + v + " }"
            )
    elif top != "symmetry":
        raise ValueError("Unexpected top")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, nargs="?")
    parser.add_argument("name", choices=RUNS, nargs="?")
    args = parser.parse_args()
    checks = control()
    if args.root is None:
        print(json.dumps(checks, indent=2))
    elif not args.name:
        parser.error("Choose a run")
    else:
        path = args.root / args.name
        setup(path, args.name)
        solve(path, args.name, NX, NY, Z)
