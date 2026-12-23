"""Authenticated bounded replay. No research worker, SQLite or local-key access."""

import os
from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID, uuid5

import httpx
from fastapi import APIRouter, Depends, HTTPException, Request

from ring_review import investigate as lab
from ring_review.jury import JuryProfile
from ring_review.session import identity

router = APIRouter(prefix="/v1/review")


class Actor:
    def __init__(
        self, uid: str, admin: bool, bearer: str, proof: str, profile: JuryProfile | None = None
    ):
        self.uid = UUID(uid)
        self.admin = admin
        self.profile = profile
        self.headers = (
            {}
            if profile
            else {
                "Authorization": bearer,
                "apikey": os.environ["SUPABASE_PUBLISHABLE_KEY"],
                "x-ring-proof": proof,
                "x-ring-action": "review",
            }
        )

    def run(self, i: int) -> str:
        return str(uuid5(self.uid, lab.PIN + str(i)))

    def read(self, rid: UUID) -> lab.Json:
        for k, m in lab.registry()["worlds"].items():
            if self.run(int(k)) == str(rid):
                try:
                    return lab.check((lab.DATA / f"{k}.json").read_bytes(), m["digest"])
                except (OSError, ValueError):
                    raise HTTPException(503, "Replay unavailable") from None
        raise HTTPException(404, "Unknown replay")

    async def records(
        self, params: dict[str, str], body: lab.Json | None = None
    ) -> list[lab.Json]:
        if self.profile:
            rows = self.profile.decisions
            if body is not None:
                if len(rows) >= 50 or any(row["id"] == body["id"] for row in rows):
                    raise HTTPException(409, "Duplicate decision or jury history full")
                rows.insert(
                    0, dict(body, actor="Jury demo", created=datetime.now(UTC).isoformat())
                )
                return []
            fields = [name.split(":")[0] for name in params["select"].split(",")]
            return [
                {key: row[key] for key in fields}
                for row in rows
                if all(
                    params[key] == "eq." + row[key]
                    for key in ("run_id", "case_id", "id")
                    if key in params
                )
            ][: int(params.get("limit", "1"))]
        url = os.environ["SUPABASE_URL"] + "/rest/v1/review_decisions"
        try:
            async with httpx.AsyncClient(headers=self.headers, timeout=10) as client:
                r = (
                    await client.get(url, params=params)
                    if body is None
                    else await client.post(url, json=body)
                )
                if r.status_code in (401, 403, 409):
                    raise HTTPException(r.status_code, "Access or write conflict")
                r.raise_for_status()
                if body is not None:
                    return []
                result: list[lab.Json] = r.json()
                return result
        except (ValueError, httpx.HTTPError):
            raise HTTPException(503, "Review history unavailable") from None


async def access(request: Request) -> Actor:
    proof = os.getenv("RING_STORAGE_PROOF", "")
    if len(proof) < 32:
        raise HTTPException(503, "Storage unavailable")
    if request.method == "POST" and (
        not request.headers.get("origin")
        or request.headers["origin"] != os.getenv("RING_WEB_ORIGIN")
    ):
        raise HTTPException(403, "Invalid origin")
    bearer = request.headers.get("authorization", "")
    profile = request.app.state.jury.lookup(bearer)
    if profile:
        return Actor(profile.uid, True, "", "", profile)
    uid, session = await identity(bearer)
    return Actor(uid, session.role == "investigator", bearer, proof)


Who = Annotated[Actor, Depends(access)]


@router.get("/catalog")
def catalog(who: Who) -> lab.Json:
    return dict(lab.catalog(), worker=False, admin=who.admin)


@router.post("/runs")
def create(job: lab.Start, who: Who) -> lab.Json:
    if job.mode != "replay":
        raise HTTPException(422, "Hosted replay only")
    rid = who.run(job.world)
    d = who.read(UUID(rid))
    return dict(id=rid, state="complete", world=job.world, mode="replay", cutoff=d["cutoff"])


@router.get("/runs/{rid}/alerts")
async def alerts(rid: UUID, who: Who, model: str = "profile", threshold: float = 0) -> lab.Json:
    d = who.read(rid)
    rows = lab.queue(d, model, threshold)
    log = await who.records(
        dict(
            run_id="eq." + str(rid),
            select="case_id,disposition",
            order="created_at.desc",
            limit="500",
        )
    )
    states = {v["case_id"]: v["disposition"] for v in reversed(log)}
    for r in rows:
        r["status"] = states.get(r["id"], "open")
    return dict(
        total=len(rows),
        items=rows[:200],
        coverage={
            k: d[k]
            for k in ["cutoff", "active", "payments", "associations", "version", "schema"]
        },
        strict=len(d["queues"]["profile"]),
        leads=len(d["queues"]["hub_profile"]),
    )


@router.get("/runs/{rid}/evaluation")
def evaluate(rid: UUID, who: Who, model: str = "profile", threshold: float = 0) -> lab.Json:
    return lab.evaluation(who.read(rid), model, threshold)


@router.get("/runs/{rid}/cases/{cid}")
async def case(rid: UUID, cid: str, who: Who) -> lab.Json:
    c = lab.find(who.read(rid), cid)
    return dict(
        case=c,
        decisions=await who.records(
            dict(
                run_id="eq." + str(rid),
                case_id="eq." + cid,
                order="created_at.desc",
                limit="50",
                select="id,actor,created:created_at,reason,disposition",
            )
        ),
    )


@router.post("/runs/{rid}/cases/{cid}/decisions")
async def write(rid: UUID, cid: str, item: lab.Decision, who: Who) -> lab.Json:
    if not who.admin:
        raise HTTPException(403, "Investigator required")
    d = who.read(rid)
    c = lab.find(d, cid)
    row = next((r for r in lab.queue(d, item.model, item.threshold) if r["id"] == cid), None)
    if not row:
        raise HTTPException(409, "Outside selection")
    snapshot = dict(
        case=c,
        selection=row,
        model=item.model,
        threshold=item.threshold,
        run=dict(id=str(rid), world=d["world"], mode="replay"),
        version=d["version"],
        schema=d["schema"],
        cutoff=d["cutoff"],
    )
    await who.records(
        {},
        dict(
            id=str(item.id),
            run_id=str(rid),
            case_id=cid,
            reason=item.reason,
            disposition=item.disposition,
            snapshot=snapshot,
        ),
    )
    return dict(id=str(item.id))


@router.get("/decisions")
async def history(run: UUID, who: Who) -> list[lab.Json]:
    who.read(run)
    return await who.records(
        dict(
            run_id="eq." + str(run),
            order="created_at.desc",
            limit="200",
            select="id,case_id,actor,created:created_at,reason,disposition",
        )
    )


@router.get("/decisions/{did}")
async def original(did: UUID, who: Who) -> lab.Json:
    rows = await who.records(
        dict(
            id="eq." + str(did),
            select="id,snapshot,actor,created:created_at,reason,disposition",
        )
    )
    if not rows:
        raise HTTPException(404, "Unknown record")
    return rows[0]
