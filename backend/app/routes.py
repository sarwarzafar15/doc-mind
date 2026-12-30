import asyncio
import os
import secrets
import time
from collections import OrderedDict, deque
from threading import Lock
from typing import Annotated, Literal

from fastapi import HTTPException, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from .documents import Document, LIMIT, extract
from .rag import Index, TIMEOUT, respond, capacity, cpu_slots, question_slots, document_slots

cache = OrderedDict()
traffic = OrderedDict()
mutex = Lock()
rate = int(os.getenv("REQUESTS_PER_MINUTE", 20))


class Query(BaseModel):
    handle: str = Field(min_length=32, max_length=64)
    mode: Literal["ask", "summary", "actions", "insights"] = "ask"
    question: str = Field(default="", max_length=1500)
    history: list[Annotated[str, Field(max_length=600)]] = Field(default_factory=list, max_length=4)


def limited(slots, fn, *args):
    try:
        with capacity(slots):
            return fn(*args)
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(500, "Unable to process this request.") from None


def build(doc):
    index = Index(doc)
    handle = secrets.token_urlsafe(32)
    with mutex:
        cache[handle] = (time.monotonic(), index)
        while len(cache) > 8:
            cache.popitem(last=False)
    return dict(handle=handle, chunks=len(index.chunks))


def register(app):
    @app.exception_handler(RequestValidationError)
    async def invalid(request, exc):
        return JSONResponse({"detail": "Invalid request. Check the input length and format."}, 422)

    @app.middleware("http")
    async def protect(request: Request, call_next):
        if request.method == "POST":
            length = request.headers.get("content-length", "")
            if not length.isdigit() or int(length) > LIMIT + 65536:
                return JSONResponse({"detail": "Missing size or request too large."}, 413)
            now = time.monotonic()
            ip = request.client.host if request.client else "local"
            bucket_key = (ip, request.url.path.startswith("/history/"))
            bucket = traffic.setdefault(bucket_key, deque())
            traffic.move_to_end(bucket_key)
            if len(traffic) > 2048:
                traffic.popitem(last=False)
            while bucket and now - bucket[0] >= 60:
                bucket.popleft()
            if len(bucket) >= rate:
                return JSONResponse({"detail": "Too many requests. Wait a minute."}, 429)
            bucket.append(now)
            with mutex:
                for key, (created, _) in list(cache.items()):
                    if now - created > 1800:
                        del cache[key]
        try:
            response = await asyncio.wait_for(call_next(request), timeout=TIMEOUT * 3)
        except asyncio.TimeoutError:
            return JSONResponse({"detail": "Request timed out. Try a smaller document."}, 504)
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.post("/upload")
    def upload(file: UploadFile):
        def ingest():
            doc = extract(file.filename or "", file.file.read(LIMIT + 1))
            return dict(**build(doc), sections=doc.sections)
        return limited(cpu_slots, ingest)

    @app.post("/restore")
    def restore(document: Document):
        return limited(cpu_slots, build, document)

    @app.post("/chat")
    def chat(query: Query):
        with mutex:
            entry = cache.get(query.handle)
        if not entry:
            raise HTTPException(410, "Index expired. Restore this document.")
        slots = question_slots if query.mode == 'ask' else document_slots
        return limited(slots, respond, entry[1], query)

    @app.post("/forget")
    def forget(query: Query):
        with mutex:
            cache.pop(query.handle, None)
        return {"ok": True}
