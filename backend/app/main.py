import os
from typing import Literal

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

load_dotenv()
app = FastAPI(title="DocMind", version="0.1.0")
origins = os.getenv("ALLOWED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[s.strip().rstrip("/") for s in origins.split(",") if s.strip() and "*" not in s],
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Content-Type", "Authorization"],
)


class Health(BaseModel):
    status: Literal["ok"] = "ok"
    service: Literal["docmind"] = "docmind"


@app.get("/health")
def health() -> Health:
    """Liveness only. No model load or external AI request."""
    return Health()

from .routes import register
register(app)
from .history import router
app.include_router(router)
