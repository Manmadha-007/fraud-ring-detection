"""Start the offline demo on IPv4 loopback only."""

import uvicorn

if __name__ == "__main__":
    uvicorn.run(
        "ring_review.app:app",
        host="127.0.0.1",
        port=8000,
        access_log=False,
        proxy_headers=False,
    )
