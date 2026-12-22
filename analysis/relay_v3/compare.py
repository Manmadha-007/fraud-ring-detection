"""IBM first, then original revised v2 aggregates and train-only v3 diagnostics."""

import gzip
import json
import sys
from collections import Counter, defaultdict

from analysis.relay_v2.benchmark import baseline
from analysis.relay_v2.compare import dist, graph, read, summarize, verify
from analysis.relay_v3.generate import END, HUBS, LEFT, D
from scripts.pack import DATA, REPO

OUT = REPO / "reports/eda-v3"
ROOT = DATA / "relay-v3"


def save(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(obj, default=lambda x: x.tolist(), allow_nan=False, indent=1) + "\n",
        encoding="utf8",
        newline="\n",
    )


def ibm():
    data = baseline()
    for name, row in data.items():
        values = []
        counts = Counter()
        hours = [0] * 24
        with gzip.open(DATA / "public-v1" / "observed" / name / "transfers.csv.gz", "rb") as f:
            next(f)
            for line in f:
                fields = line.rstrip().split(b",")
                stamp = fields[1]
                if b"2022/09/01" <= stamp[:10] <= b"2022/09/08":
                    hours[int(stamp[11:13])] += 1
                    counts[fields[10].decode()] += 1
                    if fields[9] == b"Rupee":
                        values.append(float(fields[8]))
        if sum(hours) != sum(row["counts"]):
            raise ValueError("IBM window mismatch")
        source = read(REPO / "reports/eda" / (name + ".json"))
        row.update(
            hours=hours,
            formats=counts,
            rupee=dist(values),
            below200=sum(v < 200 for v in values),
            tail=sum(source["daily_counts"][10:]),
            tail_positive=sum(source["daily_positive"][10:]),
            ach=source["formats"]["ACH"],
        )
    save(OUT / "ibm.json", data)


def details(root, meta):
    if meta["split"] != "train":
        raise ValueError("Training only")
    key = "train/" + meta["id"]
    ledger = json.loads(gzip.decompress((root / "history" / (key + ".json.gz")).read_bytes()))
    t = read(root / "truth" / (key + ".json"))
    ids = {a: i for i, a in enumerate(t["types"])}
    channel = Counter()
    ccy = Counter()
    days = [0] * 30
    s = Counter()
    known = set()
    u, v = [], []
    current = {}
    for time, k, a, b, _value, _, ch, currency in ledger:
        days[(time - 1) // D] += 1
        if b:
            u.append(ids[a])
            v.append(ids[b])
            if time <= END - D:
                known.add((a, b))
            else:
                s["prior29"] += (a, b) in known
                s["day_edges"] += 1
        if time > LEFT:
            channel[ch] += 1
            ccy[currency] += 1
        if time > END - D:
            current[k] = (time, a, b, ch)
    g = graph(len(ids), u, v)
    s.update(
        dict(
            funded=sum(x[2] for x in t["funding"]),
            credits=len(t["funding"]),
            declined=t["declined"],
            opening=sum(t["opening"].values()),
            closing=sum(t["closing"].values()),
            exits=sum(x[4] for x in ledger + t["withheld"] if not x[3]),
            lost=sum(x[5] is None for x in t["withheld"]),
            late=sum(x[5] is not None for x in t["withheld"]),
        )
    )
    if s["opening"] + s["funded"] - s["exits"] != s["closing"]:
        raise ValueError("Funding mismatch")
    families = defaultdict(Counter)
    for label in ["episodes", "controls"]:
        for e in t[label]:
            c = families[e["family"]]
            c[label] += 1
            c[label + "_visible"] += len(e["visible"]) == len(e["witnesses"])
            if label == "controls":
                continue
            s["commercial"] += sum(t["types"][a] in (*HUBS, "payroll") for a in e["core"])
            if not e["exit_id"]:
                c["no_exit"] += 1
            elif e["exit_id"] not in current:
                c["hidden_exit"] += 1
            elif len(e["visible"]) != len(e["witnesses"]):
                c["missing_leg"] += 1
            elif e["family"] == "relay":
                links = {current[w][1]: current[w][2] for w in e["witnesses"]}
                longest = 0
                for a in e["payers"]:
                    depth = 0
                    while a != e["collector"]:
                        a = links[a]
                        depth += 1
                    longest = max(longest, depth)
                c["depth" + str(longest)] += 1
            else:
                c["outside"] += 1
    # Test the effect of payment channel, without treating it as a feature.
    witness = {w for e in t["episodes"] for w in e["visible"]}
    for k, (_, _, _, ch) in current.items():
        s[("w_" if k in witness else "bg_") + ch] += 1
    return dict(
        band=meta["band"],
        days=days,
        families=families,
        ledger=s,
        channel=channel,
        currency=ccy,
        month_graph=g,
    )


def run():
    ref = read(OUT / "ibm.json")
    old = read(REPO / "reports/eda-v2/summary.json")
    if baseline() != old["ibm"] or any(
        ref[k]["graph"] != r["graph"] for k, r in old["ibm"].items()
    ):
        raise ValueError("Incompatible IBM reference")
    verify(DATA / "relay-v2-revision")
    v2 = old["revised"]
    v3, series = summarize("v3")
    del series
    rows = read(ROOT / "manifest.json")["worlds"]
    total = Counter()
    families = defaultdict(Counter)
    hours = Counter()
    currencies = Counter()
    for m in rows:
        v3["inventory"][m["split"]]["history"] += m["history"]
    for m, row in zip([w for w in rows if w["split"] == "train"], v3["worlds"], strict=True):
        detail = details(ROOT, m)
        row.update(detail)
        for k, c in detail["families"].items():
            families[k].update(c)
        total.update(detail["ledger"])
        hours.update(detail["channel"])
        currencies.update(detail["currency"])
        for k in [
            "declined",
            "missing",
            "late",
            "exited_paise",
            "opening_paise",
            "closing_paise",
        ]:
            row["counts"].pop(k, None)
            v3["totals"].pop(k, None)
        print("30-day check", m["id"], flush=True)
    if families["relay"]["depth2"] + families["relay"]["depth3"] != v3["totals"]["full_reach3"]:
        raise ValueError("Independent path coverage failed")
    v3.update(ledger=total, families=families, channel=hours, currency=currencies)
    for release in (v2, v3):
        release.pop("example", None)
        release.pop("types", None)
        release.pop("flow", None)
    save(OUT / "summary.json", dict(ibm=ref, v2=v2, v3=v3, bins=old["bins"]))


if __name__ == "__main__":
    if "ibm" in sys.argv:
        ibm()
    else:
        run()
