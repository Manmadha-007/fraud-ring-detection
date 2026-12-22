"""Single-workspace synthetic investigation API and durable local review history."""

import hashlib
import json
import os
import secrets
import sqlite3
import subprocess
import time
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path
from threading import Lock, Thread
from typing import Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, ConfigDict, Field

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/phase6"
STORE = DATA / "workspace.sqlite"
PY = ROOT / ".cache/eda-v2/Scripts/python.exe"
PIN = "917ed2fd87afc64577d901f56de113aa717826f1fa9e860c75fe28df9f1b66ed"
Json = dict[str, Any]
gate = Lock()
models = {
    "profile": "Profile GraphSAGE",
    "weighted": "Weighted hybrid",
    "logistic": "Logistic hybrid",
    "device_free": "Device-free XGBoost",
    "extended": "Phase 2 extended",
    "direct_candidate": "Context tree",
    "direct_logistic": "Group logistic",
    "direct_rank": "Group rank fusion",
    "expert": "Relay formula · 0-100",
    "hub_profile": "Distribution leads · GraphSAGE",
}


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    id: UUID


class Start(Input):
    world: Literal[37, 38, 39]
    mode: Literal["live", "replay"]


class Decision(Input):
    disposition: Literal["escalate", "dismiss", "inconclusive"]
    reason: str = Field(min_length=3, max_length=500)
    model: str
    threshold: float = Field(ge=0, le=100, allow_inf_nan=False)


class Run(BaseModel):
    id: str
    world: int
    mode: str
    state: str
    created: str
    error: str | None = None
    seconds: float | None = None


def now() -> str:
    return datetime.now(UTC).isoformat()


class Catalog(BaseModel):
    admin: bool
    models: dict[str, str]
    worlds: list[int]
    worker: bool
    version: str
    schema_id: str = Field(alias="schema")
    status: str
    training: str
    development: str


class Alert(BaseModel):
    id: str
    rank: int
    score: float
    status: str
    family: str
    core: int
    context: int
    amount: int
    payments: int
    minutes: float


class Listings(BaseModel):
    total: int
    items: list[Alert]
    coverage: Json
    strict: int
    leads: int


class Evidence(BaseModel):
    id: str
    family: str
    hub: str
    core: list[str]
    context: list[str]
    scores: dict[str, float]
    accounts: dict[str, dict[str, float]]
    features: dict[str, float]
    total: int
    transactions: list[Json]
    links: list[Json]


class FileView(BaseModel):
    case: Evidence
    decisions: list[Json]


class Evaluation(BaseModel):
    hits: int
    truth: int
    benign: int
    cohorts: dict[str, int]
    families: dict[str, list[int]]
    alerts: int
    missed: int
    precision: float | None
    recall: float | None
    f1: float | None
    accounts: Json
    benchmark: Json
    comparison: Json


def check(raw: bytes, h: str) -> Json:
    if len(raw) > 4_000_000 or hashlib.sha256(raw).hexdigest() != h:
        raise ValueError("digest")
    data: Json = json.loads(raw)
    return data


def registry() -> Json:
    try:
        return check((DATA / "registry.json").read_bytes(), PIN)
    except (OSError, ValueError):
        raise HTTPException(503, "Missing or incompatible replay registry") from None


def connect() -> sqlite3.Connection:
    STORE.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(STORE, timeout=5)
    db.row_factory = sqlite3.Row
    db.executescript("""CREATE TABLE IF NOT EXISTS runs(id TEXT PRIMARY KEY,
 world INTEGER,mode TEXT,
 state TEXT,created TEXT,error TEXT,seconds REAL,payload BLOB);
 CREATE TABLE IF NOT EXISTS decisions(id TEXT PRIMARY KEY,run TEXT,case_id TEXT,
 disposition TEXT,reason TEXT,actor TEXT,created TEXT,snapshot TEXT);
 CREATE TRIGGER IF NOT EXISTS fixed BEFORE UPDATE ON decisions
 BEGIN SELECT RAISE(ABORT,'append only'); END;
 CREATE TRIGGER IF NOT EXISTS keep BEFORE DELETE ON decisions
 BEGIN SELECT RAISE(ABORT,'append only'); END;""")
    return db


def get_run(db: sqlite3.Connection, rid: str) -> Run:
    row = db.execute("select * from runs where id=?", (rid,)).fetchone()
    if not row:
        raise HTTPException(404, "Unknown run")
    r = Run(**dict(row))
    if (
        r.state == "running"
        and (datetime.now(UTC) - datetime.fromisoformat(r.created)).total_seconds() > 120
    ):
        r.state = "interrupted"
        r.error = "Run interrupted. Start another run."
    return r


def load(db: sqlite3.Connection, rid: str) -> Json:
    r = get_run(db, rid)
    if r.state != "complete":
        raise HTTPException(409, "Detection incomplete")
    data: Json = json.loads(
        db.execute("select payload from runs where id=?", (rid,)).fetchone()[0]
    )
    return data


