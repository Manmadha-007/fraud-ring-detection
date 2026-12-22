"""Validate notebook output and render the reviewed release report offline."""

import base64
import json
import re
from pathlib import Path

import nbformat
import numpy as np
from markdown_it import MarkdownIt

OUT = Path(__file__).resolve().parents[2] / "reports/eda-v2"
STYLE = """
*{box-sizing:border-box}
body{margin:0 auto;max-width:1080px;color:#163346;background:#fff;
font:17px/1.65 system-ui,sans-serif;padding:3rem 4% 6rem}
header{color:#00746c;text-transform:uppercase;letter-spacing:.16em;font-size:.8rem;
font-weight:bold;border-bottom:3px solid;padding-bottom:1em}
h1{font-size:clamp(2.1rem,5vw,3.6rem);letter-spacing:-.04em;line-height:1.1}
h2{border-top:1px solid #c9d6da;margin-top:2em;padding-top:1.4em;line-height:1.2}
a{color:#006c65;text-underline-offset:.17em}p,li{max-width:88ch}
img{display:block;max-width:100%;margin:2em auto}
p:has(img){max-width:none}
div{overflow:auto}table{border-collapse:collapse;width:100%;font-size:.88rem}
th,td{padding:.65em .8em;text-align:left;border-bottom:1px solid #dce7e6}
th{color:white;background:#174457}tr:nth-child(even){background:#f3f8f8}
blockquote{margin:1em 0;padding:1em 1.4em;border-left:4px solid #00776f;background:#e9f6f4}
code{overflow-wrap:anywhere;font-size:.9em}
@media print{h2,h3{break-after:avoid}img,tr{break-inside:avoid}body{font-size:10pt}}
"""


def structural_comparison(data):
    """Check distance to each IBM reference separately, before interpreting labels."""

    def metrics(g):
        return [
            g["repeat_nonloop"] / (g["edges"] - g["loops"]),
            g["top1pct_incidence"],
            g["degree"]["median"],
            g["largest_weak"] / g["nodes"],
        ]

    for name, entry in data["ibm"].items():
        ref = np.array(metrics(entry["graph"]))
        initial = np.median([metrics(w["graph"]) for w in data["v2"]["worlds"]], axis=0)
        revised = np.array([metrics(w["graph"]) for w in data["revised"]["worlds"]])
        closer = (abs(revised - ref) < abs(initial - ref)).sum(axis=0)
        print(name, "closer on repeats, concentration, degree, weak component", closer)
        if not np.all(closer == 48):
            raise ValueError("Review the release-specific IBM comparison in README.md")


def run():
    data = json.loads((OUT / "summary.json").read_bytes())
    if data["ibm"] != json.loads((OUT / "ibm.json").read_bytes()):
        raise ValueError("IBM references changed")
    structural_comparison(data)
    images = {}
    count = 0
    books = sorted(OUT.glob("*.ipynb"))
    for path in books:
        book = nbformat.read(path, as_version=4)
        nbformat.validate(book)
        for i, c in enumerate([c for c in book.cells if c.cell_type == "code"], 1):
            if c.execution_count != i or not c.outputs:
                raise ValueError("Incomplete execution")
            count += 1
            for o in c.outputs:
                if o.output_type == "error" or o.get("name") == "stderr":
                    raise ValueError(o)
                if "image/png" in o.get("data", {}):
                    key = c.metadata.figure + ".png"
                    png = o.data["image/png"]
                    if base64.b64decode(png) != (OUT / key).read_bytes():
                        raise ValueError("Chart mismatch")
                    images[key] = png
    if len(books) != 3 or len(images) != 13:
        raise ValueError("Incomplete notebooks or figures")
    for k in ["v1", "v2", "revised"]:
        r = data[k]
        t = r["totals"]
        if t["active"] != sum(c["n"] for c in r["cohorts"].values()):
            raise ValueError("Cohort mismatch")
        if k != "v1" and t["opening_paise"] - t["exited_paise"] != t["closing_paise"]:
            raise ValueError("Ledger mismatch")
    md = (OUT / "README.md").read_text(encoding="utf8")
    # This is a reviewed narrative. Never render fresh worlds with stale conclusions.
    for split, row in data["revised"]["inventory"].items():
        labels = {
            "train": "Training",
            "validation": "Validation",
            "test": "Test",
            "shift": "Observation shift",
        }
        fields = ["worlds", "accounts", "payments", "associations", "episodes", "core_accounts"]
        expected = " | ".join([labels[split], *(f"{row[k]:,}" for k in fields)])
        if expected not in md:
            raise ValueError("Review the Markdown inventory for the new release")
    for k in ("v2", "revised"):
        t = data[k]["totals"]
        if f"{t['full_reach3']}/{t['episodes']}" not in md:
            raise ValueError("Review the narrative against current search results")
    html = MarkdownIt("commonmark", {"html": False}).enable("table").render(md)
    for key, png in images.items():
        if f'src="{key}"' not in html:
            raise ValueError("Missing report figure " + key)
        html = html.replace(f'src="{key}"', f'src="data:image/png;base64,{png}"')
    for link in re.findall('href="([^"]+)"', html):
        if not link.startswith(("https://", "#")) and not (OUT / link).exists():
            raise ValueError("Missing link " + link)
    html = html.replace("<table>", "<div><table>").replace("</table>", "</table></div>")
    doc = f"""<!doctype html>
<html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Relay-v2 | Synthetic network audit</title><style>{STYLE}</style>
<body><header>Financial fraud ring detection · Research / 02</header>
<main>{html}</main></body></html>"""
    (OUT / "index.html").write_text(doc, encoding="utf8", newline="\n")
    print(len(books), "notebooks,", count, "executed cells,", len(images), "embedded figures")


if __name__ == "__main__":
    run()
