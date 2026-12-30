import json

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from .contracts import Chat
from .models import Conversation, StoredDocument, Message, Citation, Chunk
from .rag import Index, capacity, cpu_slots


def rows(session, key, ids=None):
    return session.scalars(select(Conversation).where(Conversation.owner_hash == key)
        .where(Conversation.client_id.in_(ids) if ids is not None else True)
        .options(selectinload(Conversation.document),
                 selectinload(Conversation.messages).selectinload(Message.citations))
        .order_by(Conversation.position)).all()


def serialize(row):
    result = dict(id=row.client_id, title=row.title, updated=row.updated_ms, turns=[])
    doc = row.document
    if doc:
        result["doc"] = dict(name=doc.name, bytes=doc.size_bytes, handle=doc.handle,
                             sections=doc.sections, chunks=doc.chunk_count)
    for i in range(0, len(row.messages), 2):
        user, answer = row.messages[i:i+2]
        result["turns"].append(dict(question=user.body, mode=user.mode, answer=answer.body,
            sources=[dict(id=c.ordinal, page=c.page, text=c.excerpt) for c in answer.citations]))
    return Chat.model_validate(result).model_dump(mode="json", exclude_none=True)


def attach(row, doc, cached):
    index = cached(doc) if cached else None
    if index is None:
        with capacity(cpu_slots):
            index = Index(doc)
    row.document = StoredDocument(name=doc.name, size_bytes=doc.bytes, handle=doc.handle,
        sections=[s.model_dump(exclude_none=True) for s in doc.sections], chunk_count=doc.chunks,
        chunks=[Chunk(ordinal=c["id"], page=c["page"], body=c["text"],
                      embedding=json.dumps(v.tolist(), allow_nan=False))
                for c, v in zip(index.chunks, index.vectors, strict=True)])


def sync(session, key, chats, cached=None, order=None, removed=None):
    ids = None
    if order is not None:
        changed = {str(c.id) for c in chats}
        ids = changed | removed
        current = {r.client_id:r for r in session.scalars(
            select(Conversation).where(Conversation.owner_hash == key))}
        if set(order) != (set(current) - removed) | changed:
            raise HTTPException(409, "History changed. Reload before editing.")
        positions = {cid:i for i,cid in enumerate(order)}
        for cid in set(current) - ids:
            current[cid].position = positions[cid]
        size = sum(current[cid].payload_bytes for cid in set(current) - ids)
        size += sum(len(c.model_dump_json(exclude_none=True).encode()) for c in chats)
        if size + len(order) + 2 > 4 * 1024**2:
            raise HTTPException(413, "History exceeds 4 MiB. Remove older chats and retry.")
    previous = {r.client_id:r for r in rows(session, key, ids)}
    for pos, chat in enumerate(chats):
        cid = str(chat.id)
        row = previous.pop(cid, None)
        if row is None:
            row = Conversation(owner_hash=key, client_id=cid)
            session.add(row)
        row.payload_bytes = len(chat.model_dump_json(exclude_none=True).encode())
        row.title, row.updated_ms = chat.title, chat.updated
        row.position = positions[cid] if order is not None else pos
        doc = row.document
        if doc:
            if not chat.doc or doc.sections != [s.model_dump(exclude_none=True) for s in chat.doc.sections]:
                raise HTTPException(409, "Start a new chat for a different document.")
            doc.handle = chat.doc.handle
        elif chat.doc:
            attach(row, chat.doc, cached)
        # A regenerate changes one answer. Normal messages append a pair.
        del row.messages[2*len(chat.turns):]
        chunk_map = None
        for n, turn in enumerate(chat.turns):
            if len(row.messages) == 2*n:
                row.messages.extend([Message(position=2*n, role="user"),
                                     Message(position=2*n+1, role="assistant")])
            user, answer = row.messages[2*n:2*n+2]
            user.mode = answer.mode = turn.mode
            user.body, answer.body = turn.question, turn.answer
            existing = [(c.ordinal, c.page, c.excerpt) for c in answer.citations]
            wanted = [(s.id, s.page, s.text) for s in turn.sources]
            if existing == wanted:
                continue
            if chunk_map is None:
                chunks = row.document.chunks if row.document else []
                chunk_map = {(c.ordinal, c.page, c.body):c for c in chunks}
            if existing:
                answer.citations.clear()
                session.flush()
            for i, ref in enumerate(wanted):
                answer.citations.append(Citation(position=i, chunk=chunk_map.get(ref),
                    ordinal=ref[0], page=ref[1], excerpt=ref[2]))
    for removed in previous.values():
        session.delete(removed)
    session.flush()
