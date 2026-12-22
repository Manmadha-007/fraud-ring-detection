"""Build portable, executed notebooks and extract their exact PNG outputs."""

import asyncio
import base64
import os
import sys
from pathlib import Path

import nbformat as nb
from nbclient import NotebookClient

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "reports/eda-v2"


def build(name):
    book = nb.read(OUT / (name + ".ipynb"), as_version=4)
    for cell in book.cells:
        if cell.cell_type == "code":
            cell.outputs = []
            cell.execution_count = None
    NotebookClient(
        book,
        timeout=120,
        kernel_name="python3",
        record_timing=False,
        resources={"metadata": {"path": str(OUT)}},
    ).execute()
    for cell in book.cells:
        if cell.cell_type != "code":
            continue
        chart = cell.metadata.get("figure")
        if not cell.execution_count or not cell.outputs:
            raise ValueError("Missing output")
        if chart:
            image = next(
                o.data["image/png"] for o in cell.outputs if "image/png" in o.get("data", {})
            )
            (OUT / (chart + ".png")).write_bytes(base64.b64decode(image))
    nb.validate(book)
    nb.write(book, OUT / (name + ".ipynb"))
    print("Executed", name, len(book.cells), flush=True)


if __name__ == "__main__":
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    for k in ("IPYTHONDIR", "MPLCONFIGDIR", "JUPYTER_RUNTIME_DIR"):
        os.environ[k] = str(ROOT / ".cache" / k.lower())
    build("00-ibm-first")
    build("01-population")
    build("02-shortcuts-and-paths")
