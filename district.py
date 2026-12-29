"""Case D district geometry, approach prescription and solver. No response fitting."""

import argparse
import hashlib
import json
import math
import re
from collections import Counter, defaultdict
from itertools import combinations, pairwise, product
from pathlib import Path

from array_case import ArrayMesh
from audit import ROOT
from experiment import execute, linear
from inventory import rows
from pilot import CMU, KAPPA, Z0

SPEC = json.loads((ROOT / "experiments/protocol_05.json").read_text())
CASES = {
    f"{layout}_{theta}": (layout, theta)
    for layout, theta in product(SPEC["layouts"], SPEC["angles_deg"])
}
AF = list(rows("AF_caseD.csv"))
ARCHIVE = ROOT / "results" / "district"


def geometry():
    """Recover cuboids by vertex connectivity, independent of duplicate faces and winding."""
    raw = (ROOT / "data/D/BD_caseD.stl").read_bytes()
    md5 = json.loads((ROOT / "data/manifest.json").read_text())["D"]["md5"][
        "BD_caseD.stl"
    ]
    if hashlib.md5(raw, usedforsecurity=False).hexdigest() != md5:
        raise ValueError("STL checksum mismatch")
    vertices = [
        tuple(map(float, line.split()))
        for line in re.findall(r"vertex\s+([^\n]+)", raw.decode("ascii"))
    ]
    facets = list(zip(*[iter(vertices)] * 3, strict=True))
    unique = set(facets)
    graph = defaultdict(set)
    for tri in unique:
        for pt in tri:
            graph[pt].update(tri)
    boxes = []
    inward = 0
    while graph:
        pending = {next(iter(graph))}
        shell = set()
        while pending:
            p = pending.pop()
            shell.add(p)
            pending.update(graph.pop(p) - shell)
        spans = [tuple(sorted(set(a))) for a in zip(*shell, strict=True)]
        if (
            len(shell) != 8
            or any(len(s) != 2 for s in spans)
            or shell != set(product(*spans))
            or spans[2][0] != 0
        ):
            raise ValueError("Non-cuboid shell")
        sides = defaultdict(list)
        for tri in unique:
            if tri[0] not in shell:
                continue
            fixed = [
                (j, a[0])
                for j, a in enumerate(zip(*tri, strict=True))
                if len(set(a)) == 1
            ]
            if len(fixed) != 1 or len(set(tri)) != 3:
                raise ValueError("Unexpected triangle")
            sides[fixed[0]].append(tri)
        if len(sides) != 6:
            raise ValueError("Missing face")
        for (j, h), faces in sides.items():
            if len(faces) != 2:
                raise ValueError("Missing triangle")
            diagonal = set(faces[0]) & set(faces[1])
            if (
                len(diagonal) != 2
                or sum(a != b for a, b in zip(*diagonal, strict=True)) != 2
            ):
                raise ValueError("Incomplete face")
            if j == 2 and h > 0:
                inward += sum(
                    (b[0] - a[0]) * (c[1] - a[1]) < (b[1] - a[1]) * (c[0] - a[0])
                    for a, b, c in faces
                )
        boxes.append((*spans[0], *spans[1], spans[2][1]))
    for a, b in combinations(boxes, 2):
        if all(max(a[j], b[j]) < min(a[j + 1], b[j + 1]) for j in (0, 2)):
            raise ValueError("Overlapping buildings")
    dims = Counter((round(b - a, 6), round(d - c, 6), h) for a, b, c, d, h in boxes)
    if (
        dims != {(0.1, 0.1, 0.025): 82, (0.0625, 0.0625, 0.25): 1}
        or (-0.03125, 0.03125, -0.03125, 0.03125, 0.25) not in boxes
    ):
        raise ValueError("Unexpected tower or surrounding blocks")
    return sorted(boxes), {
        "triangles": len(facets),
        "duplicate_triangles": len(facets) - len(unique),
        "inward_roof_triangles": inward,
        "buildings": len(boxes),
        "solid_volume_m3": math.fsum((b - a) * (d - c) * h for a, b, c, d, h in boxes),
    }


BOXES, AUDIT = geometry()


def direction(theta):
    r = math.radians(theta)
    return math.cos(r), math.sin(r)


def profile(z):
    heights, speeds, energy = zip(*AF, strict=True)
    at = max(heights[0], min(z, heights[-1]))
    u = linear(at, heights, speeds)
    if z < heights[0]:
        u *= math.log1p(z / Z0) / math.log1p(heights[0] / Z0)
    k = linear(at, heights, energy)
    return u, k, CMU**0.75 * k**1.5 / (KAPPA * (z + Z0))


def grid(j):
    side = SPEC["half_width_m"]
    edges = sorted({x for box in BOXES for x in box[j : j + 2]})
    counts = []
    for a, b in pairwise(edges):
        step = 0.0125 if abs((a + b) / 2) < 0.18 else 0.04
        counts.append(max(2, math.ceil((b - a) / step - 1e-8)))
    halo = SPEC["halo_cells"]
    ratio = SPEC["halo_expansion"]
    return (
        [-side, *edges, side],
        [halo, *counts, halo],
        [1 / ratio, *([1] * len(counts)), ratio],
    )


class DistrictMesh(ArrayMesh):
    direction = staticmethod(direction)
    profile = staticmethod(profile)
    spec = SPEC

    def __init__(self, layout, theta):
        if (layout, theta) not in CASES.values():
            raise ValueError("Unexpected district case")
        self.theta = theta
        self.layout = layout
        bounds, counts, ratios = zip(
            grid(0),
            grid(2),
            (SPEC["z_edges_m"], SPEC["z_cells"], SPEC["z_grading"]),
            strict=True,
        )
        blocked = set()
        if layout != "empty":
            for a, b, c, d, h in BOXES:
                blocked.update(
                    product(
                        range(bounds[0].index(a), bounds[0].index(b)),
                        range(bounds[1].index(c), bounds[1].index(d)),
                        range(bounds[2].index(h)),
                    )
                )
        self.build(bounds, counts, ratios, lambda p, _: tuple(p) in blocked)

    def volume(self):
        return (2 * SPEC["half_width_m"]) ** 2 * SPEC["z_edges_m"][-1] - (
            AUDIT["solid_volume_m3"] if self.layout != "empty" else 0
        )


def run(root, name, mesh_only):
    mesh = DistrictMesh(*CASES[name])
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
