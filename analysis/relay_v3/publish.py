"""Execute the tracked notebooks and render a standalone version of the reviewed Markdown."""

import asyncio
import base64
import os
import re
import sys

import nbformat
from markdown_it import MarkdownIt
from nbclient import NotebookClient

from analysis.relay_v2.report import STYLE
from scripts.pack import REPO

OUT = REPO / "reports/eda-v3"


def run(execute):
    figures = {}
    count = 0
    for path in sorted(OUT.glob("*.ipynb")):
        book = nbformat.read(path, as_version=4)
        if execute:
            NotebookClient(
                book,
                kernel_name="python3",
                record_timing=False,
                timeout=150,
                resources={"metadata": {"path": str(OUT)}},
            ).execute()
        nbformat.validate(book)
        for i, cell in enumerate((x for x in book.cells if x.cell_type == "code"), 1):
            if cell.execution_count != i or not cell.outputs:
                raise ValueError(path)
            count += 1
            for o in cell.outputs:
                if o.output_type == "error" or o.get("name") == "stderr":
                    raise ValueError(o)
                if "image/png" in o.get("data", {}):
                    name = cell.metadata.figure + ".png"
                    png = o.data["image/png"]
                    if execute:
                        (OUT / name).write_bytes(base64.b64decode(png))
                    if (OUT / name).read_bytes() != base64.b64decode(png):
                        raise ValueError(name)
                    figures[name] = png
        if execute:
            nbformat.write(book, path)
        print(path.name, "validated", flush=True)
    print(count, "code cells", len(figures), "figures")
    if not execute:
        md = (OUT / "README.md").read_text(encoding="utf8")
        html = MarkdownIt("commonmark", {"html": False}).enable("table").render(md)
        for key, png in figures.items():
            if f'src="{key}"' not in html:
                raise ValueError("Missing figure " + key)
            html = html.replace(f'src="{key}"', f'src="data:image/png;base64,{png}"')
        for link in re.findall('href="([^"]+)"', html):
            if not link.startswith(("https://", "#")) and not (OUT / link).exists():
                raise ValueError(link)
        html = html.replace("<table>", "<div><table>").replace("</table>", "</table></div>")
        doc = f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Relay-v3 | Comparative EDA</title><style>{STYLE}</style>
<body><header>Financial fraud ring detection · Research / 03</header>
<main>{html}</main></body></html>"""
        (OUT / "index.html").write_text(doc, encoding="utf8", newline="\n")


if __name__ == "__main__":
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    for k in ("IPYTHONDIR", "MPLCONFIGDIR", "JUPYTER_RUNTIME_DIR"):
        os.environ[k] = str(REPO / ".cache" / k.lower())
    run("--execute" in sys.argv)
