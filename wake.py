"""Generate and run the frozen v0.3.1 paired wake cases in OpenCFD v1912."""

import argparse
import json
from itertools import product
from pathlib import Path

from audit import ROOT
from building import Mesh, observations
from experiment import execute, foam_list, inlet

PLAN = json.loads((ROOT / "experiments/protocol_031.json").read_text())
ARCHIVE = ROOT / "results" / "wake"
MODELS = PLAN["models"]
CASES = list(product(MODELS, PLAN["domains"]))


def grid(domain):
    return Mesh(PLAN["reference_grid"], domain, refinement=PLAN)


def profile(model, z):
    u, k, e = inlet(PLAN["inlet"], z)
    if model == "kOmegaSST":
        e /= PLAN["omega_beta_star"] * k
    return u, k, e


def replace(path, a, b):
    s = path.read_text()
    if a not in s:
        raise ValueError(f"Missing {a} in {path}")
    path.write_text(s.replace(a, b))


def setup(path, model, domain):
    if (model, domain) not in CASES:
        raise ValueError("Unregistered case")
    m = grid(domain)
    m.setup(path, PLAN["inlet"])
    (path / "variant").write_text(f"{model}_{domain}\n")
    replace(
        path / "constant/turbulenceProperties",
        "RASModel kEpsilon;",
        f"RASModel {model};",
    )
    if model == "kOmegaSST":
        values = [profile(model, h)[2] for h in m.centres[2]]
        column = [values[k] for _, _, k in m.cells]
        eps = path / "0/epsilon"
        head, tail = eps.read_text().split("internalField", 1)
        head = head.replace("object epsilon", "object omega").replace(
            "[0 2 -3", "[0 0 -1"
        )
        tail = tail.split("    outlet", 1)[1].replace(
            "epsilonWallFunction", "omegaWallFunction"
        )
        patch = foam_list(column[i] for i in m.inlet)
        (path / "0/omega").write_text(
            head
            + "internalField "
            + foam_list(column)
            + "\nboundaryField\n{\n    inlet { type fixedValue; value "
            + patch
            + " }\n    outlet"
            + tail
        )
        eps.unlink()
        for key in ("fvSchemes", "fvSolution"):
            replace(path / "system" / key, "epsilon", "omega")
    return m


def run(root, model, domain, mesh_only=False):
    observations()
    case = root / f"{model}_{domain}"
    m = setup(case, model, domain)
    execute(case, "blockMesh")
    execute(case, "checkMesh")
    print(case, m.verify(case), flush=True)
    if not mesh_only:
        seconds = execute(case, "simpleFoam")
        (case / "seconds").write_text(str(seconds))
        print(case, seconds, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("case", choices=["_".join(c) for c in CASES])
    parser.add_argument("--mesh-only", action="store_true")
    args = parser.parse_args()
    run(args.root, *args.case.split("_"), mesh_only=args.mesh_only)
