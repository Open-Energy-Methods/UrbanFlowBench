"""Run the OpenCFD v1912 pitzDaily tutorial in a new directory."""
import json
import os
from pathlib import Path
import re
import resource
import shutil
import subprocess
import sys
import time

def run(case, command):
    start = time.perf_counter()
    log = case / ("log." + command)
    with log.open("w") as stream:
        subprocess.run([command], cwd=case, stdout=stream, stderr=subprocess.STDOUT, check=True)
    stats = resource.getrusage(resource.RUSAGE_CHILDREN)
    return dict(seconds=round(time.perf_counter()-start, 3), peak_child_rss_KiB=stats.ru_maxrss)


def render(values):
    import math
    points = " ".join(f"{65+690*i/max(1,len(values)-1):.2f},{65-30*math.log10(max(v,1e-6)):.2f}"
                      for i, v in enumerate(values))
    lines = ['<svg xmlns="http://www.w3.org/2000/svg" width="800" height="310" viewBox="0 0 800 310">',
             '<rect width="100%" height="100%" fill="white"/>',
             '<g font-family="sans-serif" fill="#163751">',
             '<text x="20" y="30" font-size="18">OpenFOAM v1912 · pitzDaily · initial Ux residual</text>']
    for i in range(0,7,2):
        y = 65+30*i
        lines.append(f'<path d="M65 {y}H755" stroke="#d4dee8"/><text x="15" y="{y+4}">1e-{i}</text>')
    lines.append(f'<polyline points="{points}" fill="none" stroke="#01766a" stroke-width="2"/>')
    lines.append(f'<text x="65" y="280">1</text><text x="365" y="280">Iteration</text>'
                 f'<text x="755" y="280" text-anchor="end">{len(values)}</text></g></svg>')
    return "\n".join(lines)+"\n"


if __name__ == "__main__":
    case = Path(sys.argv[1]).resolve()
    src = Path(os.environ["FOAM_TUTORIALS"]) / "incompressible/simpleFoam/pitzDaily"
    shutil.copytree(src, case)
    # Omit the optional streamlines postprocessor on Debian v1912.
    control = case / "system/controlDict"
    control.write_text(control.read_text().replace("#includeFunc streamlines", ""))
    run(case, "blockMesh")
    stats = run(case, "simpleFoam")
    log = (case/"log.simpleFoam").read_text()
    residual = [float(x) for x in re.findall(r"Solving for Ux, Initial residual = ([^,]+)", log)]
    if not residual or "End" not in log:
        raise RuntimeError("Tutorial did not complete")
    stats.update(iterations=len(residual), first_Ux=residual[0], last_Ux=residual[-1],
                 cells=int(re.search(r"nCells:\s*(\d+)", (case/"log.blockMesh").read_text())[1]))
    (case/"tutorial.svg").write_text(render(residual))
    (case/"tutorial.json").write_text(json.dumps(stats, indent=2)+"\n")
    print(stats)
