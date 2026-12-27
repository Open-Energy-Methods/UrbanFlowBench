"""Extract and score profiles from the serial single-block pilot in pilot.py."""
import argparse
import csv
import json
import math
from pathlib import Path
import re

from pilot import Block, NX, NZ, profile, reference

LIMIT = {"U": 5., "k": 10., "epsilon": 15.}
BOUNDS = Block().bounds()
X0, X1 = BOUNDS["x"]
DX = (X1-X0)/NX

COLUMNS = [0, round(-X0/DX)-1, NX-1]
def heights(refined=False):
    """Native centres for the two blockMesh vertical grading definitions."""
    if not refined:
        return [round(.004*(i+.5), 12) for i in range(NZ)]
    ratio = 1.6**.2
    scale = .02 / sum(ratio**i for i in range(6))
    edges = [.02*i/9 for i in range(10)]
    for i in range(6):
        edges.append(edges[-1] + scale*ratio**i)
    edges.extend(.04+.004*i for i in range(1,231))
    return [round((a+b)/2, 14) for a,b in zip(edges, edges[1:])]


def levels(z):
    return [i for i, h in enumerate(z) if .01 <= h <= .30]


def numbers(text, n):
    match = re.search(r"nonuniform\s+List<(scalar|vector)>\s+(\d+)\s*\(\s*\n(.*?)\n\s*\)\s*;", text, re.S)
    if not match or int(match[2]) != n:
        raise ValueError("Unexpected OpenFOAM list or mesh size")
    # Take the streamwise component of vectors.
    data = [float(line.strip().strip("()").split()[0]) for line in match[3].splitlines()]
    if len(data) != n or not all(map(math.isfinite, data)):
        raise ValueError("Invalid field values")
    return data


def field(text, patch, nz):
    if patch == "internal":
        return numbers(text.split("internalField", 1)[1], NX*nz)
    body = re.search(r"\b" + patch + r"\s*\{([^}]*)\}", text)[1]
    fixed = re.search(r"value\s+uniform\s+([^;]+);", body)
    return [float(fixed[1])]*nz if fixed else numbers(body, nz)


def extract(case, step, refined=False):
    centres = heights(refined)
    nz = len(centres)
    folder = case / str(step)
    src = {key: (folder/key).read_text() for key in LIMIT}
    data = {key: field(text, "internal", nz) for key, text in src.items()}
    inlet = {key: field(text, "inlet", nz) for key, text in src.items()}
    phi = (folder/"phi").read_text()
    qin, qout = [-sum(field(phi, "inlet", nz)), sum(field(phi, "outlet", nz))]
    if min(qin, qout) <= 0:
        raise ValueError("Expected positive net through-flow")
    rows = []
    speed = reference()
    for i in levels(centres):
        z = centres[i]
        for key, expected in zip(LIMIT, profile(z, speed)):
            if not math.isclose(inlet[key][i], expected, rel_tol=1e-8):
                raise ValueError(f"{key} inlet differs from analytic profile at {z}")
        for j in COLUMNS:
            rows.append([step,j,i,*(data[name][i*NX+j] for name in LIMIT)])
    return rows, abs(qin-qout)/qin


def score(rows, refined=False):
    centres = heights(refined)
    grid = levels(centres)
    speed = reference()
    samples = {}
    for step, j, i, *values in rows:
        key = (step,j,i)
        if key in samples or len(values)!=3 or not all(map(math.isfinite, values)):
            raise ValueError("Duplicate or corrupt profile")
        samples[key] = values
    steps = sorted({t for t, _, _ in samples})
    if not steps or set(samples) != {(t,j,i) for t in steps for j in COLUMNS for i in grid}:
        raise ValueError("Incomplete sampling grid")
    report = {}
    for step in steps:
        metrics = {}
        for m, name in enumerate(LIMIT):
            peak = max((100*abs(samples[step,j,i][m]/profile(centres[i],speed)[m]-1), j, i)
                       for j in COLUMNS for i in grid)
            error, j, i = peak
            metrics[name] = dict(max_pct=round(error,5), x_m=round(X0+(j+.5)*DX,5),
                                 z_m=round(centres[i],5), passed=error<=LIMIT[name])
        report[str(step)] = metrics
    return report


def read(path):
    with path.open() as stream:
        return [[int(t),int(j),int(i),*map(float,vals)] for t,j,i,*vals in csv.reader(stream)]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--steps", type=int, nargs="+", default=[200,400])
    parser.add_argument("--refined", action="store_true")
    args = parser.parse_args()
    args.out.mkdir(exist_ok=True, parents=True)
    records, imbalance = [], {}
    for step in args.steps:
        batch, imbalance[step] = extract(args.case, step, args.refined)
        records.extend(batch)
    report = score(records, args.refined)
    with (args.out/"profiles.csv").open("w", newline="") as stream:
        csv.writer(stream, lineterminator="\n").writerows(records)
    stats = json.loads((args.case/"timing.json").read_text())
    stats.update(refined=args.refined, cells=NX*len(heights(args.refined)), relative_flux_imbalance=imbalance, drift=report)
    (args.out/"summary.json").write_text(json.dumps(stats, indent=2)+"\n")
    print(report)
