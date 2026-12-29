"""Generate and run the frozen v0.3.6 Case A development-length matrix."""

import argparse
import json
from pathlib import Path

from audit import ROOT
from experiment import BANDS, NY, Z, solve, write_case
from stress import RUNS as PREVIOUS
from stress import prescribe
from transport import Grid

PLAN = json.loads((ROOT / "experiments/protocol_036.json").read_text())
RUNS = PLAN["runs"]
ARCHIVE = ROOT / "results/development"
INLET = PLAN["inlet"]
WALL = {
    "U": "noSlip;",
    "p": "zeroGradient;",
    "nut": "nutkWallFunction; value uniform 0;",
    "k": "kqRWallFunction; value uniform 0;",
    "epsilon": "epsilonWallFunction; value uniform 0.1;",
}


def grid_for(name):
    distance, _ = RUNS[name]
    length = round(PLAN["outlet_m"] + distance, 8)
    nx = round(length / PLAN["dx_m"])
    return Grid(nx, NY, Z, inlet_x=-distance, length=length)


def profile(name, z):
    if name not in RUNS:
        raise ValueError("Unrecognised run")
    return prescribe(INLET, z)


def replace_top(path, before, after):
    text = path.read_text()
    if text.count(before) != 1:
        raise ValueError(f"Unexpected top boundary in {path}")
    path.write_text(text.replace(before, after))


def setup(case, name):
    distance, top = RUNS[name]
    grid = grid_for(name)
    # Retain the original string representation of the reference vertex.
    inlet_x = None if distance == 0.84 else -distance
    write_case(
        case,
        name,
        grid.nx,
        NY,
        BANDS,
        PREVIOUS[INLET][1],
        [profile(name, z) for z in Z],
        inlet_x=inlet_x,
    )
    if top == "wall":
        replace_top(
            case / "system/blockMeshDict",
            "top { type symmetryPlane;",
            "top { type wall;",
        )
        for field, condition in WALL.items():
            replace_top(
                case / "0" / field,
                "top { type symmetryPlane; }",
                "top { type " + condition + " }",
            )
    elif top != "symmetryPlane":
        raise ValueError("Unknown ceiling")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("name", choices=RUNS)
    args = parser.parse_args()
    path = args.root / args.name
    setup(path, args.name)
    solve(path, args.name, grid_for(args.name).nx, NY, Z)
