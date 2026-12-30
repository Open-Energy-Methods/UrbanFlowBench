"""Generate matched Case D geometry variants with unchanged approach conditions."""

import argparse
import json
from itertools import product
from pathlib import Path

from audit import ROOT
from building_extract import stencil
from district import BOXES, DistrictMesh, grid
from district_report import instruments
from experiment import execute

SPEC = json.loads((ROOT / "experiments/protocol_06.json").read_text())
CASES = {
    f"{layout}_{theta}": (layout, theta)
    for layout, theta in product(SPEC["layouts"], SPEC["angles_deg"])
}
ARCHIVE = ROOT / "results" / "interventions"


def points():
    pts, _, therm = instruments()
    if any(t.keys() != therm[0].keys() for t in therm.values()):
        raise ValueError("Different station sets")
    selected = {i: pts[i] for i in sorted(therm[0])}
    target = [
        i for i, (x, y, _) in selected.items() if abs(x) <= 0.0375 and y == 0.0625
    ]
    if len(selected) != 66 or target != SPEC["target_ids"]:
        raise ValueError("Probe mask changed")
    return selected


def split(j, new_edge, right_count):
    edges, counts, ratios = grid(j)
    i = next(i for i, v in enumerate(edges) if v > new_edge)
    if counts[i - 1] != 2 or ratios[i - 1] != 1 or not edges[i - 1] < new_edge:
        raise ValueError("Split outside intended band")
    edges.insert(i, new_edge)
    counts[i - 1 : i] = [1, right_count]
    ratios.insert(i, 1)
    return edges, counts, ratios


def added_volume(layout):
    if layout == "baseline":
        return 0.0
    a, b, c, d, e, f = SPEC["bounds_m"][layout]
    # The podium surrounds the existing tower, so subtract their intersection.
    return (b - a) * (d - c) * (f - e) - (0.0625**2 * f if layout == "podium" else 0.0)


class ScenarioMesh(DistrictMesh):
    spec = SPEC

    def __init__(self, layout, theta):
        if (layout, theta) not in CASES.values():
            raise ValueError("Unknown scenario")
        self.theta = theta
        self.layout = layout
        bounds, counts, ratios = zip(
            split(0, SPEC["split_x_m"], 2),
            split(2, SPEC["split_y_m"], 1),
            (SPEC["z_edges_m"], SPEC["z_cells"], SPEC["z_grading"]),
            strict=True,
        )
        blocked = set()
        solids = [(a, b, c, d, 0, h) for a, b, c, d, h in BOXES]
        if layout != "baseline":
            solids.append(SPEC["bounds_m"][layout])
        for a, b, c, d, e, f in solids:
            blocked.update(
                product(
                    range(bounds[0].index(a), bounds[0].index(b)),
                    range(bounds[1].index(c), bounds[1].index(d)),
                    range(bounds[2].index(e), bounds[2].index(f)),
                )
            )
        self.build(bounds, counts, ratios, lambda p, _: tuple(p) in blocked)
        for pt in points().values():
            stencil(self, pt)

    def volume(self):
        return super().volume() - added_volume(self.layout)


def run(root, name, mesh_only):
    mesh = ScenarioMesh(*CASES[name])
    path = root / name
    mesh.setup(path)
    execute(path, "blockMesh")
    execute(path, "checkMesh")
    print(name, mesh.verify(path), flush=True)
    if not mesh_only:
        seconds = execute(path, "simpleFoam")
        (path / "seconds").write_text(str(seconds))
        print(name, seconds, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("case", choices=CASES)
    parser.add_argument("--mesh-only", action="store_true")
    args = parser.parse_args()
    run(args.root, args.case, args.mesh_only)
