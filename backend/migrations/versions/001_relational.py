"""Create relational history and import pre-upgrade snapshots atomically."""
import json

from alembic import op
from sqlalchemy import inspect, text
from sqlalchemy.orm import Session

from app.contracts import Snapshot
from app.models import Base, Workspace
from app.repository import rows, serialize, sync

revision = "001_relational"
down_revision = None


def upgrade():
    conn = op.get_bind()
    postgres = conn.dialect.name == "postgresql"
    if postgres:
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
    Base.metadata.create_all(conn, checkfirst=False)
    if not inspect(conn).has_table("docmind_history"):
        return
    if postgres:
        conn.execute(text("LOCK TABLE docmind_history IN SHARE MODE"))
    keys = conn.scalars(text("SELECT owner_hash FROM docmind_history")).all()
    for key in keys:
        record = conn.execute(text("SELECT revision, chats FROM docmind_history "
                                   "WHERE owner_hash=:key"), {"key":key}).one()
        snapshot = Snapshot(revision=record.revision, chats=json.loads(record.chats))
        with Session(bind=conn, join_transaction_mode="rollback_only") as session:
            session.add(Workspace(owner_hash=key, revision=snapshot.revision))
            session.flush()
            sync(session, key, snapshot.chats)
            session.expire_all()
            restored = [serialize(r) for r in rows(session, key)]
            expected = snapshot.model_dump(mode="json", exclude_none=True)["chats"]
            if restored != expected:
                raise RuntimeError("Legacy snapshot failed verification")
            if postgres:
                # Validate pgvector dimensions and the cosine operator before commit.
                distance = session.scalar(text(
                    "SELECT max(k.embedding <=> k.embedding) FROM document_chunks k "
                    "JOIN documents d ON d.id=k.document_id "
                    "JOIN conversations c ON c.id=d.conversation_id "
                    "WHERE c.owner_hash=:key"), {"key":key})
                if distance is not None and not abs(distance) < 0.0001:
                    raise RuntimeError("Vector verification failed")
            session.commit()


def downgrade():
    raise RuntimeError("Unsafe rollback. Restore a verified backup instead.")
