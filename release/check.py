"""Verify a source checkout or unpacked v1.0.0 archive, including the AIJ inputs."""

import argparse
import hashlib
import json
import subprocess
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
NAME = "UrbanFlowBench-v1.0.0"
MANIFEST = "release/manifest.sha256"


def tracked():
    names = (
        subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT)
        .decode()
        .split("\0")
    )
    return sorted(set(names) - {MANIFEST, ""})


def manifest(root, names):
    return "".join(
        f"{hashlib.sha256((root / name).read_bytes()).hexdigest()}  {name}\n"
        for name in names
    )


def verify(root=ROOT):
    record = (root / MANIFEST).read_text()
    names = [line.split("  ", 1)[1] for line in record.splitlines()]
    if names != sorted(set(names)) or any(
        not (root / name).resolve().is_relative_to(root.resolve()) for name in names
    ):
        raise ValueError("Invalid manifest paths")
    if (root / ".git").exists() and root == ROOT and names != tracked():
        raise ValueError("Release manifest differs from Git index")
    if record != manifest(root, names):
        raise ValueError("Release contents differ from manifest")
    credits = json.loads((root / "data/manifest.json").read_text())
    count = 0
    for case, meta in credits.items():
        for path in (root / "data" / case).iterdir():
            if not path.is_file():
                raise ValueError(path)
            if (
                meta["license"] != "CC BY 4.0"
                or hashlib.md5(path.read_bytes(), usedforsecurity=False).hexdigest()
                != meta["md5"][path.name]
            ):
                raise ValueError(f"Dataset mismatch in {path}")
            count += 1
    if count != 8:
        raise ValueError("Expected seven CSVs and one STL")
    print(f"Verified {len(names)} files, including all {count} AIJ originals")
    return names


def package(out):
    names = verify()
    with ZipFile(out, "w") as archive:
        for name in sorted([*names, MANIFEST]):
            item = ZipInfo(f"{NAME}/{name}", date_time=(2026, 12, 31, 0, 0, 0))
            item.external_attr = 0o100644 << 16
            archive.writestr(
                item, (ROOT / name).read_bytes(), compress_type=ZIP_DEFLATED
            )


if __name__ == "__main__":
    options = argparse.ArgumentParser(description=__doc__)
    actions = options.add_mutually_exclusive_group()
    actions.add_argument(
        "--write",
        action="store_true",
        help="Re-index the staged release files from a clean working tree",
    )
    actions.add_argument(
        "--zip", type=Path, help="Verify then package outside the checkout"
    )
    args = options.parse_args()
    if args.write:
        (ROOT / MANIFEST).write_text(manifest(ROOT, tracked()))
    if args.zip:
        package(args.zip)
    else:
        verify()
