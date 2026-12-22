"""Bounded search over settled events at a single as-of cutoff."""

from __future__ import annotations

from collections import defaultdict
from datetime import timedelta
from itertools import combinations

import networkx as nx
from pydantic import BaseModel

from ring_review.scenarios.records import Association, Payment, Snapshot


class Evidence(BaseModel):
    paths: list[tuple[Payment, ...]]
    cycles: list[tuple[Payment, ...]]
    candidates: list[tuple[str, ...]]
    shared: list[Association]
    truncated: bool


def investigate(view: Snapshot, focus: set[str]) -> Evidence:
    graph: nx.MultiDiGraph[str] = nx.MultiDiGraph()
    graph.add_nodes_from(a.id for a in view.accounts)
    exits: dict[str, list[Payment]] = defaultdict(list)
    for p in view.payments:
        if p.occurred_at <= view.cutoff - timedelta(days=1):
            continue
        if p.receiver is None:
            exits[p.sender].append(p)
        else:
            graph.add_edge(p.sender, p.receiver, key=p.id, event=p)
    paths: list[tuple[Payment, ...]] = []
    cycles: list[tuple[Payment, ...]] = []
    incoming: dict[str, list[tuple[Payment, ...]]] = defaultdict(list)
    budget = 4096

    def walk(nodes: tuple[str, ...], chain: tuple[Payment, ...]) -> None:
        nonlocal budget
        for dest, edges in graph[nodes[-1]].items():
            for data in edges.values():
                if not budget:
                    return
                budget -= 1
                payment: Payment = data["event"]
                if chain and payment.occurred_at <= chain[-1].occurred_at:
                    continue
                path = (*chain, payment)
                if dest == nodes[0] and focus.intersection(nodes):
                    cycles.append(path)
                if dest in nodes:
                    continue
                if len(path) >= 2:
                    incoming[dest].append(path)
                if focus.intersection((*nodes, dest)):
                    paths.append(path)
                if len(path) < 3:
                    walk((*nodes, dest), path)

    for node in sorted(graph, key=lambda n: (n not in focus, n)):
        walk((node,), ())
        if not budget:
            break
    groups: set[tuple[str, ...]] = set()
    pairs = 4096
    for terminal, branches in incoming.items():
        for left, right in combinations(branches, 2):
            if not pairs:
                break
            pairs -= 1
            if {e.sender for e in left}.intersection(e.sender for e in right):
                continue
            core = {e.sender for e in (*left[1:], *right[1:])}
            after = max(left[-1].occurred_at, right[-1].occurred_at)
            onward = next((e for e in exits[terminal] if e.occurred_at > after), None)
            if onward is None:
                onward = next(
                    (
                        data["event"]
                        for edges in graph[terminal].values()
                        for data in edges.values()
                        if data["event"].occurred_at > after
                    ),
                    None,
                )
            if onward:
                core.add(terminal)
            if core & focus:
                groups.add(tuple(sorted(core)))
                for branch in (left, right):
                    if branch not in paths:
                        paths.append(branch)
                if onward and (onward,) not in paths:
                    paths.append((onward,))
    links: dict[tuple[str, str, str], list[Association]] = defaultdict(list)
    for link in view.associations:
        links[link.kind, link.provider, link.reference].append(link)
    shared = []
    for observations in links.values():
        users = {link.account for link in observations}
        if len(users) > 1 and users & focus:
            shared.extend(observations)
    return Evidence(
        paths=paths,
        cycles=cycles,
        candidates=sorted(groups),
        shared=shared,
        truncated=not budget or not pairs,
    )
