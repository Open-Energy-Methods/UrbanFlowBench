"""Generate the v0.2 profile figure and comparison data without plotting packages."""

import csv

from transport import ARCHIVE, MEASURED, SPEC, centre, read

COLORS = {"equilibrium": "#b44b12", "measured": "#007979"}


def profiles(folder):
    samples = {name: read(folder / name)[0] for name in SPEC["cases"]}
    return [
        (z, u, k, *(centre(rows, z, j) for rows in samples.values() for j in (0, 1)))
        for z, u, k in MEASURED
    ]


def figure(table):
    lines = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="552" viewBox="0 0 1000 552">',
        "<title>Approach profiles at the intended building centre, empty domain</title>",
        '<rect width="100%" height="100%" fill="#fafbfc"/>',
        '<g fill="#173348" font-family="DejaVu Sans,sans-serif" font-size="15">',
    ]

    def label(x, y, content, size=15, anchor="start"):
        lines.append(
            f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}">{content}</text>'
        )

    label(32, 38, "Approach flow at the future building location", 25)
    label(32, 66, "Case A   /   x = 0, y = 0   /   No building   /   1,600 iterations")
    lines.append('<circle cx="41" cy="99" r="4" fill="#173348"/>')
    label(54, 104, "Tunnel data")
    for x, name, desc in (
        (210, "equilibrium", "Equilibrium inlet"),
        (440, "measured", "Measured U and k at inlet"),
    ):
        lines.append(f'<path d="M{x} 99h32" stroke="{COLORS[name]}" stroke-width="3"/>')
        label(x + 42, 104, desc)

    def y(z):
        return 458 - z * 1000

    for j, left, lo, hi, title in [
        (0, 80, 2.5, 5.5, "Streamwise velocity U (m/s)"),
        (1, 565, 0.1, 0.8, "Turbulent kinetic energy k (m²/s²)"),
    ]:

        def x(v, left=left, lo=lo, hi=hi):
            return left + 390 * (v - lo) / (hi - lo)

        label(left, 139, title, 17)
        for mm in range(0, 301, 50):
            py = y(mm / 1000)
            lines.append(f'<path d="M{left} {py}h390" stroke="#d3dde6"/>')
            label(left - 12, py + 5, mm, 13, "end")
        for tick in range(round(lo * 10), round(hi * 10) + 1, 5 if j == 0 else 1):
            label(round(x(tick / 10), 2), 482, f"{tick / 10:.1f}", 13, "middle")
        for start, color in [(3, COLORS["equilibrium"]), (5, COLORS["measured"])]:
            pts = " ".join(f"{x(row[start + j]):.2f},{y(row[0]):.2f}" for row in table)
            lines.append(
                f'<polyline points="{pts}" stroke="{color}" stroke-width="3" fill="none"/>'
            )
        for row in table:
            lines.append(
                f'<circle cx="{x(row[1 + j]):.2f}" cy="{y(row[0]):.2f}" r="4" fill="#173348" stroke="white"/>'
            )
    label(
        32,
        518,
        "Vertical axes show height above the floor (mm). Lines join the 17 sampled heights.",
        14,
    )
    label(
        32,
        539,
        "The measured inlet reuses the tunnel observations. This tests reconstruction of the approach flow.",
        14,
    )
    return "\n".join(lines + ["</g></svg>", ""])


def render(folder):
    table = profiles(folder)
    with (folder / "plane.csv").open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(
            [
                "z_m",
                "tunnel_U",
                "tunnel_k",
                *(f"{n}_{f}" for n in SPEC["cases"] for f in ("U", "k")),
            ]
        )
        writer.writerows([[f"{v:.10g}" for v in row] for row in table])
    (folder / "plane.svg").write_text(figure(table))


if __name__ == "__main__":
    render(ARCHIVE)
