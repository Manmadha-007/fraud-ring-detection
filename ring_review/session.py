"""Verify bearer tokens with Supabase and read membership under the caller's RLS."""

import os
import re
from typing import Literal
from uuid import UUID

import httpx
from fastapi import HTTPException, Request
from pydantic import BaseModel


class Session(BaseModel):
    role: Literal["judge", "investigator"]


async def session(request: Request) -> Session:
    return (await identity(request.headers.get("authorization", "")))[1]


async def identity(auth: str) -> tuple[str, Session]:
    url = os.getenv("SUPABASE_URL", "")
    key = os.getenv("SUPABASE_PUBLISHABLE_KEY", "")
    if not re.fullmatch(r"https://[a-z0-9]+\.supabase\.co", url) or not key.startswith(
        "sb_publishable_"
    ):
        raise HTTPException(503, "Sign-in is not configured")
    if not re.fullmatch(r"Bearer [A-Za-z0-9_.-]{1,8192}", auth):
        raise HTTPException(401, "Sign-in required")
    try:
        async with httpx.AsyncClient(
            base_url=url,
            headers={"apikey": key, "Authorization": auth},
            timeout=8,
            follow_redirects=False,
        ) as client:
            user = await client.get("/auth/v1/user")
            if user.status_code in (401, 403):
                raise HTTPException(401, "Sign-in required")
            user.raise_for_status()
            uid = str(UUID(str(user.json()["id"])))
            result = await client.get(
                "/rest/v1/investigators", params={"select": "user_id", "user_id": f"eq.{uid}"}
            )
            result.raise_for_status()
            rows = result.json()
            if rows == []:
                return uid, Session(role="judge")
            if rows == [{"user_id": uid}]:
                return uid, Session(role="investigator")
    except (httpx.HTTPError, ValueError, KeyError, TypeError):
        raise HTTPException(503, "Membership unavailable") from None
    raise HTTPException(503, "Membership unavailable")
