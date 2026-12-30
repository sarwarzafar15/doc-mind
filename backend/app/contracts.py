from typing import Literal
from uuid import UUID
from pydantic import BaseModel, Field
from .documents import Document, Section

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

class Changes(Snapshot):
    order: list[UUID]
    removed: list[UUID]
