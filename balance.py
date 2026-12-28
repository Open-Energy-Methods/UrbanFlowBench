"""Steady incompressible k and epsilon budgets on orthogonal interior cells."""

import math
from itertools import product

from balance_data import NU, C, shift
from experiment import BANDS, NX, NY, Z
from pilot import KAPPA, Z0

DX, DY = 2.48 / NX, 1.68 / NY


def thicknesses():
    widths = []
    for length, count, ratio in BANDS:
        step = ratio ** (1 / (count - 1))
        factors = [step**i for i in range(count)]
        widths.extend(length * v / sum(factors) for v in factors)
    return widths


DZ = thicknesses()


def width(p, a):
    return (DX, DY, DZ[p[2]])[a]


def production(grad, nut):
    """Contract the symmetric deviatoric velocity gradient with the gradient."""
    return nut * (
        sum(
            grad[i][j] * (grad[i][j] + grad[j][i])
            for i, j in product(range(3), repeat=2)
        )
        - 2 / 3 * sum(grad[i][i] for i in range(3)) ** 2
    )


def terms(k, e, g, transport):
    out = {}
    for j, key in enumerate(("k", "epsilon")):
        source, sink = (g, e) if not j else (C["C1"] * g * e / k, C["C2"] * e * e / k)
        t = transport[j]
        balance = source - sink + t["diff_h"] + t["diff_z"] - t["adv_h"] - t["adv_z"]
        out[key] = {
            "source": source,
            "sink": sink,
            **t,
            "balance": balance,
            "upwind_balance": source
            - sink
            + t["diff_h"]
            + t["diff_z"]
            - t["up_h"]
            - t["up_z"],
        }
    return out


def evaluate(p, cells, flux, vertical_only=False, spacing=width, nu=NU):
    v = cells[p]
    grad = [[0.0] * 3 for _ in range(3)]
    transport = [
        {q + s: 0.0 for q in ("diff_", "adv_", "up_") for s in ("h", "z")}
        for _ in range(2)
    ]
    volume = math.prod(spacing(p, a) for a in range(3))
    net, through = 0.0, 0.0
    for a in (2,) if vertical_only else (0, 1, 2):
        suffix = "z" if a == 2 else "h"
        h = spacing(p, a)
        for side in (-1, 1):
            q = shift(p, a, side)
            w = cells[q]
            d = (h + spacing(q, a)) / 2
            weight = h / (2 * d)
            flow = 0.0 if vertical_only else side * flux[(*(p if side == 1 else q), a)]
            net += flow
            through += abs(flow)
            for i in range(3):
                grad[i][a] += side * weight * (w[i] - v[i]) / h
            for j, sigma in enumerate((C["sigmak"], C["sigmaEps"])):
                diff = nu + (v[5] + weight * (w[5] - v[5])) / sigma
                delta = w[3 + j] - v[3 + j]
                transport[j]["diff_" + suffix] += diff * delta / (h * d)
                # The bounded form subtracts the cell value times flux divergence.
                transport[j]["adv_" + suffix] += flow * weight * delta / volume
                transport[j]["up_" + suffix] += min(flow, 0.0) * delta / volume
    result = terms(v[3], v[4], production(grad, v[5]), transport)
    return result, volume, abs(net) / through if through else 0.0


def vertical(profile, factor=1, nu=NU):
    """Split each original cell without shifting the integration band faces."""
    cells = {}
    for i, (z, h) in enumerate(zip(Z, DZ, strict=True)):
        for j in range(factor):
            height = z + ((j + 0.5) / factor - 0.5) * h
            u, k, e = profile(height)
            cells[0, 0, i * factor + j] = (u, 0.0, 0.0, k, e, C["Cmu"] * k * k / e)

    def spacing(p, a):
        return DZ[p[2] // factor] / factor if a == 2 else 1.0

    return {
        (0, 0, i // factor, i % factor): evaluate(
            (0, 0, i), cells, None, True, spacing, nu
        )
        for i in range(factor, len(cells) - factor)
    }


def aggregate(rows, band):
    ids = [i for i, z in enumerate(Z) if band[0] <= z <= band[1]]
    records = [row for p, row in rows.items() if p[2] in ids]
    if not records:
        raise ValueError("No cells in band")
    result = {
        "count": len(records),
        "faces_m": [Z[ids[0]] - DZ[ids[0]] / 2, Z[ids[-1]] + DZ[ids[-1]] / 2],
        "max_relative_flux_mismatch": max(row[2] for row in records),
    }
    for key in ("k", "epsilon"):
        pairs = [(r[key], v) for r, v, _ in records]
        total = math.fsum(t["sink"] * v for t, v in pairs)
        if not math.isfinite(total) or total <= 0:
            raise ValueError("Invalid destruction integral")
        values = {k: math.fsum(t[k] * v for t, v in pairs) / total for k in pairs[0][0]}
        for k in ("balance", "upwind_balance"):
            values["absolute_" + k] = math.fsum(abs(t[k]) * v for t, v in pairs) / total
        values["mean_sink"] = total / math.fsum(v for _, v in pairs)
        result[key] = values
    return result


def log_profile(kappa, z, ustar=0.3):
    return (
        ustar / kappa * math.log1p(z / Z0),
        ustar**2 / math.sqrt(C["Cmu"]),
        ustar**3 / (kappa * (z + Z0)),
    )


def control():
    delta = C["C2"] - C["C1"]
    root = math.sqrt(C["Cmu"])
    required = math.sqrt(C["sigmaEps"] * delta * root)
    out = {}
    for key, kappa in (("compatible", required), ("configured", KAPPA)):
        expected = (kappa**2 / C["sigmaEps"] / root - delta) / C["C2"]
        out[key] = {"kappa": kappa, "exact_epsilon_balance": expected, "grids": {}}
        for f in (1, 2, 4):
            rows = vertical(lambda z, k=kappa: log_profile(k, z), f, nu=0.0)
            stats = aggregate(rows, (0.01, 0.30))
            out[key]["grids"][str(f)] = {
                "k": stats["k"]["balance"],
                "epsilon": stats["epsilon"]["balance"],
            }
    return out
