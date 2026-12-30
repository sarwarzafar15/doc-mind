import asyncio
import os
import secrets
import time
from collections import OrderedDict, deque
from threading import BoundedSemaphore, Lock
from typing import Annotated, Literal

from fastapi import HTTPException, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from .documents import Document, LIMIT, extract
from .rag import Index, TIMEOUT, respond

cache = OrderedDict()
traffic = OrderedDict()
mutex = Lock()
gate = BoundedSemaphore(int(os.getenv("MAX_CONCURRENT", 1)))
rate = int(os.getenv("REQUESTS_PER_MINUTE", 20))


class Query(BaseModel):
    handle: str = Field(min_length=32, max_length=64)
    mode: Literal["ask", "summary", "actions", "insights"] = "ask"
    question: str = Field(default="", max_length=1500)
    history: list[Annotated[str, Field(max_length=600)]] = Field(default_factory=list, max_length=4)


def limited(fn, *args):
    if not gate.acquire(False):
        raise HTTPException(503, "Server busy. Please try again shortly.")
    try:
        return fn(*args)
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(500, "Unable to process this request.") from None
    finally:
        gate.release()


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
            bucket = traffic.setdefault(ip, deque())
            traffic.move_to_end(ip)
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
        return limited(ingest)

    @app.post("/restore")
    def restore(document: Document):
        return limited(build, document)

    @app.post("/chat")
    def chat(query: Query):
        with mutex:
            entry = cache.get(query.handle)
        if not entry:
            raise HTTPException(410, "Index expired. Restore this document.")
        return limited(respond, entry[1], query)

    @app.post("/forget")
    def forget(query: Query):
        with mutex:
            cache.pop(query.handle, None)
        return {"ok": True}
