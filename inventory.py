"""Audit evaluation data coverage without ranking models or filling missing values."""
import csv
import hashlib
import io
import json
import math
from collections import Counter
import unicodedata

from audit import ROOT

SCHEMAS = {
    "AF_caseC.csv": "z(m),U(m/s),u_rms(m/s)",
    "RS_caseC.csv": "No.,WD(deg.),CB,x(m),y(m),z(m),Vs(m/s)",
    "AF_caseD.csv": "z[m],U[m/s],k[m2/s2]",
    "RS-S_caseD.csv": "No.,x[m],y[m],z[m],U[m/s],V[m/s],W[m/s],Vs[m/s],u_rms[m/s],v_rms[m/s],w_rms[m/s],k[m2/s2]",
    "RS-T_caseD.csv": "No.,WD(deg),x[m],y[m],z[m],Vs[m/s]",
}


def rows(name):
    case = name.split("case")[1][0]
    meta = json.loads((ROOT / "data/manifest.json").read_text())[case]
    raw = (ROOT / "data" / case / name).read_bytes()
    if hashlib.md5(raw, usedforsecurity=False).hexdigest() != meta["md5"][name]:
        raise ValueError(f"{name} checksum mismatch")
    reader = csv.reader(io.StringIO(raw.decode("utf-8-sig")))
    header = next(reader)
    if unicodedata.normalize("NFKC", ",".join(header)).replace(" ", "") != SCHEMAS[name]:
        raise ValueError(f"{name} schema mismatch")
    for row in reader:
        if len(row) != len(header):
            raise ValueError("Truncated record")
        values = []
        for field, cell in zip(header, row):
            if field == "CB":
                if cell not in ("0D", "1D", "2D"):
                    raise ValueError("Unknown building height")
                values.append(cell)
                continue
            v = float(cell)
            if not math.isfinite(v):
                raise ValueError("Nonfinite observation")
            values.append(None if case == "D" and v == -999.9 else v)
        yield tuple(values)


def summarize():
    levels = {}
    for case in "CD":
        af = list(rows(f"AF_case{case}.csv"))
        heights = [r[0] for r in af]
        if any(v is None or v < 0 for row in af for v in row) or heights != sorted(set(heights)):
            raise ValueError("Invalid approach data")
        levels[case] = len(af)
    counts, ids, positions = Counter(), set(), {}
    for name in ("RS_caseC.csv", "RS-S_caseD.csv", "RS-T_caseD.csv"):
        for row in rows(name):
            point = row[0]
            if name == "RS_caseC.csv":
                key, xyz, obs = f"C/{row[2]}/{row[1]:g}", row[3:6], row[6:]
            elif name == "RS-S_caseD.csv":
                key, xyz, obs = "D/hotwire/0", row[1:4], row[4:]
            else:
                key, xyz, obs = f"D/thermistor/{row[1]:g}", row[2:5], row[5:]
            if not point.is_integer() or (key, point) in ids or None in xyz:
                raise ValueError(f"Bad measurement ID or coordinate {key}, {point}")
            ids.add((key, point))
            if positions.setdefault((key[0], point), xyz) != xyz:
                raise ValueError(f"Point moved {key}, {point}")
            if any(x is None for x in obs) and not all(x is None for x in obs):
                raise ValueError("Partially missing record requires a per-field mask")
            counts[key, "rows"] += 1
            counts[key, "valid"] += int(obs[0] is not None)
    groups = {g: {"valid": counts[g,"valid"], "missing": counts[g,"rows"]-counts[g,"valid"]}
              for g in sorted({k for k, _ in counts})}
    return {"approach_heights": levels, "coverage_by_case_series_degrees": groups}


if __name__ == "__main__":
    print(json.dumps(summarize(), indent=2))
