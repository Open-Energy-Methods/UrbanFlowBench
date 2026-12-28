"""Rescore paired simulations and empty controls without OpenFOAM."""

import argparse
import csv
import json
import math
from itertools import pairwise
from pathlib import Path

import building_report as base
import wake
from building_extract import AXIS, POINTS, TIMES, T, bracket
from diagnostics import ARCHIVE, PLAN, SST, grid, kind
from diagnostics_extract import EARLY, HISTORY, NATIVE, columns
from experiment import inlet
from transport import MEASURED, RES
from wake_report import crossing, signals, wall

MONITOR = tuple(PLAN["monitor_m"])
REFERENCE = ("kOmegaSST", "kEpsilon")


def extra_rows(path, header, points):
    with path.open() as stream:
        reader = csv.reader(stream)
        if next(reader, None) != header:
            raise ValueError(f"Bad columns in {path}")
        for row, p in zip(reader, points, strict=True):
            values = tuple(map(float, row))
            if (
                len(row) != len(header)
                or not all(map(math.isfinite, values))
                or any(
                    a != float(format(b, ".12g"))
                    for a, b in zip(values[:3], p, strict=True)
                )
            ):
                raise ValueError(f"Invalid coordinate or field in {path}")
            yield p, values[3:]


def native(archive, name, mesh, variant, expected):
    rows = extra_rows(
        archive / f"{name}_native.csv", NATIVE, (p for p, _ in columns(mesh))
    )
    maxima = {}
    for p, values in rows:
        if min(values[1:]) <= 0:
            raise ValueError("Nonpositive turbulence field")
        targets = (
            wake.profile("kOmegaSST", p[2])
            if variant in SST
            else inlet(kind(variant), p[2])
        )
        for field, v, ref in zip(
            ("U", "k", "omega" if variant in SST else "epsilon"),
            values,
            targets,
            strict=True,
        ):
            error = 100 * (v / ref - 1)
            if field not in maxima or abs(error) > abs(maxima[field]["signed_pct"]):
                maxima[field] = {"signed_pct": error, "at_m": p}
    if set(expected) != set(maxima) or any(
        not math.isclose(abs(maxima[k]["signed_pct"]), v, abs_tol=1e-7)
        for k, v in expected.items()
    ):
        raise ValueError(f"Drift mismatch for {name}")
    return maxima


def interval(before, after):
    change = {p: abs(after[p] - before[p]) / base.H for p in POINTS}
    peak = max(change, key=change.get)
    result = {"peak": change[peak], "at_m": peak}
    for height in (10, 100):
        plane = [v for p, v in change.items() if p[2] == height / 1000]
        if len(plane) != 60:
            raise ValueError("Incomplete horizontal plane")
        result[str(height)] = {
            "peak": max(plane),
            "over_limit": sum(v > base.PLAN["checkpoint_limit"] for v in plane),
        }
    return result


def history(archive, name, samples):
    data = {s: {} for s in EARLY}
    for p, row in extra_rows(archive / f"{name}_early.csv", HISTORY, POINTS):
        for s, u in zip(EARLY, row, strict=True):
            data[s][p] = u
    for j, s in enumerate(TIMES):
        data[s] = {p: samples[p][4 * j] for p in POINTS}
    return {
        "monitor_U": {str(t): values[MONITOR] for t, values in data.items()},
        "intervals": {
            str(t): interval(data[prev], data[t]) for prev, t in pairwise(data)
        },
    }


def prescribed(mesh, variant, z):
    """Interpolate the discrete inlet faces to the same heights as the tunnel."""
    heights = mesh.centres[2]
    values = [(inlet(kind(variant), heights[j]), w) for j, w in bracket(heights, z)]
    return [sum(row[i] * w for row, w in values) for i in (0, 1)]


def rebuild(archive):
    runs, pairs, fields, approach = {}, {}, {}, []
    meshes = {}
    for variant, domains in {
        **{k: ["empty", "building"] for k in REFERENCE},
        **PLAN["variants"],
    }.items():
        reference = variant in REFERENCE
        source = wake.ARCHIVE if reference else archive
        sst = variant in SST or variant == "kOmegaSST"
        for domain in domains:
            name = f"{variant}_{domain}"
            key = (variant in ("lower", "equilibriumLower"), domain)
            if key not in meshes:
                meshes[key] = grid(variant, domain)
            mesh = meshes[key]
            samples, meta = base.read_samples(source, name, domain, len(mesh.cells))
            equations = (*RES[:-1], "omega" if sst else "epsilon")
            r = runs[name] = base.numerical(samples, meta, equations)
            r["bounding_messages"] = meta["bounding_messages"]
            final = fields[name] = {p: values[4:] for p, values in samples.items()}
            walls = wall(source, name, mesh)
            if domain == "building":
                r.update(history(ARCHIVE if reference else archive, name, samples))
                r["floor_return_m"] = {
                    step: crossing(surfaces["wake"])["return_m"]
                    for step, surfaces in walls.items()
                }
                r["building_wall_units"] = meta[str(T)]["wall_units"]
            else:
                floor = walls[str(T)]["floor"]
                r["floor_stress"] = [
                    floor[0],
                    min(floor, key=lambda item: abs(item[0])),
                    floor[-1],
                ]
                drift = r["drift_pct"] = meta[str(T)]["drift_pct"]
                if not reference:
                    r["worst_native"] = native(archive, name, mesh, variant, drift)
                r["reconstruction_pct"] = {
                    k: max(
                        100 * abs(final[p][j] / row[i] - 1)
                        for p, row in zip(AXIS, MEASURED, strict=True)
                    )
                    for k, j, i in (("U", 0, 1), ("k", 3, 2))
                }
                approach.extend(
                    [
                        variant,
                        *row,
                        *prescribed(mesh, variant, row[0]),
                        final[p][0],
                        final[p][3],
                    ]
                    for p, row in zip(AXIS, MEASURED, strict=True)
                )
        if "building" not in domains:
            continue
        pred, empty = fields[variant + "_building"], fields[variant + "_empty"]
        pair = pairs[variant] = {
            "passed": all(runs[variant + "_" + d]["passed"] for d in domains),
            "wake_U": base.profiles(pred)["wake"]["x_m_U_m_s"],
            "regions": {
                k: base.metrics(pred, points) for k, points in base.REGIONS.items()
            },
        }
        if not reference:
            ref = "kOmegaSST" if sst else "kEpsilon"
            baseline = signals(fields[ref + "_building"], fields[ref + "_empty"])
            pair["reference"] = ref
            pair["change"] = base.compare(baseline, signals(pred, empty))
            base.paired_csv(archive, variant, empty, pred)
    base.table(
        archive / "approach.csv",
        [
            "variant",
            "z_m",
            "U_obs",
            "k_obs",
            "U_inlet",
            "k_inlet",
            "U_empty",
            "k_empty",
        ],
        approach,
    )
    result = {"runs": runs, "pairs": pairs}
    (archive / "summary.json").write_text(
        json.dumps(result, indent=2, allow_nan=False) + "\n"
    )
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    for name, r in rebuild(parser.parse_args().archive)["runs"].items():
        print(name, r["checks"])
