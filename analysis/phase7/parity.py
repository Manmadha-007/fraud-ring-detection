"""Compare frozen temporal outputs, all wallet accounts and immutable replay content."""

import json
import shutil
import statistics
import tempfile
import time
from pathlib import Path

import numpy as np

from ring_review.adapter import load
from ring_review.demo import scenario
from ring_review.model import GraphSAGEProvider
from ring_review.scenarios.records import Snapshot


def check(ok, why):
    if not ok:
        raise ValueError(why)


def main():
    root = Path("models/graphsage")
    start = time.perf_counter()
    m = GraphSAGEProvider(root, load)
    out = dict(cold=time.perf_counter() - start, digest=m.info.artifact_digest, worlds={})
    for i in (37, 38, 39):
        d = json.loads(Path(f"data/phase5/{i}.json").read_bytes())
        s = Snapshot.model_validate_json(
            Path(f"data/relay-v3-refined/observed/validation/world-0{i}.json").read_bytes()
        )
        scores = m.predict(s)
        expected = d["individual"]["recent"]
        actual = [scores[a] for a, v in zip(d["accounts"], d["active"], strict=True) if v]
        err = float(np.max(abs(np.array(actual) - expected)))
        check(err < 1e-6 and len(scores) == len(s.accounts), "parity")
        out["worlds"][i] = dict(max_error=err, accounts=len(scores), active=len(actual))
    raw = scenario("relay")
    other = GraphSAGEProvider(root, load)
    check(m.predict(raw) == other.predict(raw), "reload")
    check(len(m.predict(scenario("empty"))) == 6, "isolated")
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / "model"
        shutil.copytree(root, p)
        (p / "fold-0.npz").write_bytes(b"bad")
        try:
            load(p)
        except ValueError:
            pass
        else:
            raise ValueError("corruption")
    timings = []
    for _ in range(30):
        t = time.perf_counter()
        m.predict(raw)
        timings.append(1000 * (time.perf_counter() - t))
    out["ms"] = timings
    print(out["worlds"], statistics.median(timings))
    Path("reports/phase7/parity.json").write_text(json.dumps(out))


if __name__ == "__main__":
    main()
