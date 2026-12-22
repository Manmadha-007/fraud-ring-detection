"""Observed payments only. Offline proposals, without rankings or allegations."""

import json
import sys
from collections import Counter, defaultdict
from datetime import datetime
from itertools import combinations
from typing import NamedTuple


class Edge(NamedTuple):
    t: float
    key: str
    a: str
    b: str | None
    value: int


class Proposal(NamedTuple):
    family: str
    hub: str
    core: frozenset
    context: frozenset
    members: frozenset
    evidence: tuple
    start: float
    end: float

    @property
    def trace(self):
        return tuple(e.key for e in self.evidence)


def observed(snapshot):
    cutoff = datetime.fromisoformat(snapshot["cutoff"]).timestamp()
    for p in snapshot["payments"]:
        t = datetime.fromisoformat(p["occurred_at"]).timestamp()
        if (
            cutoff - 86400 < t <= cutoff
            and p["status"] == "settled"
            and datetime.fromisoformat(p["available_at"]).timestamp() <= cutoff
        ):
            yield Edge(t, p["id"], p["sender"], p["receiver"], p["amount_paise"])


def jac(a, b):
    return len(a & b) / len(a | b)


def consolidate(rows):
    # Index by evidence. Disjoint witnesses can never satisfy the second bound.
    by_key = defaultdict(list)
    result = []
    for p in sorted(rows, key=lambda p: (-len(p.members), -len(p.evidence), p.trace, p.family)):
        keys = frozenset(p.trace)
        prior = {i for k in keys for i in by_key[k]}
        if any(
            p.family == q.family
            and p.start <= q.end
            and p.end >= q.start
            and jac(p.core, q.core) >= 0.8
            and jac(keys, frozenset(q.trace)) >= 0.5
            for q in (result[i] for i in prior)
        ):
            continue
        for k in keys:
            by_key[k].append(len(result))
        result.append(p)
    return result


def maximal(rows):
    """Suppress a strictly nested trace only when all its proposed roles survive."""
    by_key = defaultdict(list)
    result = []
    for p in sorted(rows, key=lambda p: (-len(p.evidence), p.trace, p.family)):
        if any(
            p.family == q.family
            and p.hub == q.hub
            and p.core <= q.core
            and p.members <= q.members
            and set(p.trace) < set(q.trace)
            for q in by_key[p.evidence[0].key]
        ):
            continue
        result.append(p)
        for key in p.trace:
            by_key[key].append(p)
    return result


