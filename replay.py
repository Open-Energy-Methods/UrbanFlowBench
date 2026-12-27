"""Reproduce the v0.2 measured reference on Linux in a fresh local directory."""

import argparse
import json
import os
import platform
from pathlib import Path

import experiment
import transport


def environment():
    """Record the environment visible to the solver, omitting host and user names."""
    cpu = next(
        (
            line.split(":", 1)[1].strip()
            for line in Path("/proc/cpuinfo").read_text().splitlines()
            if line.startswith("model name")
        ),
        platform.machine(),
    )
    return {
        "os": platform.freedesktop_os_release().get("PRETTY_NAME"),
        "kernel": platform.release(),
        "python": platform.python_version(),
        "cpu": cpu,
        "affinity_cpus": len(os.sched_getaffinity(0)),
        "visible_memory_MiB": os.sysconf("SC_PHYS_PAGES")
        * os.sysconf("SC_PAGE_SIZE")
        // 2**20,
    }


def compare(folder):
    samples, run = transport.read(folder)
    reference, old = transport.read(transport.ARCHIVE / "measured")
    score = transport.score("measured", samples, run)
    original = transport.score("measured", reference, old)
    differences = {}
    for i, field in enumerate(experiment.FIELDS):
        differences[field] = max(
            abs(samples[key][i + step] - reference[key][i + step])
            for key in reference
            for step in (0, 3)
        )
    return {
        "same_inputs": run["input_sha256"] == old["input_sha256"],
        "same_build": run["solver_build"] == old["solver_build"],
        "same_checks": score["checks"] == original["checks"],
        "max_absolute_sample_difference_SI": differences,
        "solver_build": run["solver_build"],
        "solver_seconds": run["seconds"],
        "score": score,
    }


def replay(root):
    host = environment()
    root.mkdir(parents=True, exist_ok=False)
    case = root / "measured"
    folder = root / "evidence"
    experiment.run(case, "measured")
    transport.extract(case, folder, "measured")
    result = {"environment": host, **compare(folder)}
    output = root / "replay.json"
    output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    print(output)
    if not all(result[key] for key in ("same_inputs", "same_build", "same_checks")):
        raise SystemExit("Reproduction differs from the reference. Review replay.json.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "directory",
        type=Path,
        help="new local directory for fields, logs and comparison",
    )
    replay(parser.parse_args().directory)
