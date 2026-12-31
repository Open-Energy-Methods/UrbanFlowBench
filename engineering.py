"""One set of engineering findings, rendered for GitHub and print."""

from html import escape
from statistics import mean


def render_report(data, source):
    html = []
    md = []

    def heading(title):
        html.append(f"<h2>{escape(title)}</h2>")
        md.append("## " + title)

    def paragraph(text):
        html.append(f"<p>{escape(text)}</p>")
        md.append(text)

    def table(labels, records):
        html.append(
            '<div class="scroll"><table><thead><tr>'
            + "".join(f"<th>{escape(c)}</th>" for c in labels)
            + "</tr></thead><tbody>"
        )
        lines = ["| " + " | ".join(labels) + " |", "|---" * len(labels) + "|"]
        for row in records:
            lines.append("| " + " | ".join(row) + " |")
            html.append(
                "<tr>" + "".join(f"<td>{escape(v)}</td>" for v in row) + "</tr>"
            )
        html.append("</tbody></table></div>")
        md.append("\n".join(lines))

    def links(items):
        html.append(
            '<p class="refs">'
            + " · ".join(f'<a href="{source + p}">{escape(t)}</a>' for t, p in items)
            + "</p>"
        )
        md.append(" · ".join(f"[{t}]({source + p})" for t, p in items))

    def page(number, title):
        html.append(
            f'<section class="sheet"><div class="eyebrow">UrbanFlowBench &nbsp; / &nbsp; Engineering report &nbsp; · &nbsp; {number} of 2</div><h1>{escape(title)}</h1>'
        )
        md.append("# " + title)

    def summary(name):
        return data[f"results/{name}/summary.json"]

    iv = summary("interventions")
    u = summary("uncertainty")
    d = summary("district")
    cases = summary("array")["paired"]
    climate = summary("climate")
    page(1, "Shelter at the tower, faster wind nearby")
    p, q = (iv["pairs"][f"podium_{a}"] for a in u["case_d"]["angles_deg"])
    paragraph(
        f"The podium reduced mean speed at four frontage probes by {p['mean_reduction']:.1%} and {q['mean_reduction']:.1%}. At both angles it also produced the largest increase elsewhere. None of the three layouts met every criterion. These results support further testing only."
    )
    heading("01   Directional comparison")
    paragraph(
        "Eight steady OpenFOAM runs compare three hypothetical additions with matched baselines at two angles in AIJ Case D. Each run samples 66 locations at 5 mm model height, equivalent to 2 m full scale. All eight passed the numerical checks. The modified geometries have no tunnel measurements."
    )
    records = []
    for layout in ("canopy", "windbreak", "podium"):
        for angle in u["case_d"]["angles_deg"]:
            s = iv["pairs"][f"{layout}_{angle}"]
            records.append(
                [
                    layout.title(),
                    f"{angle}°",
                    f"{-s['mean_reduction']:+.1%}",
                    f"{s['largest_outside_change']:+.4f}",
                    str(len(s["excess_rise_ids"])),
                    str(len(s["new_hotspot_ids"])),
                    "Pass" if s["passed"] else "Fail",
                ]
            )
    table(
        [
            "Layout",
            "Wind",
            "Target mean Δ",
            "Max rise (m/s)",
            "Over limit",
            "New hotspots",
            "Screen",
        ],
        records,
    )
    spec = data["experiments/protocol_06.json"]
    paragraph(
        f"The mean at IDs 25, 31, 35 and 39 must fall at least {spec['min_target_reduction']:.0%} without increasing their peak. At the other 62 probes the rise must stay at or below {u['case_d']['outside_limit_m_s']:.4f} m/s and no new probe may reach {spec['hotspot_over_reference'] * spec['reference_m_s']:.5f} m/s from below. Both directions must pass. These are exploratory study limits."
    )
    heading("02   How sensitive is the ranking?")
    pair = u["case_d"]["pairwise"]["canopy_vs_windbreak"]
    gap = min(
        u["case_d"]["pairwise"][key]["min_delta_m_s"]
        for key in ["canopy_vs_podium", "windbreak_vs_podium"]
    )
    paragraph(
        f"Even after removing any one frontage probe, the podium retained a mean advantage of at least {gap:.3f} m/s over both alternatives. At 45° the canopy was {pair['full_delta_m_s'][1]:.3f} m/s faster than the windbreak. Omitting ID 25 made it {abs(pair['min_delta_m_s']):.3f} m/s slower. Keep the four-probe result and examine individual locations before changing the layout."
    )
    heading("03   What would resolve the trade-off?")
    paragraph(
        f"Measure the modified layouts at the frontage and around IDs {p['largest_change_id']} and {q['largest_change_id']}, where the podium produced its largest local rises. Check intermediate locations, refine the thin structures and repeat the comparison across more directions. The original inflow drift and sampling gaps remain unresolved."
    )
    links(
        [
            ("Matched samples", "results/interventions/changes.csv"),
            ("Study criteria", "docs/PROTOCOL_06.md"),
            ("Sensitivity analysis", "docs/RESULTS_08.md"),
        ]
    )
    html.append("</section>")
    page(2, "How far does the benchmark transfer?")
    heading("04   Isolated building · Case A")
    wake = [
        r
        for r in data["results/building/fine_measured_paired.csv"]
        if float(r["x"]) == 0.26 and float(r["y"]) == 0 and float(r["z"]) == 0.01
    ]
    paragraph(
        f"On the fine grid with the measured inlet, streamwise velocity 260 mm downstream of the building centre at 10 mm height was {float(wake[0]['U_building']):+.3f} m/s. The two tunnel readings averaged {mean(float(r['U_obs']) for r in wake):+.3f} m/s. The calculation retained reverse flow too far downstream. Standard k–ε had the lowest overall error among the three passing closures, while RNG k–ε led at the side and roof. SST failed numerical checks. No inlet qualified for prediction."
    )
    heading("05   Building array · Case C")
    paragraph(
        "Compare the change from an open centre at 120 locations per configuration, 20 mm above the floor. D is the 0.20 m neighbour height. Positive advantage means CFD gave a smaller mean absolute error (MAE) than assuming zero change. All table values except height, angle and status are in m/s."
    )
    records = []
    for key, s in cases.items():
        h, angle = key.split("_")
        c = u["case_c"][key]
        status = (
            "Failed numerics"
            if not c["passed"]
            else {"CFD": "CFD", "zero_change": "Zero change", None: "Depends on probe"}[
                c["strict_leader"]
            ]
        )
        records.append(
            [
                h,
                angle + "°",
                f"{s['change_mae']:.3f}",
                f"{s['zero_change_mae']:.3f}",
                f"{c['advantage_m_s']:+.3f}",
                status,
            ]
        )
    table(
        ["Centre", "Wind", "CFD MAE", "Zero MAE", "Advantage", "Lead after omissions"],
        records,
    )
    paragraph(
        "The two 2D wins at oblique angles survived every single-probe omission. In the 1D case at 22.5°, removing ID 59, 60 or 116 individually reversed the outcome. The 1D run at 0° failed the velocity stability check."
    )
    heading("06   District measurements and annual limits")
    errors = [s["mae"] for s in d["thermistor"].values()]
    paragraph(
        f"Across 66 readings per angle in Case D, mean absolute discrepancy ranged from {min(errors):.3f} to {max(errors):.3f} m/s. A thermistor measures mean scalar speed, while CFD supplies the magnitude of mean velocity. At 33 common points at 0° the two measured quantities differed by {u['case_d']['instrument_gaps_at_0']['thermistor_minus_M']['mean_m_s']:.3f} m/s on average. The 0° empty control failed its residual check."
    )
    paragraph(
        f"The two intervention directions leave {climate['coverage']['unresolved_hours']} of {climate['total_hours']:,} synthetic hours unresolved. All {u['case_d']['overlaps']} paired intervals overlap. No site climate, annual grade, safety assessment or construction recommendation is available."
    )
    links(
        [
            ("Case A", "docs/RESULTS_03.md"),
            ("Case C", "docs/RESULTS_04.md"),
            ("Case D", "docs/RESULTS_05.md"),
            ("Climate", "docs/RESULTS_07.md"),
            ("Data credits and CC BY 4.0", "data/README.md"),
        ]
    )
    paragraph(
        "Derived from AIJ wind-tunnel data by Ishihara, Hibi, Nonomura, Tominaga, Kikumoto and Okaze. Analysis and reporting used AI assistance. Independent review is pending."
    )
    html.append("</section>")
    return "\n".join(html), "\n\n".join(md) + "\n"