def discover(edges, bounded=True):
    """Call once per currency and world. Audit unbounded mode on small worlds only."""
    incoming, outgoing, cash = defaultdict(list), defaultdict(list), defaultdict(list)
    rows = []
    counts = Counter()
    seen = set()
    for e in sorted(edges):
        if e.key in seen or e.value <= 0 or e.a == e.b:
            raise ValueError("Invalid or duplicate payment")
        seen.add(e.key)
        if e.b is None:
            cash[e.a].append(e)
        else:
            incoming[e.b].append(e)
            outgoing[e.a].append(e)

    def take(items, limit, label):
        if bounded and len(items) > limit:
            counts[label] += len(items) - limit
            return items[:limit]
        return items

    def emit(family, hub, legs, actors, passive, budget):
        ev = sorted(legs)
        stop = ev[-1].t
        ex = next(
            (
                e
                for e in cash.get(hub, ())
                if 0 < e.t - stop <= 7200 and 0.2 * budget <= e.value <= 1.15 * budget
            ),
            None,
        )
        if ex:
            ev.append(ex)
        core = set(actors)
        if family != "relay" or ex:
            core.add(hub)
        members = core | set(passive)
        context = {x for e in ev for x in (e.a, e.b) if x} - core
        rows.append(
            Proposal(
                family,
                hub,
                frozenset(core),
                frozenset(context),
                frozenset(members),
                tuple(ev),
                ev[0].t,
                ev[-1].t,
            )
        )

    def extend(path, used):
        first = path[0]
        if len(path) >= 2:
            yield path
        if len(path) == 4:
            return
        choices = [
            e
            for e in reversed(incoming.get(first.a, ()))
            if e.a not in used
            and 0 < first.t - e.t <= 7200
            and path[-1].t - e.t <= 14400
            and 0.3 * e.value <= first.value <= 1.1 * e.value
        ]
        for e in take(choices, 8, "predecessors"):
            yield from extend((e, *path), used | {e.a})

    def loop(hub, path, used):
        prev = path[-1]
        choices = [
            e
            for e in outgoing.get(prev.b, ())
            if 0 < e.t - prev.t <= 7200
            and e.t - path[0].t <= 14400
            and 0.3 * prev.value <= e.value <= 1.1 * prev.value
            and (e.b == hub or e.b not in used)
        ]
        for e in take(choices, 8, "successors"):
            if e.b == hub:
                if len(path) >= 2:
                    start = path[0]
                    funding = next(
                        (
                            x
                            for x in reversed(incoming[hub])
                            if x.a not in used
                            and 0 < start.t - x.t <= 7200
                            and 0.3 * x.value <= start.value <= 1.1 * x.value
                        ),
                        None,
                    )
                    emit(
                        "cycle",
                        hub,
                        ([funding] if funding else []) + [*path, e],
                        used,
                        (),
                        e.value,
                    )
            elif len(path) < 5:
                loop(hub, (*path, e), used | {e.b})

    for hub, ins in incoming.items():
        outs = outgoing.get(hub, ())
        ins = take(ins[::-1], 96, "inbound")[::-1]
        outs = take(outs[::-1], 96, "outbound")[::-1]
        if len(ins) >= 2:
            routes = []
            for e in ins:
                for path in extend((e,), {hub, e.a}):
                    routes.append((path, {x.a for x in path}))
            # Prefer long complete routes over their suffixes. Keep disjoint payers too.
            routes.sort(key=lambda x: (-len(x[0]), x[0]))
            routes = take(routes, 32, "routes")
            for (p, a), (q, b) in combinations(routes, 2):
                if a & b or abs(p[0].t - q[0].t) > 3600:
                    continue
                group = [p, q]
                used = a | b
                low, high = sorted([p[0].t, q[0].t])
                for path, nodes in routes:
                    at = path[0].t
                    if nodes & used or max(high, at) - min(low, at) > 3600:
                        continue
                    group.append(path)
                    used |= nodes
                    low, high = min(low, at), max(high, at)
                    if len(group) == 6:
                        break
                emit(
                    "relay",
                    hub,
                    [e for path in group for e in path],
                    {e.a for path in group for e in path[1:]},
                    (),
                    sum(p[-1].value for p in group),
                )
        if not outs:
            continue
        for e in outs:
            if e.t < ins[-1].t:
                loop(hub, (e,), {hub, e.b})
        if len(outs) < 2:
            continue
        for start in ins:
            options = [
                e
                for e in outs
                if 0 < e.t - start.t <= 10800
                and e.b != start.a
                and 0.05 * start.value <= e.value <= 0.65 * start.value
            ]
            options = take(options, 12, "payouts")
            for i, first in enumerate(options[:-1]):
                group = [first]
                receivers = {first.b}
                left = start.value - first.value
                for e in options[i + 1 :]:
                    if e.t == group[-1].t or e.b in receivers or e.value > left:
                        continue
                    if 0.45 * first.value <= e.value <= 2.2 * first.value:
                        receivers.add(e.b)
                        group.append(e)
                        left -= e.value
                        if len(group) == 6:
                            break
                if len(group) >= 2 and left <= 0.7 * start.value:
                    emit("distribution", hub, [start, *group], (), receivers, left)
    return rows, counts


def propose(snapshot):
    return maximal(consolidate(discover(observed(snapshot))[0]))


if __name__ == "__main__":
    for row in propose(json.load(sys.stdin)):
        print(json.dumps(row._asdict(), default=sorted))
