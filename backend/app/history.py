"""Workspace access and browser-compatible history API."""
import hashlib

import os
import re

from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from .contracts import Changes, Snapshot
from .database import transaction
from .models import Workspace
from .repository import rows, serialize, sync

router = APIRouter()


def owner(authorization: str = Header(default="")):
    if not re.fullmatch(r"Bearer [a-f0-9]{64}", authorization):
        raise HTTPException(401, "Workspace access token required.")
    return hashlib.sha256(authorization[7:].encode()).hexdigest()


@router.get("/storage")
def status():
    if not os.getenv("DATABASE_URL"):
        return {"mode": "local"}
    with transaction() as session:
        session.execute(select(Workspace.revision).limit(1))
    return {"mode": "neon", "schema": "001_relational", "retrieval": "pgvector"}


@router.post("/history/load")
def load(key: str = Depends(owner)):
    with transaction() as session:
        workspace = session.get(Workspace, key, with_for_update={"read": True})
        if not workspace:
            return {"revision": 0, "chats": []}
        return {"revision": workspace.revision, "chats": [serialize(r) for r in rows(session, key)]}


@router.post("/history/save")
def save(snapshot: Snapshot, key: str = Depends(owner)):
    return write(snapshot, key)


@router.post("/history/patch")
def patch(changes: Changes, key: str = Depends(owner)):
    return write(changes, key)


def write(snapshot, key):
    from .routes import cached_index
    if len(set(c.id for c in snapshot.chats)) != len(snapshot.chats):
        raise HTTPException(422, "Duplicate conversation.")
    if len(snapshot.model_dump_json(exclude_none=True).encode()) > 4 * 1024**2:
        raise HTTPException(413, "History exceeds 4 MiB. Remove older chats and retry.")
    conflict = HTTPException(409, "History changed in another tab. Reload before editing.")
    with transaction() as session:
        workspace = session.get(Workspace, key, with_for_update=True)
        if workspace is None:
            if snapshot.revision:
                raise conflict
            workspace = Workspace(owner_hash=key, revision=0)
            session.add(workspace)
            try:
                session.flush()
            except IntegrityError:
                raise conflict from None
        if workspace.revision != snapshot.revision:
            raise conflict
        workspace.revision += 1
        if isinstance(snapshot, Changes):
            changed = {c.id for c in snapshot.chats}
            removed = set(snapshot.removed)
            order = [str(cid) for cid in snapshot.order]
            if changed & removed or len(set(order)) != len(order):
                raise HTTPException(422, "Invalid conversation changes.")
            sync(session, key, snapshot.chats, cached=cached_index, order=order,
                 removed={str(cid) for cid in removed})
        else:
            sync(session, key, snapshot.chats, cached=cached_index)
        return {"revision": workspace.revision}
