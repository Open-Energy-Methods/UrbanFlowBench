"""Generate and run one of the twelve frozen, serial OpenFOAM Case A cases."""

import argparse
import json
import re
from itertools import pairwise, product
from pathlib import Path

from audit import ROOT, group_points, load
from experiment import execute, foam_list, inlet
from pilot import generate

PLAN = json.loads((ROOT / "experiments/protocol_03.json").read_text())
ARCHIVE = ROOT / "results" / "building"
CASES = list(product(PLAN["grids"], PLAN["inlets"], PLAN["domains"]))
FIELDS = ("U", "k", "epsilon")
VERTS = (
    (0, 0, 0),
    (1, 0, 0),
    (1, 1, 0),
    (0, 1, 0),
    (0, 0, 1),
    (1, 0, 1),
    (1, 1, 1),
    (0, 1, 1),
)
FACES = (
    (0, 4, 7, 3),
    (1, 2, 6, 5),
    (0, 1, 5, 4),
    (3, 7, 6, 2),
    (0, 3, 2, 1),
    (4, 5, 6, 7),
)
OUTER = ("inlet", "outlet", "sides", "sides", "ground", "top")


def observations():
    rows = load()[1]
    xs = (-60, -40, -20, 0, 40, 60, 100, 160, 260)
    mid = {
        (x, 0, h)
        for x in xs
        for h in (10, 40, 80, 120, 140, 160, 170, 190, 220, 280)
        if abs(x) > 40 or h > 160
    }
    planes = [
        {
            (x, y, h)
            for x in xs
            for y in (0, -20, -40, -50, -70, -90, -120, -160)
            if abs(x) > 40 or y < -40
        }
        for h in (10, 100)
    ]
    for subset, expected in zip(
        (rows[:66], rows[66:126], rows[126:]), (mid, *planes), strict=True
    ):
        if {r[1:4] for r in subset} != {tuple(t / 1000 for t in p) for p in expected}:
            raise ValueError("Measurement layout differs from diagrams")
    if len(group_points(rows)) != 181 or len(rows) != 186:
        raise ValueError("Unexpected locations")
    return rows


def axis(edges, counts, ratios):
    result = []
    for (a, b), n, r in zip(pairwise(edges), counts, ratios, strict=True):
        if isinstance(r, list):
            lengths, sizes, grades = zip(*r, strict=True)
            if sum(sizes) != n or abs(sum(lengths) - (b - a)) > 1e-12:
                raise ValueError("Grading bands must fill the block")
            splits = [a + sum(lengths[:i]) for i in range(len(lengths))] + [b]
            result.extend(axis(splits, sizes, grades)[:-1])
            continue
        if n == 1 and r == 1:
            result.append(a)
            continue
        if n < 2:
            raise ValueError("A graded band needs at least two cells")
        step = r ** (1 / (n - 1))
        widths = [step**i for i in range(n)]
        for i in range(n):
            result.append(round(a + (b - a) * sum(widths[:i]) / sum(widths), 14))
    return result + [edges[-1]]


def foam_tuple(values):
    return "(" + " ".join(map(str, values)) + ")"


