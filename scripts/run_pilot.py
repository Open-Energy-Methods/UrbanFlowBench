"""Run an already generated, fresh pilot case under Linux."""
import json
from pathlib import Path
import sys
from tutorial import run

case = Path(sys.argv[1]).resolve()
if (case/"log.blockMesh").exists():
    raise SystemExit("Use a fresh case directory")
run(case, "blockMesh")
run(case, "checkMesh")
if "Mesh OK." not in (case/"log.checkMesh").read_text():
    raise SystemExit("Inspect log.checkMesh")
stats = run(case, "simpleFoam")
(case/"timing.json").write_text(json.dumps(stats, indent=2)+"\n")
print(stats)
