"""Reconstruct local wall dissipation and boundary shear from saved v1912 fields."""

import math
import re

from balance_data import NU, integers, rows
from drift import field, numbers
from experiment import NX, NY, Z
from neutral import ROUGH, RUNS, USTAR, C, H, K, wall
from stress_report import table
from transport import BASE, T

COUNT = NX * NY
KEYS = [(i % NX, i // NX) for i in range(COUNT)]
HEADER = ["ix", "iy", "U_first", "k_first", "epsilon_first", "nut_ground"]
TOP = ["U_last", "U_top", "nut_top"]


def owners(case, patch):
    mesh = case / "constant/polyMesh"
    entry = re.search(
        r"\b" + patch + r"\s*\{([^}]*)\}", (mesh / "boundary").read_text()
    )[1]
    start = int(re.search(r"startFace\s+(\d+)", entry)[1])
    n = int(re.search(r"nFaces\s+(\d+)", entry)[1])
    first = 0 if patch == "ground" else BASE.n - COUNT
    result = [i - first for i in integers(mesh / "owner")[start : start + n]]
    if sorted(result) != list(range(COUNT)):
        raise ValueError(f"Unexpected {patch} owners")
    return result


def extract_wall(case, out, name, step=T):
    folder = case / str(step)
    source = {q: (folder / q).read_text() for q in ["U", "k", "epsilon", "nut", "phi"]}
    cells = {
        q: numbers(source[q].split("internalField", 1)[1], BASE.n)
        for q in ("U", "k", "epsilon")
    }

    def patch(q, label):
        values = field(source[q], label, COUNT)
        return dict(zip(owners(case, label), values, strict=True))

    for label in ("ground", "top"):
        if any(field(source["phi"], label, COUNT)):
            raise ValueError("Nonzero boundary flux")
    floor = patch("nut", "ground")
    driven = RUNS[name][1] == "shear"
    if driven:
        top_u = patch("U", "top")
        top_nut = patch("nut", "top")
    values = []
    for i, key in enumerate(KEYS):
        row = [*key, cells["U"][i], cells["k"][i], cells["epsilon"][i], floor[i]]
        if driven:
            row.extend([cells["U"][i - COUNT], top_u[i], top_nut[i]])
        values.append(row)
    table(out / "wall.csv", HEADER + (TOP if driven else []), values)


def stats(values):
    return {
        "min": min(values),
        "mean": math.fsum(values) / len(values),
        "max": max(values),
    }


def wall_summary(folder, name):
    rule, top, _, matched = RUNS[name]
    z0 = ROUGH[rule]
    y = Z[0]
    kw, zw = wall(z0, y, matched)
    driven = top == "shear"
    bottom, upper, local, shifted, drag = [], [], [], [], []
    for _, v in rows(folder / "wall.csv", HEADER + (TOP if driven else []), KEYS):
        u, k, e, nut = v[:4]
        if min(u, k, e, nut + NU) <= 0:
            raise ValueError("Invalid floor data")
        scale = C["Cmu"] ** 0.25 * math.sqrt(k)
        bottom.append((NU + nut) * u / y)
        # Compare with wall relations evaluated at the *saved* local k.
        local.append(100 * (e * kw * y / scale**3 - 1))
        shifted.append(100 * (e * K * (y + z0) / scale**3 - 1))
        drag.append(100 * ((NU + nut) * math.log1p(y / zw) / (scale * y * kw) - 1))
        if driven:
            last, up, nut_top = v[4:]
            if min(last, up, NU + nut_top) <= 0:
                raise ValueError("Invalid upper data")
            upper.append((NU + nut_top) * (up - last) / (H - Z[-1]))
    report = {
        "faces": COUNT,
        "floor_shear_m2_s2": stats(bottom),
        "epsilon_vs_configured_pct": stats(local),
        "epsilon_vs_shifted_pct": stats(shifted),
        "drag_law_pct": stats(drag),
    }
    if rule == "equilibrium":
        report["floor_vs_target_pct"] = stats(
            [100 * (t / USTAR**2 - 1) for t in bottom]
        )
        report["top_shear_m2_s2"] = stats(upper) if driven else None
        report["top_type"] = top
    return report
