"""Build one offline report with embedded scientific figures and expandable data tables."""

import base64
import json
from html import escape

from common import OUT, ROOT
from markdown_it import MarkdownIt


def load(name):
    return json.loads((OUT / (name + ".json")).read_bytes())


def table(name, columns, rows):
    headings = "".join("<th>" + escape(str(h)) + "</th>" for h in columns)
    body = "".join(
        "<tr>" + "".join("<td>" + escape(str(v)) + "</td>" for v in row) + "</tr>"
        for row in rows
    )
    return (
        f"<details><summary>{escape(name)}</summary><table><thead><tr>{headings}</tr></thead>"
        f"<tbody>{body}</tbody></table></details>"
    )


def appendix():
    ibm = [load(f"{k}-Small") for k in ("HI", "LI")]
    sections = []
    for r in ibm:
        title = r["source"]
        sections.append(
            table(
                title + " · amounts by payment currency",
                [
                    "Currency",
                    "Events",
                    "Paid p50",
                    "Paid p95",
                    "Paid p99",
                    "Positive",
                    "Positive p50",
                ],
                [
                    (
                        k,
                        f"{v['paid']['n']:,}",
                        *[f"{v['paid'][x]:,.2f}" for x in ("median", "p95", "p99")],
                        v["positive_paid"]["n"],
                        f"{v['positive_paid']['median']:,.2f}"
                        if v["positive_paid"]["n"]
                        else "—",
                    )
                    for k, v in r["currencies"].items()
                ],
            )
        )
        sections.append(
            table(
                title + " · payment formats",
                ["Format", "Records", "Positive", "Positive share"],
                [(k, f"{n:,}", f"{p:,}", f"{p / n:.4%}") for k, (n, p) in r["formats"].items()],
            )
        )
    sections.append(
        table(
            "Laundering attempt blocks by category",
            ["Pattern", "HI blocks", "HI median rows", "LI blocks", "LI median rows"],
            [
                (key, *[r["patterns"][key][v] for r in ibm for v in ("n", "median")])
                for key in sorted(ibm[0]["patterns"])
            ],
        )
    )
    sections.append(
        table(
            "All INR populations · observations only",
            [
                "View",
                "Split",
                "Active 24h",
                "Exits 24h",
                "Transfers 24h",
                "Largest weak 24h",
                "Median INR 24h",
                "Payments 8d",
            ],
            [
                (
                    r["world"],
                    r["split"],
                    r["day"]["active"],
                    r["day"]["exits"],
                    r["day"]["transfers"],
                    r["day"]["graph"]["largest_weak"],
                    f"{r['day']['inr']['median']:,.2f}",
                    r["payments"],
                )
                for r in load("worlds")
            ],
        )
    )
    sections.append(
        table(
            "Active account cohorts · training only, overlapping groups",
            [
                "Group",
                "Accounts",
                "Shared device",
                "Shared beneficiary",
                "Fast forwarding",
                "Prior outgoing link",
            ],
            [
                (
                    group.replace("_", " "),
                    v["count"],
                    *[
                        f"{v[key] / v['count']:.1%}"
                        for key in ("shared_device", "shared_beneficiary", "fast", "repeat_out")
                    ],
                )
                for group, v in load("training")["signals"].items()
            ],
        )
    )
    return "".join(sections)


def render():
    md = MarkdownIt("commonmark", {"html": False}).enable("table")
    content = md.render((OUT / "README.md").read_text(encoding="utf-8"))
    for name in ("cohorts", "ibm-days", "topology"):
        encoded = base64.b64encode((OUT / (name + ".png")).read_bytes()).decode()
        content = content.replace(f'src="{name}.png"', f'src="data:image/png;base64,{encoded}"')
    content = content.replace("<h2>", "</section><section><h2>")
    content = (
        "<section>"
        + content
        + "</section><section><h2>Appendix · Explore the counts</h2>"
        + appendix()
        + "</section>"
    )
    content = content.replace("<table>", '<div class="scroll" tabindex="0"><table>').replace(
        "</table>", "</table></div>"
    )
    header = (
        """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Training readiness · Fraud ring detection</title>
<style>
"""
        + (ROOT / "analysis/eda/report.css").read_text(encoding="utf-8")
        + """
</style>
<main><header>
<span>Ring review / exploratory analysis</span>
<span>22 Dec 2026 · synthetic data</span></header>"""
    )
    (OUT / "index.html").write_text(
        header
        + content
        + "<footer>IBM AML v8 Small · IBM AMLSim 7338a4b · Relay v1 · Local analysis only"
        + "</footer></main></html>",
        encoding="utf-8",
        newline="\n",
    )


if __name__ == "__main__":
    render()
