"""Pure observed candidate extraction. One row per final proposal, including hub-only."""

import hashlib
from collections import Counter, defaultdict
from datetime import datetime

import numpy as np

from analysis.discovery.search import Edge, Proposal, consolidate, discover, maximal, observed
from analysis.phase3.common import require


def extract(snapshot):
    cut = datetime.fromisoformat(snapshot["cutoff"]).timestamp()
    raw, omissions = discover(observed(snapshot))
    merged = consolidate(raw)
    props = maximal(merged)
    ids = {a["id"]: i for i, a in enumerate(snapshot["accounts"])}
    prior = defaultdict(set)
    external = defaultdict(set)
    devices = defaultdict(set)
    refs = defaultdict(set)
    for row in snapshot["payments"]:
        a, b = row["sender"], row["receiver"]
        if not b:
            continue
        age = int((cut - datetime.fromisoformat(row["occurred_at"]).timestamp()) // 86400)
        if age > 0:
            prior[a, b].add(age)
        external[a].add(b)
        external[b].add(a)
    for row in snapshot["associations"]:
        target = devices if row["kind"] == "device" else refs
        target[row["account"]].add((row["provider"], row["reference"]))
    records = []
    for p in props:
        legs = [e for e in p.evidence if e.b]
        parties = {k for e in legs for k in (e.a, e.b)}
        send = Counter()
        recv = Counter()
        for e in legs:
            send[e.a] += e.value
            recv[e.b] += e.value
        lags = []
        ratios = []
        for e in p.evidence:
            previous = [r for r in legs if r.b == e.a and r.t < e.t]
            if previous:
                r = max(previous, key=lambda a: a.t)
                lags.append((e.t - r.t) / 60)
                ratios.append(min(e.value, r.value) / max(e.value, r.value))
        values = [e.value for e in legs]
        times = sorted(e.t for e in legs)
        recurrence = [len(prior[e.a, e.b]) for e in legs]
        n = len(parties)
        links = {(e.a, e.b) for e in legs}

        def shared(mapping, nodes=p.core):
            counts = Counter(k for a in nodes for k in mapping[a])
            return max(counts.values(), default=0) / len(nodes)

        cols = dict(
            structure_size=len(p.core),
            structure_context=len(p.context),
            structure_edges=len(legs),
            structure_density=len(links) / (n * (n - 1)),
            structure_paths=sum(e.b == p.hub for e in legs),
            structure_cycle=int(p.family == "cycle"),
            structure_external=len(set().union(*(external[a] for a in p.core)) - parties),
            structure_degree=np.mean([len(external[a]) for a in sorted(p.core)]),
            structure_exit=int(len(legs) != len(p.evidence)),
            temporal_span=(p.end - p.start) / 60,
            temporal_gap=np.median(np.diff(times)) / 60,
            temporal_lag=np.mean(lags) if lags else 0,
            temporal_fast=np.mean(np.array(lags) <= 15) if lags else 0,
            temporal_ties=1 - len(set(times)) / len(times),
            financial_mean=np.log1p(np.mean(values)),
            financial_cv=np.std(values) / np.mean(values),
            financial_in=max(recv.values()) / sum(values),
            financial_out=max(send.values()) / sum(values),
            financial_net=sum(recv[a] - send[a] for a in p.core) / sum(values),
            financial_balance=np.mean(ratios) if ratios else 0,
            history_reused=np.mean(np.array(recurrence) > 0),
            history_days=np.mean(recurrence),
            history_complete=min(recurrence),
            history_common=len(set.intersection(*(prior[k] for k in links))),
            links_device=shared(devices),
            links_beneficiary=shared(refs),
            links_seen=np.mean([bool(devices[a]) for a in p.core]),
            links_beneficiary_seen=np.mean([bool(refs[a]) for a in p.core]),
        )
        key = hashlib.sha256("|".join((p.family, p.hub, *p.trace)).encode()).hexdigest()
        records.append(
            dict(
                key=key,
                family=p.family,
                hub=p.hub,
                core=sorted(p.core),
                members=sorted(p.members),
                context=sorted(p.context),
                nodes=sorted(ids[a] for a in p.core),
                evidence=p.evidence,
                start=p.start,
                end=p.end,
                features=cols,
            )
        )
    require(len({r["key"] for r in records}) == len(records), "Ambiguous identity")
    return dict(
        cutoff=snapshot["cutoff"],
        raw=len(raw),
        merged=len(merged),
        omitted=omissions,
        records=records,
    )


def restore(row):
    return Proposal(
        row["family"],
        row["hub"],
        frozenset(row["core"]),
        frozenset(row["context"]),
        frozenset(row["members"]),
        tuple(Edge(*e) for e in row["evidence"]),
        row["start"],
        row["end"],
    )
