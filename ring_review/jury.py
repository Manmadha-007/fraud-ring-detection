"""Short-lived, process-local synthetic workspaces. No Supabase credentials or writes."""

import asyncio
import secrets
import time
from dataclasses import dataclass, field
from typing import Any
from uuid import uuid4

from fastapi import HTTPException

from ring_review.captures import Captures
from ring_review.storage import Store

JURY_SITE = "http://127.0.0.1:8013"


@dataclass
class JuryProfile:
    uid: str = field(default_factory=lambda: str(uuid4()))
    expires: float = field(default_factory=lambda: time.monotonic() + 3600)
    store: Store = field(default_factory=lambda: Store(None, False))
    photos: Captures = field(default_factory=lambda: Captures(None))
    timer: asyncio.TimerHandle | None = None
    decisions: list[dict[str, Any]] = field(default_factory=list)


class JurySessions:
    def __init__(self) -> None:
        self.sessions: dict[str, JuryProfile] = {}

    def close(self, auth: str) -> None:
        profile = self.sessions.pop(auth, None)
        if profile:
            if profile.timer:
                profile.timer.cancel()
            profile.photos.clear()

    def start(self) -> str:
        now = time.monotonic()
        for auth, profile in list(self.sessions.items()):
            if profile.expires <= now:
                self.close(auth)
        if len(self.sessions) >= 24:
            raise HTTPException(429, "All jury workspaces are in use. Please try again later.")
        token = "jury_" + secrets.token_urlsafe(32)
        auth = "Bearer " + token
        self.sessions[auth] = JuryProfile()
        self.sessions[auth].timer = asyncio.get_running_loop().call_later(
            3600, self.close, auth
        )
        return token

    def lookup(self, auth: str) -> JuryProfile | None:
        if not auth.startswith("Bearer jury_"):
            return None
        profile = self.sessions.get(auth)
        if not profile or profile.expires <= time.monotonic():
            self.close(auth)
            raise HTTPException(401, "Jury session expired")
        return profile
