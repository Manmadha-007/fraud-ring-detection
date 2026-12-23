"""Start the offline demo on IPv4 loopback only."""

import os
from pathlib import Path

import uvicorn

if __name__ == "__main__":
    # Use the installed export for the local walkthrough. Never silently downgrade
    # an explicitly configured or partially installed model to mock predictions.
    if "RING_MODEL" not in os.environ and (
        "RING_BUNDLE" in os.environ or Path("models/graphsage").exists()
    ):
        os.environ["RING_MODEL"] = "graphsage"
    if os.getenv("RING_MODEL") == "graphsage":
        os.environ.setdefault("RING_DB", ".local/phase7-graphsage.sqlite3")
    if not os.getenv("RING_TUNNEL_ORIGIN"):
        os.environ.setdefault("RING_DEVICE_CHECK", "1")
    uvicorn.run(
        "ring_review.app:app",
        host="127.0.0.1",
        port=8000,
        access_log=False,
        proxy_headers=False,
    )
