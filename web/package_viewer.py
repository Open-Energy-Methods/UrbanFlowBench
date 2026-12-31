"""Bundle the portable HTML and the reviewed print snapshot."""

from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

DOCS = Path(__file__).resolve().parents[1] / "docs"
FILES = ["UrbanFlowBench.html", "UrbanFlowBench-report.pdf"]


def bundle(folder=DOCS):
    with ZipFile(folder / "UrbanFlowBench-v0.9.zip", "w") as archive:
        for name in FILES:
            entry = ZipInfo(name)
            entry.external_attr = 0o100644 << 16
            archive.writestr(
                entry, (folder / name).read_bytes(), compress_type=ZIP_DEFLATED
            )


if __name__ == "__main__":
    bundle()