class Mesh:
    def __init__(self, level, domain, *, refinement=None):
        if domain not in PLAN["domains"]:
            raise ValueError(domain)
        self.level = level
        self.domain = domain
        a, b, c, h, t = PLAN["grids"][level]
        r, s = PLAN["expansion"]
        bounds = (
            (-0.84, -0.04, 0.04, 1.64),
            (-0.84, -0.04, 0.04, 0.84),
            (0, 0.16, 0.96),
        )
        counts = ((a, b, c), (a, b, a), (h, t))
        ratios = ((1 / r, 1, s), (1 / r, 1, r), (1, r))
        if refinement:
            wake, upper = refinement["downstream"], refinement["above"]
            counts = (
                (a, refinement["roof_x_cells"], sum(row[1] for row in wake)),
                counts[1],
                (refinement.get("lower_cells", h), sum(row[1] for row in upper)),
            )
            ratios = ((1 / r, 1, wake), ratios[1], (1, upper))
        self.counts = counts
        self.edges = [axis(*args) for args in zip(bounds, counts, ratios, strict=True)]
        self.centres = [[(u + v) / 2 for u, v in pairwise(edge)] for edge in self.edges]
        corners = list(product(range(4), range(4), range(3)))
        vertices = [foam_tuple(bounds[j][i] for j, i in enumerate(p)) for p in corners]
        blocks = list(product(range(3), range(3), range(2)))
        if domain == "building":
            blocks.remove((1, 1, 0))
        patches = {
            "inlet": "patch",
            "outlet": "patch",
            "sides": "symmetry",
            "ground": "wall",
            "top": "symmetryPlane",
        }
        if domain == "building":
            patches["building"] = "wall"
        faces = {key: [] for key in patches}
        hexes = []
        self.cells = []
        for p in blocks:
            ids = [
                corners.index(tuple(x + y for x, y in zip(p, d, strict=True)))
                for d in VERTS
            ]
            dims = foam_tuple(counts[j][i] for j, i in enumerate(p))
            grading = foam_tuple(
                foam_tuple(foam_tuple(band) for band in v) if isinstance(v, list) else v
                for v in (ratios[j][i] for j, i in enumerate(p))
            )
            hexes.append(f"hex {foam_tuple(ids)} {dims} simpleGrading {grading}")
            ranges = [
                range(sum(counts[j][:i]), sum(counts[j][: i + 1]))
                for j, i in enumerate(p)
            ]
            self.cells.extend((x, y, z) for z, y, x in product(*reversed(ranges)))
            for f, local in enumerate(FACES):
                q = list(p)
                q[f // 2] += 1 if f % 2 else -1
                if tuple(q) not in blocks:
                    patch = "building" if tuple(q) == (1, 1, 0) else OUTER[f]
                    faces[patch].append(foam_tuple(ids[i] for i in local))
        self.index = {ijk: n for n, ijk in enumerate(self.cells)}
        self.inlet = [i for i, p in enumerate(self.cells) if p[0] == 0]
        self.outlet = [
            i for i, p in enumerate(self.cells) if p[0] == len(self.centres[0]) - 1
        ]
        bc = [
            f"{k} {{ type {kind}; faces {foam_tuple(faces[k])}; }}"
            for k, kind in patches.items()
        ]
        self.body = "scale 1;\n" + "".join(
            k + "\n(\n" + "\n".join(v) + "\n);\n"
            for k, v in [
                ("vertices", vertices),
                ("blocks", hexes),
                ("edges", []),
                ("boundary", bc),
                ("mergePatchPairs", []),
            ]
        )

    def verify(self, path):
        log = (path / "log.checkMesh").read_text()

        def metric(name):
            return float(
                re.search(name + r"\s*=\s*([0-9]+(?:\.\d+)?(?:e[+-]?\d+)?)", log)[1]
            )

        vol = metric("Total volume")
        if (
            "Mesh OK." not in log
            or not re.search(rf"cells:\s+{len(self.cells)}\b", log)
            or abs(
                vol
                - (
                    2.48 * 1.68 * 0.96
                    - (0.08**2 * 0.16 if self.domain == "building" else 0)
                )
            )
            > 1e-8
        ):
            raise ValueError("Unexpected mesh or volume")
        self.verify_addressing(path)
        return {
            "cells": len(self.cells),
            "volume": vol,
            "aspect": metric("Max aspect ratio"),
            "skew": metric("Max skewness"),
        }

    def verify_addressing(self, path):
        root = path / "constant/polyMesh"

        def lines(key):
            return (
                (root / key)
                .read_text()
                .split("\n(\n", 1)[1]
                .split("\n)", 1)[0]
                .splitlines()
            )

        owners = list(map(int, lines("owner")))
        boundary = (root / "boundary").read_text()
        for key, expected in [("inlet", self.inlet), ("outlet", self.outlet)]:
            count, start = map(
                int,
                re.search(
                    key + r"\s*\{[^}]*nFaces\s+(\d+);\s*startFace\s+(\d+)", boundary
                ).groups(),
            )
            if owners[start : start + count] != expected:
                raise ValueError(f"Unexpected {key} face order")
        # Map actual vertices to ideal edge indices, then verify every cell's eight corners.
        lookup = [{round(v, 9): i for i, v in enumerate(edge)} for edge in self.edges]
        pts = [
            tuple(
                lookup[j][round(float(t), 9)] for j, t in enumerate(line[1:-1].split())
            )
            for line in lines("points")
        ]
        corners = [set() for _ in self.cells]
        neighbours = list(map(int, lines("neighbour")))
        for i, face in enumerate(lines("faces")):
            ids = list(map(int, face[2:-1].split()))
            corners[owners[i]].update(ids)
            if i < len(neighbours):
                corners[neighbours[i]].update(ids)
        for (x, y, z), ids in zip(self.cells, corners, strict=True):
            if {pts[i] for i in ids} != {(x + a, y + b, z + c) for a, b, c in VERTS}:
                raise ValueError("Cell coordinate mismatch")

    def setup(self, path, kind):
        values = [inlet(kind, h) for h in self.centres[2]]
        generate(path, steps=PLAN["steps"], volume=(1, 1, 1, "1"))
        mesh = path / "system/blockMeshDict"
        mesh.write_text(mesh.read_text().split("scale 1;")[0] + self.body)
        walls = {
            "U": "noSlip;",
            "p": "zeroGradient;",
            "nut": "nutkWallFunction; value uniform 0;",
            "epsilon": "epsilonWallFunction; value uniform 0.1;",
            "k": "kqRWallFunction; value uniform 0;",
        }
        for key, wall in walls.items():
            f = path / "0" / key
            text = f.read_text()
            if key in FIELDS:
                column = [values[k][FIELDS.index(key)] for _, _, k in self.cells]
                internal = foam_list(column, key == "U")
                patch = foam_list((column[i] for i in self.inlet), key == "U")
                text = (
                    text.split("internalField")[0]
                    + "internalField "
                    + internal
                    + "\nboundaryField\n{\n    inlet { type fixedValue; value "
                    + patch
                    + " }\n    outlet"
                    + text.split("    outlet")[1].replace(
                        "value $internalField;", "value uniform 0.1;"
                    )
                )
            if self.domain == "building":
                text = text.replace(
                    "    ground", "    building { type " + wall + " }\n    ground"
                )
            f.write_text(text)
        (path / "variant").write_text(f"{self.level}_{kind}_{self.domain}" + "\n")


def run(root, level, kind, domain, mesh_only=False):
    observations()
    mesh = Mesh(level, domain)
    path = root / f"{level}_{kind}_{domain}"
    mesh.setup(path, kind)
    execute(path, "blockMesh")
    execute(path, "checkMesh")
    print(path, mesh.verify(path), flush=True)
    if not mesh_only:
        seconds = execute(path, "simpleFoam")
        (path / "seconds").write_text(str(seconds))
        print(path, seconds)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("case", choices=["_".join(c) for c in CASES])
    parser.add_argument("--mesh-only", action="store_true")
    args = parser.parse_args()
    run(args.root, *args.case.split("_"), mesh_only=args.mesh_only)
