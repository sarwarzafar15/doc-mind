"""DocMind relational schema. Internal keys never come from a browser."""
from sqlalchemy import (BigInteger, CheckConstraint, Column, DateTime, ForeignKey, Integer,
                        JSON, Text, UniqueConstraint, func, cast)
from sqlalchemy.orm import DeclarativeBase, relationship, mapped_column
from sqlalchemy.types import UserDefinedType


class Vector(UserDefinedType):
    cache_ok = True

    def bind_expression(self, bindvalue):
        return cast(bindvalue, self)

    def get_col_spec(self, **kw):
        return "vector(384)"


class Base(DeclarativeBase):
    pass


class Workspace(Base):
    __tablename__ = "workspaces"
    owner_hash = Column(Text, primary_key=True)
    revision = Column(BigInteger, nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class Conversation(Base):
    __tablename__ = "conversations"
    __table_args__ = (UniqueConstraint("owner_hash", "client_id"),)
    id = Column(Integer, primary_key=True)
    owner_hash = Column(ForeignKey("workspaces.owner_hash", ondelete="CASCADE"), nullable=False)
    client_id = Column(Text, nullable=False)
    title = Column(Text, nullable=False)
    position = Column(Integer, nullable=False)
    payload_bytes = Column(Integer, nullable=False)
    updated_ms = Column(BigInteger, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    document = relationship("StoredDocument", uselist=False, cascade="all, delete-orphan")
    messages = relationship("Message", order_by="Message.position", cascade="all, delete-orphan")


class StoredDocument(Base):
    __tablename__ = "documents"
    id = Column(Integer, primary_key=True)
    conversation_id = Column(ForeignKey("conversations.id", ondelete="CASCADE"),
                             unique=True, nullable=False)
    name = Column(Text, nullable=False)
    size_bytes = Column(Integer, nullable=False)
    handle = Column(Text, index=True, nullable=False)
    sections = Column(JSON, nullable=False)
    chunk_count = Column(Integer, nullable=False)
    chunks = relationship("Chunk", cascade="all, delete-orphan", passive_deletes=True)


class Chunk(Base):
    __tablename__ = "document_chunks"
    __table_args__ = (UniqueConstraint("document_id", "ordinal"),)
    id = Column(Integer, primary_key=True)
    document_id = Column(ForeignKey("documents.id", ondelete="CASCADE"), nullable=False)
    ordinal = Column(Integer, nullable=False)
    page = Column(Integer)
    body = Column(Text, nullable=False)
    embedding = mapped_column(Vector().with_variant(Text(), "sqlite"), nullable=False, deferred=True)


class Message(Base):
    __tablename__ = "messages"
    __table_args__ = (UniqueConstraint("conversation_id", "position"),
                      CheckConstraint("role IN ('user', 'assistant')"))
    id = Column(Integer, primary_key=True)
    conversation_id = Column(ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False)
    position = Column(Integer, nullable=False)
    role = Column(Text, nullable=False)
    mode = Column(Text, nullable=False)
    body = Column(Text, nullable=False)
    citations = relationship("Citation", order_by="Citation.position", cascade="all, delete-orphan")


class Citation(Base):
    __tablename__ = "citations"
    __table_args__ = (UniqueConstraint("message_id", "position"),)
    id = Column(Integer, primary_key=True)
    message_id = Column(ForeignKey("messages.id", ondelete="CASCADE"), nullable=False)
    position = Column(Integer, nullable=False)
    chunk_id = Column(ForeignKey("document_chunks.id", ondelete="SET NULL"), index=True)
    chunk = relationship("Chunk")
    # Keep the original supporting quote even if a legacy tokenizer differed.
    ordinal = Column(Integer, nullable=False)
    page = Column(Integer)
    excerpt = Column(Text, nullable=False)
