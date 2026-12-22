"""Execute aggregate notebooks or render the reviewed report."""

import asyncio
import base64
import os
import sys

from analysis.relay_v3 import publish
from scripts.pack import REPO


def main():
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    for k in ("IPYTHONDIR", "MPLCONFIGDIR", "JUPYTER_RUNTIME_DIR"):
        os.environ[k] = str(REPO / ".cache" / k.lower())
    publish.OUT = REPO / "reports/phase7"
    if "--settlement" in sys.argv:
        publish.OUT = publish.OUT / "settlement"
    if "--context" in sys.argv:
        publish.OUT = publish.OUT / "context"
    execute = "--execute" in sys.argv
    publish.run(execute)
    if not execute:
        path = publish.OUT / "index.html"
        html = path.read_text(encoding="utf8")
        html = html.replace("Research / 03", "Research / 11").replace(
            "Relay-v3 | Comparative EDA", "Relay-v3 | Phase 7"
        )
        for name in (
            "queue",
            "case-1440",
            "wallet",
            "investigation",
            "login",
            "evaluation",
            "case-320",
        ):
            image = base64.b64encode((publish.OUT / f"{name}.png").read_bytes()).decode()
            html = html.replace(f'src="{name}.png"', f'src="data:image/png;base64,{image}"')
        path.write_text(html, encoding="utf8", newline="\n")


if __name__ == "__main__":
    main()
