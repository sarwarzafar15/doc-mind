"""Anonymous workspace storage. Only a digest of the bearer token reaches Neon."""
import hashlib
import json
import os
import re
from contextlib import contextmanager
from functools import lru_cache
from threading import BoundedSemaphore
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field

from .documents import Document, Section

router = APIRouter()
connections = BoundedSemaphore(4)
SCHEMA = """
CREATE TABLE IF NOT EXISTS docmind_history (
    owner_hash TEXT PRIMARY KEY,
    revision BIGINT NOT NULL,
    chats TEXT NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
)
"""


class Attachment(Document):
    name: str = Field(max_length=512)
    handle: str = Field(min_length=32, max_length=64)
    chunks: int = Field(ge=1, le=120)
    bytes: int = Field(ge=1)


class Source(Section):
    id: int = Field(ge=1, le=120)


class Turn(BaseModel):
    question: str = Field(max_length=1500)
    mode: Literal["summary", "insights", "actions", "ask"]
    answer: str = Field(max_length=60000)
    sources: list[Source] = Field(max_length=120)


class Chat(BaseModel):
    id: UUID
    title: str = Field(max_length=512)
    updated: int = Field(ge=0)
    doc: Attachment | None = None
    turns: list[Turn]


class Snapshot(BaseModel):
    revision: int = Field(ge=0, lt=2**63 - 1)
    chats: list[Chat]


def owner(authorization: str = Header(default="")):
    if not re.fullmatch(r"Bearer [a-f0-9]{64}", authorization):
        raise HTTPException(401, "Workspace access token required.")
    return hashlib.sha256(authorization[7:].encode()).hexdigest()


@lru_cache(maxsize=1)
def initialize():
    with connect() as db:
        db.execute(SCHEMA)


def connect():
    import psycopg
    return psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=8,
                           sslmode="require", prepare_threshold=None)


@contextmanager
def transaction():
    if not connections.acquire(timeout=3):
        raise HTTPException(503, "History busy. Retry shortly.")
    try:
        initialize()
        with connect() as db:
            db.execute("SET LOCAL statement_timeout = '10s'")
            yield db
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(503, "History unavailable. Check the database connection.") from None
    finally:
        connections.release()


@router.get("/storage")
def status():
    return {"mode": "neon" if os.getenv("DATABASE_URL") else "local"}


@router.post("/history/load")
def load(key: str = Depends(owner)):
    with transaction() as db:
        row = db.execute("SELECT revision, chats FROM docmind_history WHERE owner_hash = %s",
                         (key,)).fetchone()
        if not row:
            return {"revision": 0, "chats": []}
        return {"revision": row[0], "chats": json.loads(row[1])}


@router.post("/history/save")
def save(snapshot: Snapshot, key: str = Depends(owner)):
    if len(set(c.id for c in snapshot.chats)) != len(snapshot.chats):
        raise HTTPException(422, "Duplicate conversation.")
    chats = json.dumps([c.model_dump(mode="json", exclude_none=True) for c in snapshot.chats],
                       ensure_ascii=False, separators=(",", ":"))
    if len(chats.encode()) > 4 * 1024**2:
        raise HTTPException(413, "History exceeds 4 MiB. Remove older chats and retry.")
    with transaction() as db:
        if snapshot.revision == 0:
            row = db.execute(
                "INSERT INTO docmind_history(owner_hash, revision, chats) VALUES (%s, 1, %s) "
                "ON CONFLICT (owner_hash) DO NOTHING RETURNING revision", (key, chats)).fetchone()
        else:
            row = db.execute(
                "UPDATE docmind_history SET chats = %s, revision = revision + 1, "
                "updated_at = CURRENT_TIMESTAMP WHERE owner_hash = %s AND revision = %s "
                "RETURNING revision", (chats, key, snapshot.revision)).fetchone()
        if not row:
            raise HTTPException(409, "History changed in another tab. Reload before editing.")
        return {"revision": row[0]}
