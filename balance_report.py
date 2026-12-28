"""Recompute the v0.3.4 transport and shear diagnostics offline."""

import argparse
import json
import math
from pathlib import Path

from balance import DZ, aggregate, control, evaluate, vertical
from balance_data import ARCHIVE, CORE, NU, PLAN, load
from sensitivity import gradient
from stress import HEIGHTS, RUNS, prescribe, tau
from transport import MEASURED


def momentum():
    top = math.fsum(DZ)
    obs = [(z, tau(z) + NU * gradient(z, 5)) for z, _, _ in MEASURED if z in HEIGHTS]
    mean = math.fsum(v for z, v in obs) / len(obs)
    slope = math.fsum((top - z) * v for z, v in obs) / math.fsum(
        (top - z) ** 2 for z, v in obs
    )
    records = [
        {
            "z": z,
            "reynolds": tau(z),
            "total": v,
            "constant": mean,
            "top_zero": slope * (top - z),
        }
        for z, v in obs
    ]
    rmse = {
        k: math.sqrt(
            math.fsum((r["total"] - r[k]) ** 2 for r in records) / len(records)
        )
        for k in ("constant", "top_zero")
    }
    return {"top_m": top, "dp_kin_dx": -slope, "rmse": rmse, "points": records}


def bands(rows):
    return {key: aggregate(rows, b) for key, b in PLAN["bands_m"].items()}


def build(archive=ARCHIVE):
    inlet = {}
    final = {}
    for name in RUNS:
        rule = RUNS[name][0]
        if rule not in inlet:
            inlet[rule] = {
                str(f): bands(vertical(lambda z, n=name: prescribe(n, z), f))
                for f in PLAN["refinements"]
            }
        cells, flux = load(archive, name)
        final[name] = bands({p: evaluate(p, cells, flux) for p in CORE})
    return {
        "momentum": momentum(),
        "control": control(),
        "parallel": inlet,
        "final": final,
    }


def rounded(x):
    if isinstance(x, dict):
        return {
            key: float(f"{value:.6g}")
            if key == "max_relative_flux_mismatch"
            else rounded(value)
            for key, value in x.items()
        }
    if isinstance(x, list):
        return [rounded(v) for v in x]
    if isinstance(x, float):
        return round(x, 9)
    return x


def render(data):
    return json.dumps(rounded(data), indent=2, allow_nan=False) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    archive = parser.parse_args().archive
    (archive / "summary.json").write_text(render(build(archive)))
