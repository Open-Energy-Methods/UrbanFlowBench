"""Generate Case C from the approach flow and geometry only, without response speeds."""

import argparse
import json
import math
import re
from itertools import pairwise, product
from pathlib import Path

from audit import ROOT
from building import FACES, FIELDS, VERTS, Mesh, axis, foam_tuple
from experiment import execute, foam_list, linear
from inventory import rows
from pilot import CMU, KAPPA, Z0, generate

SPEC = json.loads((ROOT / "experiments/protocol_04.json").read_text())
CASES = {
    f"{layout}_{theta}": (layout, theta)
    for layout, theta in product(SPEC["layouts"], SPEC["angles_deg"])
}
AF = list(rows("AF_caseC.csv"))
ARCHIVE = ROOT / "results" / "array"


def profile(z):
    heights, speeds, rms = zip(*AF, strict=True)
    at = max(heights[0], min(z, heights[-1]))
    u = linear(at, heights, speeds)
    if z < heights[0]:
        u *= math.log1p(z / Z0) / math.log1p(heights[0] / Z0)
    k = 1.5 * linear(at, heights, rms) ** 2
    return u, k, CMU**0.75 * k**1.5 / (KAPPA * (z + Z0))


def direction(theta):
    r = math.radians(theta)
    return math.cos(r), -math.sin(r)


def solid(p, layout):
    x, y, z = p
    if layout == "empty" or x not in (1, 3, 5) or y not in (1, 3, 5):
        return False
    return 0 <= z < (int(layout[0]) if x == y == 3 else 1)


