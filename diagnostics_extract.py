"""Extract the final pair, three earlier U snapshots and native empty profiles."""

import argparse
import csv
import tempfile
from itertools import product
from pathlib import Path

import building_report as base
import wake
from building_extract import POINTS, T, archive_case, interpolate, stencil
from diagnostics import ARCHIVE, CASES, PLAN, SST, kind, setup
from drift import numbers
from experiment import inlet, input_hashes
from wake_extract import HEADER, variables, wall_rows
from wake_extract import extract as extract_reference

EARLY = PLAN["checkpoints"][:-2]
HISTORY = ["x", "y", "z", *(f"U_{step}" for step in EARLY)]
NATIVE = ["x", "y", "z", "U", "k", "dissipation"]


def columns(mesh):
    if mesh.domain != "empty":
        raise ValueError("Native drift columns require an empty domain")
    x, y, z = mesh.centres
    for i, j, k in product(
        (0, max(i for i, v in enumerate(x) if v < 0), len(x) - 1),
        (0, len(y) // 2, len(y) - 1),
        (i for i, v in enumerate(z) if 0.01 <= v <= 0.3),
    ):
        yield (x[i], y[j], z[k]), mesh.index[i, j, k]


def read_field(path, step, key, mesh):
    txt = (path / str(step) / key).read_text().split("internalField", 1)[1]
    return numbers(txt, len(mesh.cells))


def write_history(path, archive, name, mesh):
    fields = [read_field(path, s, "U", mesh) for s in EARLY]
    base.table(
        archive / f"{name}_early.csv",
        HISTORY,
        ([*p, *interpolate(stencil(mesh, p), fields)] for p in POINTS),
    )


def recover(root, archive):
    """Match the original reference evidence before augmenting its history."""
    archive.mkdir(exist_ok=True, parents=True)
    for model in ("kOmegaSST", "kEpsilon"):
        name = model + "_building"
        with tempfile.TemporaryDirectory() as tmp:
            check = Path(tmp)
            extract_reference(root, check, model, "building")
            for suffix in (".csv", "_wall.csv", ".json"):
                file = name + suffix
                if (check / file).read_bytes() != (wake.ARCHIVE / file).read_bytes():
                    raise ValueError(f"Different reference evidence in {file}")
        write_history(root / name, archive, name, wake.grid("building"))


def extract(root, archive, name):
    variant, domain = CASES[name]
    path = root / name
    model = "kOmegaSST" if variant in SST else "kEpsilon"
    with tempfile.TemporaryDirectory() as tmp:
        expected = Path(tmp) / name
        mesh = setup(expected, name)
        if input_hashes(expected) != input_hashes(path):
            raise ValueError(f"{name} dictionaries differ from the protocol")
    log = (path / "log.simpleFoam").read_text()
    if (
        (path / "variant").read_text().strip() != name
        or f"Selecting RAS turbulence model {model}\n" not in log
        or not log.rstrip().endswith("End")
    ):
        raise ValueError(f"Wrong model or incomplete solve for {name}")
    names = variables(model)
    option, profile = (
        (model, wake.profile) if variant in SST else (kind(variant), inlet)
    )
    archive_case(path, archive, mesh, option, name, profile, names)
    with (archive / f"{name}_wall.csv").open("w", newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(HEADER)
        writer.writerows(wall_rows(path, mesh))
    if domain == "building":
        write_history(path, archive, name, mesh)
    else:
        fields = [read_field(path, T, k, mesh) for k in names]
        base.table(
            archive / f"{name}_native.csv",
            NATIVE,
            ([*p, *(field[i] for field in fields)] for p, i in columns(mesh)),
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    parser.add_argument(
        "--recover-references",
        action="store_true",
        help="Re-extract original v0.3.1 reference histories only",
    )
    args = parser.parse_args()
    if args.recover_references:
        recover(args.root, args.archive)
        raise SystemExit(0)
    for name in CASES:
        extract(args.root, args.archive, name)
