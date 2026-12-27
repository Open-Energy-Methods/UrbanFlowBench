"""Reproduce the AIJ Case A measurements audit with the Python standard library."""
import argparse
import csv
from collections import defaultdict
import hashlib
import io
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent
WIDTH, DEPTH, HEIGHT = 0.08, 0.08, 0.16  # metres, AIJ Case A
AF, RS = "AF_caseA.csv", "RS-caseA.csv"
TURB = ["u_rms(m/s)", "v_rms(m/s)", "w_rms(m/s)", "k(m2/s2)"]
HEADERS = {
    AF: ["z(m)", "U(m/s)", *TURB],
    RS: ["No.", "x(m)", "y(m)", "z(m)", "U(m/s)", "V(m/s)", "W(m/s)", *TURB],
}


def read_rows(raw, name, expected):
    # Zenodo supplies MD5 for file integrity. Preserve the BOM and line endings.
    if hashlib.md5(raw, usedforsecurity=False).hexdigest() != expected:
        raise ValueError(f"{name}: file differs from Zenodo v1")
    table = csv.reader(io.StringIO(raw.decode("utf-8-sig")))
    if next(table, None) != HEADERS[name]:
        raise ValueError(f"{name}: unexpected columns or units")
    rows = []
    for line, row in enumerate(table, 2):
        values = tuple(map(float, row))
        if len(values) != len(HEADERS[name]) or not all(map(math.isfinite, values)):
            raise ValueError(f"{name}:{line}: incomplete or nonfinite row")
        if min(values[-4:]) < 0:
            raise ValueError(f"{name}:{line}: negative RMS or k")
        rows.append(values)
    if not rows:
        raise ValueError(f"{name}: empty file")
    return rows


def load():
    pins = json.loads((ROOT / "data/manifest.json").read_text())["A"]["md5"]
    return tuple(read_rows((ROOT / "data/A" / name).read_bytes(), name, pins[name])
                 for name in (AF, RS))


def group_points(rows):
    groups = defaultdict(list)
    ids = set()
    for row in rows:
        number, x, y, z = row[:4]
        if number in ids or not number.is_integer():
            raise ValueError(f"Invalid or repeated measurement ID {number}")
        ids.add(number)
        if z < 0 or (abs(x) < WIDTH / 2 and abs(y) < DEPTH / 2 and z < HEIGHT):
            raise ValueError(f"Check building origin and location of point {number}")
        groups[x, y, z].append(row)
    return groups


def summarize(af, rs):
    if any(b[0] <= a[0] for a, b in zip(af, af[1:])):
        raise ValueError("Approach heights must increase strictly")
    speeds = dict(row[:2] for row in af)
    groups = group_points(rs)
    repeats = []
    for xyz, rows in sorted(groups.items()):
        if len(rows) > 1:
            span = [round(max(col) - min(col), 6) for col in zip(*(r[4:7] for r in rows))]
            repeats.append(dict(xyz_m=xyz, ids=[int(r[0]) for r in rows], range_UVW_m_s=span))
    errors = [abs(r[-1] - sum(v*v for v in r[-4:-1])/2) for r in af + rs]
    return dict(case="AIJ A", dimensions_WDH_m=[WIDTH, DEPTH, HEIGHT],
                approach_levels=len(af), U_at_H_m_s=speeds[HEIGHT],
                measurement_rows=len(rs), distinct_locations=len(groups),
                max_abs_k_roundoff_m2_s2=round(max(errors), 9), repeated_locations=repeats)


def plot(af, rs):
    """Plot individual sample locations. Average U at repeated coordinates for display only."""
    z = 0.01
    u0 = dict(r[:2] for r in af)[HEIGHT]
    pts = [(x, y, sum(r[4] for r in rows)/len(rows)/u0, len(rows))
           for (x, y, h), rows in group_points(rs).items() if h == z]
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="626" viewBox="0 0 1000 626">',
           '<title>AIJ Case A measured streamwise velocity at z = 10 mm</title>',
           '<rect width="100%" height="100%" fill="#fafbfc"/>',
           '<g font-family="DejaVu Sans, sans-serif" fill="#142d42">']
    def label(x, y, s, size=15, anchor="start"):
        svg.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}">{s}</text>')
    label(44, 37, "URBANFLOWBENCH     /     AIJ CASE A     /     WIND TUNNEL", 14)
    label(44, 78, "Near-ground streamwise flow", 30)
    label(44, 108, f"z = 10 mm     ·     {len(pts)} locations     ·     U divided by roof-height approach speed ({u0:g} m/s)")
    X = lambda x: round(260 + 2400*x)
    Y = lambda y: round(150 - 2400*y)
    for x in range(-60, 261, 40):
        a = X(x/1000)
        svg.append(f'<path d="M{a} 150V534" stroke="#dce4ea"/>')
        label(a, 560, x, 13, "middle")
    for y in range(0, -161, -40):
        b = Y(y/1000)
        svg.append(f'<path d="M88 {b}H919" stroke="#dce4ea"/>')
        label(76, b+5, y, 13, "end")
    label(45, 136, "y (mm)", 13)
    label(905, 560, "x (mm)", 13)
    svg.append('<rect x="164" y="150" width="192" height="96" fill="#d7dee5"/>')
    label(260, 186, "Building", 16, "middle")
    label(260, 210, "half plan", 13, "middle")
    colors = ["#c03e19", "#98afb8", "#168580", "#1a3e85"]
    for x, y, u, n in pts:
        color = colors[sum(u >= edge for edge in (0, 0.5, 0.75))]
        a, b = X(x), Y(y)
        if n > 1:
            svg.append(f'<circle cx="{a}" cy="{b}" r="12" fill="none" stroke="#142d42"/>')
        svg.append(f'<circle cx="{a}" cy="{b}" r="8" fill="{color}"><title>{u:.3f}</title></circle>')
    for x, color, name in zip([52, 200, 378, 550], colors, ["U &lt; 0", "0 to &lt;0.5", "0.5 to &lt;0.75", "0.75 or more"]):
        svg.append(f'<circle cx="{x}" cy="600" r="7" fill="{color}"/>')
        label(x+15, 605, name, 14)
    label(705, 605, "Ring = two readings averaged", 14)
    return "\n".join(svg + ["</g></svg>", ""])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare with committed outputs")
    args = parser.parse_args()
    af, rs = load()
    summary = summarize(af, rs)
    outputs = {"audit.json": json.dumps(summary, indent=2) + "\n", "measurements.svg": plot(af, rs)}
    for name, value in outputs.items():
        path = ROOT / "docs" / name
        if args.check:
            if not path.exists() or path.read_bytes() != value.encode():
                raise SystemExit(f"{name} missing or stale")
        else:
            path.write_bytes(value.encode())
    print(outputs["audit.json"])


if __name__ == "__main__":
    main()
