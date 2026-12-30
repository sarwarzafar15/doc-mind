import os

import unittest
from contextlib import contextmanager
from unittest.mock import patch
from uuid import uuid4

from fastapi.testclient import TestClient
from app.main import app
from app import history, routes


import json
import numpy as np
from sqlalchemy import create_engine, event, text, select, func
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool
from app.database import upgrade
from app import search
from app.models import Base, Chunk, Message, Citation

from tests.test_rag import Fake


class Model(Fake):
    def vector(self, text):
        return np.pad(super().vector(text), (0, 382))


def memory():
    db = create_engine("sqlite://", poolclass=StaticPool, connect_args={"check_same_thread":False})
    event.listen(db, "connect", lambda c, _: c.execute("PRAGMA foreign_keys=ON"))
    return db


class HistoryTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.dict(routes.traffic, clear=True))
        self.client = TestClient(app)
        self.a = {"Authorization": "Bearer " + os.urandom(32).hex()}
        self.b = {"Authorization": "Bearer " + os.urandom(32).hex()}
        self.chat = dict(id=str(uuid4()), title="Pilot", updated=100, turns=[],
                         doc=dict(name="brief.txt", sections=[dict(text="Willow")],
                                  handle="x"*43, chunks=1, bytes=6))
        self.model = Model()
        self.enterContext(patch("app.rag.encoder", return_value=self.model))
        self.db = memory()
        self.addCleanup(self.db.dispose)
        upgrade(self.db)

        @contextmanager
        def transaction():
            with Session(self.db) as session, session.begin():
                yield session

        self.enterContext(patch.object(history, "transaction", transaction))
        self.enterContext(patch.object(search, "transaction", transaction))

    def test_workspace(self):
        self.roundtrip()

    def roundtrip(self):
        def read(headers):
            return self.client.post("/history/load", headers=headers, json={}).json()

        def write(revision, chats):
            return self.client.post("/history/save", headers=self.a,
                                    json=dict(revision=revision, chats=chats))

        self.assertEqual(read(self.a), dict(revision=0, chats=[]))
        self.assertEqual(write(0, [self.chat]).json(), {"revision": 1})
        self.assertEqual(read(self.b)["chats"], [])
        self.assertEqual(write(0, []).status_code, 409)
        self.assertEqual(read(self.a)["chats"], [self.chat])
        self.chat["title"] = "Renamed"
        self.assertEqual(write(1, [self.chat]).status_code, 200)
        self.assertEqual(write(1, []).status_code, 409)
        self.assertEqual(read(self.a)["chats"][0]["title"], "Renamed")
        self.assertEqual(write(2, []).status_code, 200)
        self.assertEqual(read(self.a)["chats"], [])

    def test_patch_preserves_untouched_chat(self):
        a = self.chat
        b = dict(a, id=str(uuid4()), title="Second")
        def change(revision, order, chats, removed):
            return self.client.post("/history/patch", headers=self.a,
                json=dict(revision=revision,order=order,chats=chats,removed=removed))
        order = [a["id"], b["id"]]
        self.assertEqual(change(0,order,[a,b],[]).status_code,200)
        b["title"]="Renamed"
        self.assertEqual(change(1,order[::-1],[b],[]).status_code,200)
        self.assertEqual(change(2,[b["id"]],[],[]).status_code,409)
        self.assertEqual(self.client.post("/history/load",json={},headers=self.a).json()["chats"],[b,a])
        self.assertEqual(change(2,[a["id"]],[],[b["id"]]).status_code,200)
        self.assertEqual(self.client.post("/history/load",json={},headers=self.a).json()["chats"],[a])

    def test_missing_token(self):
        self.assertEqual(self.client.post("/history/load", json={}).status_code, 401)

    def test_invalid_payload(self):
        response = self.client.post("/history/save", headers=self.a,
                                    json={"revision":0, "chats":[self.chat, self.chat]})
        self.assertEqual(response.status_code, 422)
        self.assertNotIn("Willow", response.text)

    def seed(self, db):
        self.chat["turns"] = [dict(question="Where?", answer="Here [1]", mode="ask",
                                   sources=[dict(id=1,text="Willow")])]
        with db.begin() as conn:
            conn.execute(text("CREATE TABLE docmind_history(owner_hash TEXT PRIMARY KEY, "
                              "revision BIGINT, chats TEXT)"))
            conn.execute(text("INSERT INTO docmind_history VALUES (:k, 7, :doc)"),
                         {"k":history.owner(self.a["Authorization"]), "doc":json.dumps([self.chat])})

    def test_migrate_update_delete(self):
        self.db = memory()
        self.addCleanup(self.db.dispose)
        self.seed(self.db)
        upgrade(self.db)
        upgrade(self.db)
        def read():
            return self.client.post("/history/load", headers=self.a,json={}).json()
        def write(rev, chats):
            return self.client.post("/history/save", headers=self.a,
                                    json=dict(revision=rev,chats=chats))
        self.assertEqual(read(),dict(revision=7,chats=[self.chat]))
        with Session(self.db) as db:
            link = db.scalar(select(Citation))
            self.assertEqual(link.chunk.body, "Willow")
            self.assertEqual(db.scalar(select(func.count()).select_from(Message)),2)
            chunk_id = link.chunk_id
        with patch.object(self.model, "vector", side_effect=AssertionError):
            self.chat["turns"][0]["answer"]="Updated [1]"
            self.chat["title"]="Changed"
            self.assertEqual(write(7,[self.chat]).status_code,200)
            self.assertEqual(read()["chats"],[self.chat])
        with Session(self.db) as db:
            self.assertEqual(db.scalar(select(Chunk.id)),chunk_id)
        self.assertEqual(write(8,[]).status_code,200)
        with Session(self.db) as db:
            for table in Base.metadata.sorted_tables:
                if table.name != "workspaces":
                    self.assertEqual(db.scalar(select(func.count()).select_from(table)),0)

    def test_failed_migration_preserves_original(self):
        db = memory()
        self.addCleanup(db.dispose)
        self.seed(db)
        with patch.object(self.model,"vector",side_effect=RuntimeError("unavailable")):
            with self.assertRaises(RuntimeError):
                upgrade(db)
        with db.connect() as conn:
            self.assertEqual(conn.scalar(text("SELECT revision FROM docmind_history")),7)
            self.assertFalse(conn.scalar(text("SELECT count(*) FROM sqlite_master WHERE name='messages'")))
        upgrade(db)

    def test_handle_cannot_cross_profiles(self):
        c=self.client
        r=c.post("/upload",headers=self.a,files={"file":("a.txt",b"Willow")})
        query=dict(handle=r.json()["handle"],question="where?")
        self.assertEqual(c.post("/chat",headers=self.b,json=query).status_code,410)
        self.assertEqual(c.post("/chat",json=query).status_code,410)

    @unittest.skipUnless(os.getenv("TEST_DATABASE_URL"), "Requires disposable PostgreSQL")
    def test_postgres(self):
        url=os.environ["TEST_DATABASE_URL"].replace("postgresql://","postgresql+psycopg://",1)
        self.db=create_engine(url,hide_parameters=True)
        self.addCleanup(self.db.dispose)
        self.seed(self.db)
        upgrade(self.db)
        with patch("app.search.encoder",return_value=self.model):
            idx=search.saved_index(history.owner(self.a["Authorization"]),self.chat["id"],"x"*43)
            self.assertEqual(idx.search("Willow")[0]["text"],"Willow")
            self.assertIsNone(search.saved_index(history.owner(self.b["Authorization"]),
                                                self.chat["id"],"x"*43))
        self.a={"Authorization":"Bearer "+os.urandom(32).hex()}
        self.roundtrip()


class OutageTests(unittest.TestCase):
    @patch("app.database.initialized", side_effect=RuntimeError("sensitive"))
    def test_outage(self, _):
        result = TestClient(app).post("/history/load", json={},
                                     headers={"Authorization":"Bearer "+"a"*64})
        self.assertEqual(result.status_code, 503)
        self.assertNotIn("sensitive", result.text)
