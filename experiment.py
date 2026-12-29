"""Generate and run the frozen v0.2 cases with serial OpenCFD v1912."""

import argparse
import hashlib
import itertools
import json
import math
import re
import subprocess
import time
from bisect import bisect_left
from pathlib import Path

from audit import AF, ROOT, read_rows
from pilot import CMU, HEIGHT, KAPPA, Z0, generate, profile

SPEC = json.loads((ROOT / "experiments/protocol.json").read_text())
NX, NY = SPEC["mesh"]["nx"], SPEC["mesh"]["ny"]
BANDS = SPEC["mesh"]["z_bands"]
FIELDS = ("U", "k", "epsilon")


def centres(bands=BANDS):
    edges = [0.0]
    for length, count, expansion in bands:
        r = expansion ** (1 / (count - 1))
        first = length / sum(r**i for i in range(count))
        for i in range(count):
            edges.append(edges[-1] + first * r**i)
    return [round((a + b) / 2, 14) for a, b in itertools.pairwise(edges)]


Z = centres()
NZ = len(Z)
N = NX * NY * NZ


def approach():
    pin = json.loads((ROOT / "data/manifest.json").read_text())["A"]["md5"][AF]
    data = read_rows((ROOT / "data/A" / AF).read_bytes(), AF, pin)
    return [(r[0], r[1], r[-1]) for r in data]


DATA = approach()
U_H = next(u for z, u, k in DATA if z == HEIGHT)


def linear(z, axis, values):
    if not axis[0] <= z <= axis[-1]:
        raise ValueError(f"Outside interpolation interval: {z}")
    j = bisect_left(axis, z)
    if axis[j] == z:
        return values[j]
    w = (z - axis[j - 1]) / (axis[j] - axis[j - 1])
    return (1 - w) * values[j - 1] + w * values[j]


def inlet(name, z):
    if not math.isfinite(z) or z <= 0:
        raise ValueError("Positive finite height required")
    option = SPEC["cases"][name]
    if not option["measured"]:
        return profile(z, U_H)
    heights, speeds, energies = zip(*DATA)
    if z < heights[0]:
        u = speeds[0] * math.log1p(z / Z0) / math.log1p(heights[0] / Z0)
        k = energies[0]
    else:
        at = min(z, heights[-1])
        u = linear(at, heights, speeds)
        k = linear(at, heights, energies)
    eps = option["epsilon_factor"] * CMU**0.75 * k**1.5 / (KAPPA * (z + Z0))
    return u, k, eps


def foam_list(values, vector=False):
    items = [f"({v:.14g} 0 0)" if vector else f"{v:.14g}" for v in values]
    kind = "vector" if vector else "scalar"
    return f"nonuniform List<{kind}>\n{len(items)}\n(\n" + "\n".join(items) + "\n);"


def setup(case, name):
    rough = SPEC["cases"][name]["wall_z0_m"]
    write_case(case, name, NX, NY, BANDS, rough, [inlet(name, z) for z in Z])


def write_case(case, name, nx, ny, bands, rough, values, *, inlet_x=None):
    nz = sum(row[1] for row in bands)
    if len(values) != nz:
        raise ValueError("Inlet size mismatch")
    grading = "(" + " ".join(f"({a} {b} {c})" for a, b, c in bands) + ")"
    generate(case, steps=SPEC["iterations"], volume=(nx, ny, nz, grading), inlet_x=inlet_x)
    p = case / "system/controlDict"
    p.write_text(
        re.sub(
            r"writeInterval\s+\d+;",
            f"writeInterval {SPEC['write_interval']};",
            p.read_text(),
        )
    )
    p = case / "0/nut"
    p.write_text(p.read_text().replace(f"z0 uniform {Z0};", f"z0 uniform {rough};"))
    for j, key in enumerate(FIELDS):
        p = case / "0" / key
        original = p.read_text()
        column = [row[j] for row in values]
        boundary = foam_list((v for v in column for _ in range(ny)), j == 0)
        internal = foam_list((v for v in column for _ in range(nx * ny)), j == 0)
        header, body = original.split("internalField uniform ", 1)
        tail = body.split("    outlet", 1)[1]
        # epsilon's wall placeholder cannot inherit a volume-sized list.
        tail = tail.replace("value $internalField;", "value uniform 0.1;")
        p.write_text(
            header + "internalField " + internal + "\nboundaryField\n{\n"
            "    inlet { type fixedValue; value " + boundary + " }\n    outlet" + tail
        )
    (case / "variant").write_text(name + "\n")


def input_hashes(case):
    """Fingerprint the actual dictionaries and initial fields, excluding mesh output."""
    return {
        str(path.relative_to(case).as_posix()): hashlib.sha256(
            path.read_bytes()
        ).hexdigest()
        for folder in ("0", "system", "constant")
        for path in sorted((case / folder).iterdir())
        if path.is_file()
    }


def execute(case, cmd):
    log = case / ("log." + cmd)
    start = time.perf_counter()
    with log.open("w") as stream:
        subprocess.run(
            [cmd], cwd=case, stdout=stream, stderr=subprocess.STDOUT, check=True
        )
    return round(time.perf_counter() - start, 3)


def run(case, name):
    setup(case, name)
    solve(case, name, NX, NY, Z)


def solve(case, name, nx, ny, heights):
    cells = nx * ny * len(heights)
    execute(case, "blockMesh")
    execute(case, "checkMesh")
    log = (case / "log.checkMesh").read_text()
    if "Mesh OK." not in log or not re.search(rf"cells:\s+{cells}\b", log):
        raise ValueError("Check log.checkMesh")
    # Check patch ordering from actual mesh before prescribing a nonuniform list.
    mesh = case / "constant/polyMesh"
    points = re.findall(r"^\(([^()]+)\)$", (mesh / "points").read_text(), re.MULTILINE)
    faces = re.findall(r"^4\(([^()]+)\)$", (mesh / "faces").read_text(), re.MULTILINE)
    start = int(
        re.search(r"inlet\s*\{[^}]*startFace\s+(\d+)", (mesh / "boundary").read_text())[
            1
        ]
    )
    for n in range(ny * len(heights)):
        height = (
            sum(float(points[int(i)].split()[2]) for i in faces[start + n].split()) / 4
        )
        if not math.isclose(height, heights[n // ny], abs_tol=1e-10):
            raise ValueError(f"Unexpected inlet face {n} at {height} m")
    seconds = execute(case, "simpleFoam")
    (case / "seconds").write_text(str(seconds))
    print(name, seconds)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("name", choices=SPEC["cases"])
    args = parser.parse_args()
    run(args.root / args.name, args.name)
