"""Generate an outlet dissipation comparison from the two 2400-step runs."""
from audit import ROOT
from drift import COLUMNS, heights, profile, read, reference


def figure():
    speed = reference()
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="920" height="400" viewBox="0 0 920 400">',
           '<title>Near-floor dissipation drift after 2400 iterations</title>',
           '<rect width="100%" height="100%" fill="#f8fafc"/>',
           '<g font-family="DejaVu Sans, sans-serif" fill="#152e41" font-size="15">',
           '<text x="32" y="38" font-size="22">Dissipation drift near the floor</text>',
           '<text x="32" y="67">Outlet column, x = 1.63 m    /    2,400 iterations    /    First 100 mm</text>']
    def xy(h, drift):
        return 88+(h-10)*8.6, 310-drift*7.5

    for p in (-5,0,5,10,15,20,25):
        _, y = xy(10,p)
        color = "#b12330" if p==15 else "#c5d0da"
        svg.append(f'<path d="M88 {y}h774" stroke="{color}" stroke-dasharray="5 3"/>')
        svg.append(f'<text x="73" y="{y+5}" text-anchor="end">{p}%</text>')
    for h in range(10,101,10):
        x, _ = xy(h,0)
        svg.append(f'<text x="{x}" y="370" text-anchor="middle">{h}</text>')
    svg.append('<text x="475" y="392" text-anchor="middle">Height above ground (mm)</text>')
    svg.append('<text x="850" y="189" fill="#b12330" text-anchor="end">+15% pilot limit</text>')
    for name,color,label,start in [("extended","#aa500b","Uniform vertical spacing",88),
                                   ("refined","#007070","Finer near the floor",430)]:
        z = heights(name=="refined")
        series = []
        for t,j,i,_,_,eps in read(ROOT/"results"/name/"profiles.csv"):
            if t==2400 and j==COLUMNS[-1] and z[i]<=.1:
                error = 100*(eps/profile(z[i],speed)[2]-1)
                x,y = xy(z[i]*1000,error)
                if not 77 < y < 352:
                    raise ValueError("Adjust vertical axis limits")
                series.append(f"{x:.2f},{y:.2f}")
                svg.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="3" fill="{color}"/>')
        svg.append(f'<polyline points="{" ".join(series)}" stroke="{color}" stroke-width="2.5" fill="none"/>')
        svg.append(f'<path d="M{start} 95h32" stroke="{color}" stroke-width="4"/>')
        svg.append(f'<text x="{start+44}" y="100">{label}</text>')
    return "\n".join(svg+["</g></svg>",""])


if __name__ == "__main__":
    (ROOT/"results/drift.svg").write_text(figure())
