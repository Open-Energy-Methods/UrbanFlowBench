"""Reproduce the offline analysis, failing if any released input or output changes."""

import subprocess
import sys

from check import ROOT, verify

SCRIPTS = [
    "compare",
    "transport",
    "transport_plot",
    "sensitivity_report",
    "sensitivity_plot",
    "building_report",
    "building_plot",
    "wake_report",
    "wake_plot",
    "diagnostics_report",
    "diagnostics_plot",
    "stress_report",
    "stress_plot",
    "balance_report",
    "balance_plot",
    "stations_report",
    "stations_plot",
    "development_report",
    "development_plot",
    "neutral_report",
    "neutral_plot",
    "array_report",
    "array_plot",
    "district_report",
    "district_plot",
    "intervention_report",
    "intervention_plot",
    "climate_report",
    "climate_plot",
    "uncertainty_report",
    "uncertainty_plot",
    "viewer",
]


def run(*args):
    print("Replaying", *args, flush=True)
    return subprocess.run(
        [sys.executable, *args], cwd=ROOT, check=True, stdout=subprocess.PIPE
    ).stdout


if __name__ == "__main__":
    verify()
    run("audit.py", "--check")
    for name, file in [("inventory", "coverage"), ("inflow", "inflow")]:
        result = run(name + ".py")
        if (
            result.replace(b"\r\n", b"\n")
            != (ROOT / "results" / (file + ".json")).read_bytes()
        ):
            raise ValueError(f"{name} result differs")
    for script in SCRIPTS:
        run(script + ".py")
    verify()