def execute(job: Start, expected: str) -> None:
    tic = time.monotonic()
    raw = None
    error = None
    try:
        i = job.world
        if job.mode == "live":
            if not (
                ROOT / f"data/relay-v3-refined/history/validation/world-{i:03}.json.gz"
            ).is_file():
                raise FileNotFoundError
            result = subprocess.run(  # noqa: S603
                [str(PY), "-m", "analysis.phase6.score", str(i)],
                cwd=ROOT,
                env={
                    "PYTHONPATH": str(ROOT) + os.pathsep + str(ROOT / "analysis/eda"),
                    "OPENBLAS_NUM_THREADS": "1",
                    "OMP_NUM_THREADS": "3",
                    **{
                        k: os.environ[k]
                        for k in ["SystemRoot", "TEMP", "TMP", "PATH"]
                        if k in os.environ
                    },
                },
                capture_output=True,
                timeout=90,
                check=True,
            )
            content = result.stdout
        else:
            content = (DATA / f"{i}.json").read_bytes()
        d = check(content, expected)
        if (
            d["schema"] != "relay-review-1"
            or d["world"] != i
            or d["version"] != registry()["version"]
        ):
            raise ValueError
        if any(not c["transactions"] for c in d["cases"]):
            raise KeyError
        raw = content
    except subprocess.TimeoutExpired:
        error = "Scoring timed out. Retry with a new run."
    except FileNotFoundError:
        error = "Replay, worker or required history unavailable."
    except subprocess.CalledProcessError:
        error = "Frozen model or graph validation failed. Check worker inputs."
    except KeyError:
        error = "Missing witness or incomplete graph."
    except (ValueError, OSError, HTTPException):
        error = "Checksum or schema mismatch. Verify installation."
    finally:
        try:
            with closing(connect()) as db, db:
                db.execute(
                    "update runs set state=?,payload=?,error=?,seconds=? where id=?",
                    (
                        "complete" if raw else "failed",
                        raw,
                        error or (None if raw else "Interrupted"),
                        time.monotonic() - tic,
                        str(job.id),
                    ),
                )
        finally:
            gate.release()


def protect(request: Request) -> None:
    if request.method == "POST" and (
        request.headers.get("origin", str(request.base_url).rstrip("/"))
        != str(request.base_url).rstrip("/")
        or request.headers.get("x-ring") != "local"
    ):
        raise HTTPException(403, "Local workspace required")


router = APIRouter(prefix="/v1/review", dependencies=[Depends(protect)])


@router.get("/catalog", response_model=Catalog)
def catalog() -> Json:
    r = registry()
    ready = []
    for i, meta in r["worlds"].items():
        try:
            check((DATA / f"{i}.json").read_bytes(), meta["digest"])
        except (OSError, ValueError):
            continue
        ready.append(int(i))
    return dict(
        admin=os.getenv("RING_LOCAL_ROLE", "investigator") == "investigator",
        models=models,
        worlds=ready,
        worker=PY.is_file() and (ROOT / "data/phase5/freeze.json").is_file(),
        version=r["version"],
        schema="relay-review-1",
        status="Synthetic research only",
        training="001-036",
        development="037-048",
    )


@router.get("/runs")
def history(offset: int = Query(0, ge=0)) -> list[Run]:
    with closing(connect()) as db:
        return [
            get_run(db, x[0])
            for x in db.execute(
                "select id from runs order by rowid desc limit 30 offset ?", (offset,)
            )
        ]


@router.post("/runs")
def create(job: Start) -> Run:
    expected = registry()["worlds"][str(job.world)]["digest"]
    rid = str(job.id)
    with closing(connect()) as db:
        if db.execute("select 1 from runs where id=?", (rid,)).fetchone():
            old = get_run(db, rid)
            if (old.world, old.mode) != (job.world, job.mode):
                raise HTTPException(409, "Duplicate run ID")
            return old
        if not gate.acquire(blocking=False):
            raise HTTPException(429, "Worker busy. Retry shortly.")
        try:
            db.execute(
                "insert into runs values(?,?,?,'running',?,null,null,null)",
                (rid, job.world, job.mode, now()),
            )
            db.commit()
            Thread(target=execute, args=(job, expected), daemon=True).start()
        except Exception:
            gate.release()
            raise
        return get_run(db, rid)


@router.get("/runs/{rid}")
def status(rid: UUID) -> Run:
    with closing(connect()) as db:
        return get_run(db, str(rid))


def queue(d: Json, model: str, threshold: float) -> list[Json]:
    if model not in d["queues"] or not 0 <= threshold <= (100 if model == "expert" else 1):
        raise HTTPException(422, "Unsupported model or threshold")
    out = []
    for rank, j in enumerate(d["queues"][model], 1):
        c = d["cases"][j]
        s = c["scores"][model.removeprefix("hub_")]
        if s >= threshold:
            out.append(
                dict(
                    id=c["id"],
                    rank=rank,
                    score=s,
                    family=c["family"],
                    core=len(c["core"]),
                    context=len(c["context"]),
                    amount=c["total"],
                    payments=len(c["transactions"]),
                    minutes=c["features"]["temporal_span"],
                )
            )
    return out


