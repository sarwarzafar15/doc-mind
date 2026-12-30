"""Read saved evidence without downloading embeddings or holding SQL connections during Gemini calls."""
import json

from sqlalchemy import select, text
from .models import StoredDocument, Conversation, Chunk
from .database import transaction
from .rag import K, encoder


class SavedIndex:
    def __init__(self, owner, document_id):
        self.owner = owner
        self.id = document_id

    @property
    def chunks(self):
        return self.fetch()

    def search(self, query):
        return self.fetch(encoder().vector(query))

    def fetch(self, vector=None):
        stmt = select(Chunk.ordinal.label("id"), Chunk.page, Chunk.body.label("text")).join(
            StoredDocument, Chunk.document_id == StoredDocument.id).join(
            Conversation, StoredDocument.conversation_id == Conversation.id).where(
            Conversation.owner_hash == self.owner, Chunk.document_id == self.id)
        params = {}
        if vector is None:
            stmt = stmt.order_by(Chunk.ordinal)
        else:
            stmt = stmt.order_by(text("document_chunks.embedding <=> CAST(:query AS vector(384))"),
                                 Chunk.ordinal).limit(K)
            params["query"] = json.dumps(vector.tolist(), allow_nan=False)
        with transaction() as session:
            return [dict(row) for row in session.execute(stmt, params).mappings()]


def saved_index(owner, chat_id, handle):
    with transaction() as session:
        doc_id = session.scalar(select(StoredDocument.id).join(Conversation).where(
            Conversation.owner_hash == owner, Conversation.client_id == str(chat_id),
            StoredDocument.handle == handle))
    return SavedIndex(owner, doc_id) if doc_id is not None else None
