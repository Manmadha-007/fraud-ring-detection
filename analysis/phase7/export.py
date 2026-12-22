"""Build an offline, allowlisted server archive or verify an approved private download."""

import io
import os
import sys
import zipfile
from hashlib import sha256
from pathlib import Path

import httpx

from ring_review import investigate as desk
from ring_review.adapter import FOLDS


def validate(data):
    if not 0 < len(data) <= 5000000:
        raise ValueError("Release size")
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        entries = z.infolist()
        if len(entries) != 13 or sum(m.file_size for m in entries) > 8000000:
            raise ValueError("Release shape")
        registry = "data/phase6/registry.json"
        inventory = desk.check(z.read(registry), desk.PIN)
        hashes = {registry: desk.PIN}
        for i, h in inventory["worlds"].items():
            hashes[f"data/phase6/{i}.json"] = h["digest"]
            hashes[f"data/phase6/{i}.metrics"] = h["evaluation"]
        for j, h in enumerate(FOLDS):
            hashes[f"models/graphsage/fold-{j}.npz"] = h
        if set(z.namelist()) != set(hashes):
            raise ValueError("Unexpected archive member")
        result = {}
        for name, h in hashes.items():
            v = z.read(name)
            if sha256(v).hexdigest() != h:
                raise ValueError("Artifact mismatch")
            result[name] = v
        return result


def install(data, root):
    files = validate(data)
    for name, raw in files.items():
        path = root / name
        if not path.resolve().is_relative_to(root.resolve()):
            raise ValueError("Invalid destination")
        if path.exists() and path.read_bytes() != raw:
            raise ValueError("Existing release differs")
    for name, raw in files.items():
        path = root / name
        path.parent.mkdir(exist_ok=True, parents=True)
        if not path.exists():
            with path.open("xb") as f:
                f.write(raw)


def build():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.write("data/phase6/registry.json")
        for i in [37, 38, 39]:
            for ext in ["json", "metrics"]:
                z.write(f"data/phase6/{i}.{ext}")
        for j in range(6):
            z.write(f"models/graphsage/fold-{j}.npz")
    data = buf.getvalue()
    validate(data)
    target = Path(".local") / (sha256(data).hexdigest() + ".zip")
    target.parent.mkdir(exist_ok=True)
    if not target.exists():
        target.write_bytes(data)
    return data


def remote():
    base = os.environ["SUPABASE_URL"]
    url = os.environ["RING_RELEASE_URL"]
    if not base.startswith("https://") or not url.startswith(base + "/storage/v1/object/sign/"):
        raise ValueError("Private Supabase release URL required")
    try:
        buf = bytearray()
        with httpx.stream("GET", url, timeout=40, follow_redirects=False) as r:
            r.raise_for_status()
            for chunk in r.iter_bytes():
                buf.extend(chunk)
                if len(buf) > 5000000:
                    raise ValueError("Oversize")
    except httpx.HTTPError:
        raise RuntimeError("Private release unavailable") from None
    install(bytes(buf), Path.cwd())


if __name__ == "__main__":
    if sys.argv[1] == "build":
        b = build()
        print("Local release", sha256(b).hexdigest(), len(b))
    elif sys.argv[1] == "install":
        remote()
    else:
        raise ValueError("Use build or install")
