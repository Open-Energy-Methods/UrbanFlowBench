"""Generate one case from the v0.3.2 protocol, with no restart or retuning."""

import argparse
import json
from pathlib import Path

import wake
from audit import ROOT
from building import Mesh, observations
from experiment import execute

PLAN = json.loads((ROOT / "experiments/protocol_032.json").read_text())
ARCHIVE = ROOT / "results" / "diagnostics"
CASES = {f"{v}_{d}": (v, d) for v, domains in PLAN["variants"].items() for d in domains}
SST = ("relaxed", "upwind")


def grid(variant, domain):
    if variant in ("lower", "equilibriumLower"):
        return Mesh(
            wake.PLAN["reference_grid"],
            domain,
            refinement={**wake.PLAN, "lower_cells": PLAN["lower_cells"]},
        )
    return wake.grid(domain)


def kind(variant):
    return "equilibrium" if variant.startswith("equilibrium") else "measured"


def setup(path, name):
    variant, domain = CASES[name]
    if variant in SST:
        mesh = wake.setup(path, "kOmegaSST", domain)
        if variant == "relaxed":
            r = PLAN["equation_relaxation"]
            wake.replace(
                path / "system/fvSolution",
                "U 0.7; k 0.7; omega 0.7;",
                f"U {r}; k {r}; omega {r};",
            )
        else:
            wake.replace(
                path / "system/fvSchemes",
                "bounded Gauss linearUpwind grad(U)",
                "bounded Gauss upwind",
            )
    else:
        mesh = grid(variant, domain)
        mesh.setup(path, kind(variant))
    (path / "variant").write_text(name + "\n")
    return mesh


def run(root, name, mesh_only=False):
    observations()
    path = root / name
    mesh = setup(path, name)
    execute(path, "blockMesh")
    execute(path, "checkMesh")
    print(name, mesh.verify(path), flush=True)
    if not mesh_only:
        elapsed = execute(path, "simpleFoam")
        (path / "seconds").write_text(str(elapsed))
        print(name, elapsed, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("case", choices=CASES)
    parser.add_argument("--mesh-only", action="store_true")
    args = parser.parse_args()
    run(args.root, args.case, args.mesh_only)
