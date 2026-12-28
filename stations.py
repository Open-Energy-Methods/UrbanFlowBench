"""Case A v0.3.5. Recover three centreline profiles from the v0.3.3 fields."""

import json
from bisect import bisect_left
from copy import copy
from itertools import product

import transport as tr
from audit import ROOT
from balance_data import check_run, rows
from experiment import FIELDS, linear
from stress import ARCHIVE as PRIOR
from stress import prescribe
from stress_report import table

PLAN = json.loads((ROOT / "experiments/protocol_035.json").read_text())
ARCHIVE = ROOT / "results/stations"
GRID = tr.BASE
STATIONS = PLAN["stations_m"]
STEPS = PLAN["steps"]
MID = GRID.ny // 2
LEVELS = GRID.plane_levels
HEIGHTS = [GRID.z[i] for i in LEVELS]
HEADER = ["ix", "iy", "iz", *(f"{q}_{t}" for t in STEPS for q in FIELDS)]


def bracket(x):
    j = bisect_left(GRID.x, x)
    if not 0 < j < len(GRID.x) or not GRID.x[j - 1] < x < GRID.x[j]:
        raise ValueError("Station must lie between two cell centres")
    return j - 1, j


KEYS = sorted(product([i for x in STATIONS for i in bracket(x)], [MID], LEVELS))


def check_layout():
    if (
        STEPS != [tr.T0, tr.T]
        or list(FIELDS) != PLAN["fields"]
        or [z for z, _, _ in tr.MEASURED] != PLAN["heights_m"]
        or PLAN["y_m"] != 0
        or GRID.ny % 2 != 1
        or STATIONS != [-0.32, 0.0, 0.32]
    ):
        raise ValueError("Sampling plan differs from historical layout")


def load(archive, name):
    check_layout()
    values = dict(rows(archive / f"{name}.csv", HEADER, KEYS))
    old, meta = tr.read(PRIOR / name)
    if meta["case"] != name or meta["cells"] != GRID.n:
        raise ValueError("Unexpected run metadata")
    for key, v in values.items():
        if min(v) <= 0:
            raise ValueError("Expected positive U, k and epsilon for empty flow")
        if key in old and v != old[key]:
            raise ValueError("Mismatch with archived centre samples")
    return values


def extract(root, archive, name):
    check_layout()
    case = root / name
    check_run(case, name)
    grid = copy(GRID)
    grid.keys = KEYS
    tr.check_order(case, grid)
    first, last = [tr.snapshot(case, t, name, grid, prescribe)[0] for t in STEPS]
    archive.mkdir(exist_ok=True, parents=True)
    table(
        archive / f"{name}.csv",
        HEADER,
        ([*key, *first[key], *last[key]] for key in KEYS),
    )
    load(archive, name)


def sample(values, x, z, column):
    pair = bracket(x)
    axis = [GRID.x[ix] for ix in pair]
    profile = [
        linear(x, axis, [values[ix, MID, i][column] for ix in pair]) for i in LEVELS
    ]
    return linear(z, HEIGHTS, profile)
