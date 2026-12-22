from datetime import UTC, datetime
from typing import Any

from fastapi import HTTPException

from ring_review.exposure import propagate
from ring_review.graph import investigate
from ring_review.payments import Ledger


def network(ledger: Ledger, focus: str | None = None) -> dict[str, Any]:
    view = ledger.view
    accounts = {a.id for a in view.accounts}
    if focus is not None and focus not in accounts:
        raise HTTPException(404, "Account not found")
    evidence = investigate(view, accounts if focus is None else {focus})
    features = propagate(
        view,
        evidence if focus is None else investigate(view, accounts),
        ledger.attempts,
        ledger.exposure_policy,
        datetime.now(UTC),
    )
    nodes: dict[str, dict[str, Any]] = {}
    edges: list[dict[str, Any]] = []
    for a in view.accounts:
        nodes[a.id] = {"id": "account:" + a.id, "label": a.id, "kind": "account", "record": a}
        if a.id in features:
            nodes[a.id]["exposure_hops"] = len(features[a.id].path)
    for p in view.payments:
        if p.receiver is None:
            nodes["exit:" + p.id] = {
                "id": "exit:" + p.id,
                "label": "Exit",
                "kind": "exit",
                "record": p,
            }
        edges.append(
            {
                "id": "event:" + p.id,
                "source": "account:" + p.sender,
                "target": "account:" + p.receiver if p.receiver else "exit:" + p.id,
                "kind": p.kind,
                "record": p,
            }
        )
    for link in view.associations:
        key = f"{link.kind}:{len(link.provider)}:{link.provider}:{link.reference}"
        nodes[key] = {"id": key, "label": link.reference, "kind": link.kind, "record": link}
        edges.append(
            {
                "id": "event:" + link.id,
                "source": "account:" + link.account,
                "target": key,
                "kind": link.kind,
                "record": link,
            }
        )
    for item in ledger.attempts.values():
        if item.status in {"held", "verification_required", "pending"}:
            edges.append(
                {
                    "id": "attempt:" + item.id,
                    "source": "account:" + item.payment.sender,
                    "target": "account:" + item.payment.receiver,
                    "kind": item.status,
                    "record": item.payment,
                }
            )
    return {"nodes": list(nodes.values()), "edges": edges, "evidence": evidence}
