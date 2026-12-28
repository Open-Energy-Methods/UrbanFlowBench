"""Extract and rescore Case A stress-based inlet trials. Offline by default."""

import argparse
import csv
import json
import math
import tempfile
from pathlib import Path

import transport as tr
from drift import numbers
from experiment import DATA, FIELDS, SPEC, input_hashes, linear
from pilot import CMU
from sensitivity import ARCHIVE as PRIOR
from sensitivity import gradient
from sensitivity_report import derivative
from stress import ARCHIVE, HEIGHTS, PLAN, RUNS, prescribe, setup, tau

GRID = tr.BASE
LEFT = GRID.xs[1]
MID = GRID.ny // 2
RANGE = range(GRID.levels[0] - 1, GRID.levels[-1] + 3)
NATIVE_HEADER = ["ix", "iz", "U_m_s", "W_m_s", "nut_m2_s"]


def table(path, header, rows):
    with path.open("w", newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def neighbours():
    for x in (LEFT, LEFT + 1):
        for i in RANGE:
            yield x, i, x + GRID.nx * (MID + GRID.ny * i)


def extract(root, archive, name):
    path = root / name
    with tempfile.TemporaryDirectory() as temp:
        expected = Path(temp) / name
        setup(expected, name)
        if input_hashes(expected) != input_hashes(path):
            raise ValueError(f"{name} inputs do not match frozen settings")
    log = (path / "log.simpleFoam").read_text()
    if "Selecting RAS turbulence model kEpsilon\n" not in log:
        raise ValueError("Wrong model")
    tr.extract(path, archive / name, name, prescribed=prescribe)
    folder = path / str(tr.T)
    velocity = (folder / "U").read_text().split("internalField", 1)[1]
    vectors = velocity.split("\n(\n", 1)[1].split("\n)", 1)[0].splitlines()
    nut = numbers((folder / "nut").read_text().split("internalField", 1)[1], GRID.n)
    records = []
    for x, i, n in neighbours():
        u, _, w = map(float, vectors[n].strip("() ").split())
        records.append([x, i, u, w, nut[n]])
    table(archive / name / "centre.csv", NATIVE_HEADER, records)


def stress_column(z, u, w, nut, dx):
    """Approximate xz Reynolds stress at the centre plane x=0 using two columns."""
    if (
        dx <= 0
        or len(z) < 3
        or any(len(a) != 2 or any(len(v) != len(z) for v in a) for a in (u, w, nut))
    ):
        raise ValueError("Invalid centre stencil")
    out = []
    for i in range(1, len(z) - 1):
        dw_dx = (w[1][i] - w[0][i]) / dx
        out.append(
            sum(nut[j][i] * (derivative(z, u[j], i) + dw_dx) for j in (0, 1)) / 2
        )
    return out


def recovered(folder, samples):
    columns = {LEFT: [], LEFT + 1: []}
    with (folder / "centre.csv").open() as stream:
        r = csv.reader(stream)
        if next(r, None) != NATIVE_HEADER:
            raise ValueError("Unexpected centre columns")
        for row, (x, i, _) in zip(r, neighbours(), strict=True):
            ix, iz, u, w, nut = map(float, row)
            if (
                (ix, iz) != (x, i)
                or not all(map(math.isfinite, (u, w, nut)))
                or nut < 0
            ):
                raise ValueError("Invalid centre stencil")
            if (x, MID, i) in samples and samples[x, MID, i][3] != u:
                raise ValueError("Shared U sample mismatch")
            columns[x].append((u, w, nut))
    u, w, nut = zip(*(zip(*c, strict=True) for c in columns.values()), strict=True)
    heights = [GRID.z[i] for i in RANGE]
    values = stress_column(heights, u, w, nut, GRID.x[LEFT + 1] - GRID.x[LEFT])
    return [linear(z, heights[1:-1], values) for z, _, _ in tr.MEASURED]


def assumptions(archive):
    rows = []
    for z, _, k in DATA:
        stress = tau(z)
        eq = math.sqrt(CMU) * k
        e0, e1, e2 = (
            prescribe(key, z)[2] for key in ("shear10", "stress10", "production10")
        )
        rows.append(
            [
                z,
                "table" if z in HEIGHTS else "interpolated",
                stress,
                k,
                gradient(z, 5),
                eq,
                e0,
                e1,
                e2,
                e1 / e0,
                e2 / e0,
            ]
        )
    table(
        archive / "assumptions.csv",
        [
            "z_m",
            "status",
            "tau_input",
            "k_input",
            "S_s_inv",
            "tau_equilibrium",
            "eps_shear",
            "eps_stress",
            "eps_production",
            "stress_over_shear",
            "production_over_shear",
        ],
        rows,
    )


def replay(samples, run):
    original, meta = tr.read(PRIOR / "shear5")
    if meta["input_sha256"] != run["input_sha256"]:
        raise ValueError("Replay has different dictionaries")
    deltas = {
        field: max(
            abs(original[p][j + offset] - samples[p][j + offset])
            for p in samples
            for offset in (0, 3)
        )
        for j, field in enumerate(FIELDS)
    }
    return {
        "max_abs_delta": deltas,
        "same_residuals": meta["residuals"] == run["residuals"],
        "same_fluxes": all(meta[key] == run[key] for key in ("q_in", "q_out")),
    }


def decision(reports):
    if set(reports) != set(RUNS):
        raise ValueError("Incomplete matrix")
    primary = PLAN["candidate"]
    return primary if reports[primary]["passed"] else None


def rebuild(archive):
    reports = {}
    profiles = []
    for name in RUNS:
        samples, run = tr.read(archive / name)
        result = reports[name] = tr.score(name, samples, run, prescribed=prescribe)
        if name == "shear10":
            reference = replay(samples, run)
        result["bounding_messages"] = run["bounding_messages"]
        result["worst_drift_m"] = {
            key: [GRID.x[x], round(-0.84 + 1.68 * (y + 0.5) / GRID.ny, 14), GRID.z[i]]
            for key, (x, y, i) in result["worst_drift_indices"].items()
        }
        rows = []
        for (z, u, k), model in zip(
            tr.MEASURED, recovered(archive / name, samples), strict=True
        ):
            uc, kc, eps = (GRID.centre(samples, z, j) for j in range(3))
            rows.append(
                [
                    name,
                    z,
                    u,
                    k,
                    uc,
                    kc,
                    eps,
                    100 * (uc / u - 1),
                    100 * (kc / k - 1),
                    tau(z),
                    model,
                ]
            )
        profiles.extend(rows)
        result["worst_reconstruction_m"] = {
            key: max(rows, key=lambda row: abs(row[j]))[1]
            for key, j in (("U", 7), ("k", 8))
        }
    contrasts = {}
    for family in ("shear", "stress", "production"):
        low, high = [reports[family + v] for v in ("10", "18")]
        contrasts[family] = {
            k: {col: high[k][col] - low[k][col] for col in low[k]}
            for k in ("drift_pct", "tunnel_pct")
        }
    table(
        archive / "profiles.csv",
        [
            "case",
            "z_m",
            "U_obs",
            "k_obs",
            "U_centre",
            "k_centre",
            "epsilon_centre",
            "U_error_pct",
            "k_error_pct",
            "tau_input",
            "tau_centre_estimate",
        ],
        profiles,
    )
    assumptions(archive)
    out = {
        "runs": reports,
        "eligible": decision(reports),
        "candidate": PLAN["candidate"],
        "limits": SPEC["limits"],
        "change_18_minus_10_pp": contrasts,
        "replay": reference,
    }
    (archive / "decision.json").write_text(
        json.dumps(out, indent=2, allow_nan=False) + "\n"
    )
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    parser.add_argument("--extract", type=Path)
    args = parser.parse_args()
    if args.extract:
        for name in RUNS:
            extract(args.extract, args.archive, name)
    print("Eligible inlet:", rebuild(args.archive)["eligible"])