@router.get("/runs/{rid}/alerts", response_model=Listings)
def alerts(
    rid: UUID,
    model: str = "profile",
    threshold: float = 0,
    offset: int = Query(0, ge=0),
    limit: int = Query(25, ge=1, le=200),
) -> Json:
    with closing(connect()) as db:
        d = load(db, str(rid))
        rows = queue(d, model, threshold)
        states = dict(
            db.execute(
                "select case_id,disposition from decisions where run=? order by rowid",
                (str(rid),),
            )
        )
        for row in rows:
            row["status"] = states.get(row["id"], "open")
        return dict(
            total=len(rows),
            items=rows[offset : offset + limit],
            coverage={
                k: d[k]
                for k in ["cutoff", "active", "payments", "associations", "version", "schema"]
            },
            strict=len(d["queues"]["profile"]),
            leads=len(d["queues"]["hub_profile"]),
        )


@router.get("/runs/{rid}/evaluation", response_model=Evaluation)
def metrics(rid: UUID, model: str = "profile", threshold: float = 0) -> Json:
    with closing(connect()) as db:
        d = load(db, str(rid))
    return evaluation(d, model, threshold)


def evaluation(d: Json, model: str, threshold: float) -> Json:
    n = len(queue(d, model, threshold))
    r = registry()
    i = d["world"]
    try:
        m = check((DATA / f"{i}.metrics").read_bytes(), r["worlds"][str(i)]["evaluation"])
    except (OSError, ValueError):
        raise HTTPException(503, "Evaluation unavailable") from None
    v = m["levels"][model][n]
    h = v["hits"]
    t = v["truth"]
    return dict(
        **v,
        alerts=n,
        missed=t - h,
        precision=h / n if n else None,
        recall=h / t if t else None,
        f1=2 * h / (n + t) if n + t else None,
        accounts=m["accounts"],
        benchmark=r["benchmark"],
        comparison={
            k: levels[min(25, len(levels) - 1)] | {"alerts": min(25, len(levels) - 1)}
            for k, levels in m["levels"].items()
        },
    )


def find(d: Json, cid: str) -> Json:
    for c in d["cases"]:
        if c["id"] == cid:
            return dict(c)
    raise HTTPException(404, "Unknown case")


@router.get("/runs/{rid}/cases/{cid}", response_model=FileView)
def case(rid: UUID, cid: str) -> Json:
    with closing(connect()) as db:
        c = find(load(db, str(rid)), cid)
        decisions = [
            dict(x)
            for x in db.execute(
                "select id,actor,created,disposition,reason from decisions "
                "where run=? and case_id=? order by rowid desc limit 50",
                (str(rid), cid),
            )
        ]
        return dict(case=c, decisions=decisions)


@router.post("/runs/{rid}/cases/{cid}/decisions")
def decide(rid: UUID, cid: str, item: Decision, request: Request) -> Json:
    key = os.getenv("RING_LOCAL_KEY", "")
    if (
        os.getenv("RING_LOCAL_ROLE", "investigator") != "investigator"
        or len(key) < 16
        or not secrets.compare_digest(
            request.headers.get("authorization", "").encode(), ("Bearer " + key).encode()
        )
    ):
        raise HTTPException(403, "Local investigator key required. Judge access is read only.")
    with closing(connect()) as db, db:
        d = load(db, str(rid))
        c = find(d, cid)
        selection = next(
            (row for row in queue(d, item.model, item.threshold) if row["id"] == cid), None
        )
        if not selection:
            raise HTTPException(409, "Case outside selection")
        snap = dict(
            run=get_run(db, str(rid)).model_dump(),
            model=item.model,
            threshold=item.threshold,
            selection=selection,
            case=c,
            version=d["version"],
            schema=d["schema"],
            cutoff=d["cutoff"],
        )
        try:
            db.execute(
                "insert into decisions values(?,?,?,?,?,?,?,?)",
                (
                    str(item.id),
                    str(rid),
                    cid,
                    item.disposition,
                    item.reason,
                    "Simulated investigator",
                    now(),
                    json.dumps(snap),
                ),
            )
        except sqlite3.IntegrityError:
            raise HTTPException(409, "Duplicate decision") from None
        return dict(id=str(item.id))


@router.get("/decisions")
def decision_log(run: UUID) -> list[Json]:
    with closing(connect()) as db:
        return [
            dict(x)
            for x in db.execute(
                "select id,case_id,actor,created,disposition,reason "
                "from decisions where run=? order by rowid desc limit 200",
                (str(run),),
            )
        ]


@router.get("/decisions/{did}")
def original(did: UUID) -> Json:
    with closing(connect()) as db:
        row = db.execute("select * from decisions where id=?", (str(did),)).fetchone()
        if not row:
            raise HTTPException(404, "Unknown decision")
        return dict(dict(row), snapshot=json.loads(row["snapshot"]))
