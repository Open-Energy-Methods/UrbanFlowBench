"""Reconstruct Case C probe and convergence evidence from serial OpenFOAM fields."""

import csv
import hashlib
import json
import math
import re
from pathlib import Path
from tempfile import TemporaryDirectory

from array_case import AF, CASES, SPEC, ArrayMesh, direction
from building_extract import interpolate, stencil
from drift import field, numbers
from experiment import input_hashes
from inventory import rows
from transport import RES, residuals

END = SPEC["steps"]
TIMES = (END - SPEC["write_interval"], END)
STATIONS = (-0.8, 0.0, 0.8)
LEVELS = [z for z, _, _ in AF if 0.02 <= z <= 0.4]
HEADER = [
    "id",
    "x",
    "y",
    "z",
    *(f"{k}_{t}" for t in TIMES for k in ("u", "v", "w", "k", "epsilon")),
]


def measurements():
    data = {name: {} for name, (layout, _) in CASES.items() if layout != "empty"}
    points = {}
    for i, angle, height, x, y, z, speed in rows("RS_caseC.csv"):
        key = f"{height}_{angle:g}"
        pt = (x, y, z)
        if (
            not i.is_integer()
            or i in data[key]
            or speed < 0
            or z != 0.02
            or points.setdefault(int(i), pt) != pt
        ):
            raise ValueError("Invalid or unmatched Case C observation")
        data[key][int(i)] = speed
    if (
        len(points) != 120
        or len(set(points.values())) != 120
        or any(d.keys() != points.keys() for d in data.values())
    ):
        raise ValueError("Incomplete Case C coverage")
    return dict(sorted(points.items())), data


def positions(name, points):
    layout, theta = CASES[name]
    out = points.copy()
    if layout == "empty":
        dx, dy = direction(theta)
        for s in STATIONS:
            for z in LEVELS:
                out[f"s{s}_{z}"] = (s * dx, s * dy, z)
    return out


def vectors(text, n):
    count, block = re.search(
        r"List<vector>\s+(\d+)\s*\(\s*\n(.*?)\n\s*\)\s*;", text, re.DOTALL
    ).groups()
    values = [
        tuple(map(float, line.strip(" ()").split())) for line in block.splitlines()
    ]
    if (
        int(count) != n
        or len(values) != n
        or any(len(v) != 3 or not all(map(math.isfinite, v)) for v in values)
    ):
        raise ValueError("Bad velocity field")
    return values


def snapshot(path, m, weights):
    n = len(m.cells)
    count = len(m.inlet)
    vel = (path / "U").read_text()
    u, v, w = zip(*vectors(vel, n), strict=True)
    inlet = vectors(vel.split("boundaryField")[1].split("inlet", 1)[1], count)
    dx, dy = m.direction(m.theta)
    vals = [u, v, w]
    prescribed = [m.profile(z) for z in m.centres[2]]
    for i, p in zip(m.inlet, inlet, strict=True):
        target = prescribed[m.cells[i][2]][0]
        if math.dist(p, (target * dx, target * dy, 0)) > 1e-8:
            raise ValueError("Velocity inlet mismatch")
    for j, key in enumerate(("k", "epsilon"), 1):
        txt = (path / key).read_text()
        vals.append(numbers(txt, n))
        for i, value in zip(m.inlet, field(txt, "inlet", count), strict=True):
            if not math.isclose(value, prescribed[m.cells[i][2]][j], rel_tol=1e-8):
                raise ValueError("Turbulence inlet mismatch")
    numbers((path / "p").read_text(), n)
    numbers((path / "nut").read_text(), n)
    phi = (path / "phi").read_text()
    qin = -math.fsum(field(phi, "inlet", count))
    qout = math.fsum(field(phi, "outlet", len(m.outlet)))
    if min(qin, qout) <= 0:
        raise ValueError("Bad flow direction")
    state = {
        "qin": qin,
        "qout": qout,
        "min_k": min(vals[3]),
        "min_epsilon": min(vals[4]),
    }
    return state, {key: interpolate(wt, vals) for key, wt in weights.items()}


def digest(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def verify_inputs(m):
    with TemporaryDirectory() as root:
        path = Path(root) / "case"
        m.setup(path)
        return input_hashes(path)


def extract(root, out):
    points, _ = measurements()
    extract_matrix(root, out, points, CASES, ArrayMesh, positions)


def extract_matrix(root, out, points, cases, mesh_class, probe_locations):
    """Archive runs sharing the Case C and D checkpoint format."""
    out.mkdir(parents=True, exist_ok=True)
    meta = {}
    for name, args in cases.items():
        path = root / name
        m = mesh_class(*args)
        if m.spec["steps"] != END or m.spec["write_interval"] != TIMES[1] - TIMES[0]:
            raise ValueError("Unexpected checkpoint times")
        if input_hashes(path) != verify_inputs(m):
            raise ValueError(f"Input mismatch in {name}")
        log = (path / "log.simpleFoam").read_text()
        if "OPENFOAM=1912 patch=200626" not in log:
            raise ValueError("Different solver build")
        residual = residuals(log, END, m.spec["window"])
        info = {
            "mesh": m.verify(path),
            "inputs": input_hashes(path),
            "seconds": float((path / "seconds").read_text()),
            "residual_max": dict(
                zip(RES, map(max, zip(*residual.values(), strict=True)), strict=True)
            ),
        }
        pts = probe_locations(name, points)
        weights = {i: stencil(m, p) for i, p in pts.items()}
        snapshots = []
        for t in TIMES:
            info[str(t)], sample = snapshot(path / str(t), m, weights)
            snapshots.append(sample)
        target = out / f"{name}.csv"
        with target.open("w", newline="") as f:
            writer = csv.writer(f, lineterminator="\n")
            writer.writerow(HEADER)
            for i, pt in pts.items():
                writer.writerow(
                    [
                        i,
                        *pt,
                        *(
                            f"{value:.12g}"
                            for sample in snapshots
                            for value in sample[i]
                        ),
                    ]
                )
        info["sample_sha256"] = digest(target)
        meta[name] = info
        print("Extracted", name, flush=True)
    (out / "evidence.json").write_text(
        json.dumps(meta, indent=2, sort_keys=True) + "\n"
    )
