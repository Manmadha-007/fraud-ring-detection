"""Short-lived encrypted demo captures. No image data goes into the ledger."""

import asyncio
import hashlib
import secrets
from base64 import b64decode
from binascii import Error
from pathlib import Path
from typing import Literal

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field

from ring_review.payments import Input

TTL = 900
PIXELS = 192 * 192 * 4


class Viewer(Input):
    token: str = Field(pattern=r"^[a-f0-9]{64}$")


class Upload(Input):
    consent: Literal[True]
    wrapped: str = Field(max_length=344)
    iv: str = Field(max_length=16)
    image: str = Field(max_length=196632)

    def validate_size(self) -> None:
        try:
            for value, size in ((self.wrapped, 256), (self.iv, 12), (self.image, PIXELS + 16)):
                if len(b64decode(value, validate=True)) != size:
                    raise ValueError
        except (ValueError, Error):
            raise HTTPException(422, "Invalid capture") from None


class Config(BaseModel):
    model_config = ConfigDict(extra="forbid")
    public: str = Field(min_length=380, max_length=440)
    digest: str = Field(pattern=r"^[a-f0-9]{64}$")


class Captures:
    def __init__(self, path: str | None):
        self.config = Config.model_validate_json(Path(path).read_bytes()) if path else None
        self.images: dict[str, Upload] = {}
        self.timers: dict[str, asyncio.TimerHandle] = {}
        self.owners: dict[str, str] = {}

    def authorize(self, viewer: Viewer) -> None:
        digest = hashlib.sha256(viewer.token.encode()).hexdigest()
        if not self.config or not secrets.compare_digest(digest, self.config.digest):
            raise HTTPException(403, "Investigator key required")

    def add(self, key: str, body: Upload) -> None:
        body.validate_size()
        if len(self.images) >= 32:
            raise HTTPException(429, "Photo session full. Continue without a photo.")
        self.images[key] = body
        self.timers[key] = asyncio.get_running_loop().call_later(TTL, self.drop, key)

    def drop(self, key: str) -> None:
        self.images.pop(key, None)
        if timer := self.timers.pop(key, None):
            timer.cancel()

    def clear(self) -> None:
        for key in list(self.images):
            self.drop(key)
        self.owners.clear()