class ArrayMesh(Mesh):
    def __init__(self, layout, theta):
        if (layout, theta) not in CASES.values():
            raise ValueError("Unknown Case C combination")
        self.theta = theta
        self.layout = layout
        bounds = [SPEC["xy_edges_m"]] * 2 + [SPEC["z_edges_m"]]
        counts = [SPEC["xy_cells"]] * 2 + [SPEC["z_cells"]]
        r = SPEC["halo_expansion"]
        ratios = [[1 / r, 1, 1, 1, 1, 1, r]] * 2 + [SPEC["z_grading"]]
        self.build(bounds, counts, ratios, solid)

    def build(self, bounds, counts, ratios, occupied):
        layout, theta = self.layout, self.theta
        self.edges = [axis(*args) for args in zip(bounds, counts, ratios, strict=True)]
        self.centres = [[(a + b) / 2 for a, b in pairwise(edge)] for edge in self.edges]
        corners = list(product(*(range(len(e)) for e in bounds)))
        labels_by_corner = {pt: i for i, pt in enumerate(corners)}
        vertices = [foam_tuple(bounds[j][i] for j, i in enumerate(p)) for p in corners]
        patches = {
            "inlet": "patch",
            "outlet": "patch",
            "ground": "wall",
            "top": "symmetryPlane",
        }
        if not theta:
            patches["sides"] = "symmetry"
        if layout != "empty":
            patches["building"] = "wall"
        outer = [
            "inlet",
            "outlet",
            "outlet" if theta else "sides",
            "inlet" if theta else "sides",
            "ground",
            "top",
        ]
        if theta and self.direction(theta)[1] > 0:
            outer[2:4] = ["inlet", "outlet"]
        faces = {key: [] for key in patches}
        self.cells = []
        self.inlet = []
        self.outlet = []
        blocks = []
        for p in product(*(range(len(c)) for c in counts)):
            if occupied(p, layout):
                continue
            ids = [
                labels_by_corner[tuple(x + y for x, y in zip(p, d, strict=True))]
                for d in VERTS
            ]
            dims = foam_tuple(counts[j][i] for j, i in enumerate(p))
            grading = foam_tuple(ratios[j][i] for j, i in enumerate(p))
            blocks.append(f"hex {foam_tuple(ids)} {dims} simpleGrading {grading}")
            spans = [
                range(sum(counts[j][:i]), sum(counts[j][: i + 1]))
                for j, i in enumerate(p)
            ]
            offset = len(self.cells)
            self.cells.extend((x, y, z) for z, y, x in product(*reversed(spans)))
            for f, local in enumerate(FACES):
                q = list(p)
                j = f // 2
                q[j] += 1 if f % 2 else -1
                if q[j] in range(len(counts[j])) and not occupied(q, layout):
                    continue
                patch = "building" if occupied(q, layout) else outer[f]
                faces[patch].append(foam_tuple(ids[i] for i in local))
                if patch in ("inlet", "outlet"):
                    edge = spans[j][-1 if f % 2 else 0]
                    labels = [
                        i
                        for i in range(offset, len(self.cells))
                        if self.cells[i][j] == edge
                    ]
                    # blockMesh enumerates y-normal faces with z changing fastest.
                    if j == 1:
                        labels.sort(key=lambda i: self.cells[i][0])
                    getattr(self, patch).extend(labels)
        self.index = {ijk: n for n, ijk in enumerate(self.cells)}
        bc = [
            f"{k} {{ type {kind}; faces {foam_tuple(faces[k])}; }}"
            for k, kind in patches.items()
        ]
        self.body = "scale 1;\n" + "".join(
            k + "\n(\n" + "\n".join(v) + "\n);\n"
            for k, v in [
                ("vertices", vertices),
                ("blocks", blocks),
                ("edges", []),
                ("boundary", bc),
                ("mergePatchPairs", []),
            ]
        )

    direction = staticmethod(direction)
    profile = staticmethod(profile)
    spec = SPEC

    def volume(self):
        count = 0 if self.layout == "empty" else 8 + int(self.layout[0])
        return 9 * 9 * 2.4 - count * 0.2**3

    def verify(self, path):
        log = (path / "log.checkMesh").read_text()

        def metric(name):
            return float(re.search(name + r"\s*=\s*([0-9.e+-]+)", log)[1].rstrip("."))

        vol = metric("Total volume")
        if (
            "Mesh OK." not in log
            or not re.search(rf"cells:\s+{len(self.cells)}\b", log)
            or abs(vol - self.volume()) > 1e-7
        ):
            raise ValueError("Mesh failed geometry checks")
        self.verify_addressing(path)
        return {
            "cells": len(self.cells),
            "volume": vol,
            "aspect": metric("Max aspect ratio"),
            "skew": metric("Max skewness"),
        }

    def setup(self, path):
        generate(path, steps=self.spec["steps"], volume=(1, 1, 1, "1"))
        mesh = path / "system/blockMeshDict"
        mesh.write_text(mesh.read_text().split("scale 1;")[0] + self.body)
        control = path / "system/controlDict"
        control.write_text(
            re.sub(
                r"writeInterval \d+;",
                f"writeInterval {self.spec['write_interval']};",
                control.read_text(),
            )
        )
        walls = {
            "U": "noSlip;",
            "p": "zeroGradient;",
            "nut": "nutkWallFunction; value uniform 0;",
            "epsilon": "epsilonWallFunction; value uniform 0.1;",
            "k": "kqRWallFunction; value uniform 0;",
        }
        dx, dy = self.direction(self.theta)

        def values(data, key):
            if key != "U":
                return foam_list(data)
            items = [f"({u * dx:.14g} {u * dy:.14g} 0)" for u in data]
            return (
                f"nonuniform List<vector>\n{len(items)}\n(\n"
                + "\n".join(items)
                + "\n);"
            )

        table = [self.profile(z) for z in self.centres[2]]
        for key, wall in walls.items():
            f = path / "0" / key
            text = f.read_text()
            if key in FIELDS:
                col = [table[k][FIELDS.index(key)] for _, _, k in self.cells]
                patch = values((col[i] for i in self.inlet), key)
                text = (
                    text.split("internalField")[0]
                    + "internalField "
                    + values(col, key)
                    + "\nboundaryField\n{\n    inlet { type fixedValue; value "
                    + patch
                    + " }\n    outlet"
                    + text.split("    outlet")[1].replace(
                        "value $internalField;", "value uniform 0.1;"
                    )
                )
            if self.layout != "empty":
                text = text.replace(
                    "    ground", "    building { type " + wall + " }\n    ground"
                )
            if self.theta:
                text = re.sub(r"    sides [^\n]+\n", "", text)
            f.write_text(text)


def run(root, name, mesh_only):
    mesh = ArrayMesh(*CASES[name])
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
