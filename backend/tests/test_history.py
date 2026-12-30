import os
import sqlite3
import unittest
from contextlib import contextmanager
from unittest.mock import patch
from uuid import uuid4

from fastapi.testclient import TestClient
from app.main import app
from app import history, routes


class LocalDB:
    def execute(self, sql, args):
        return self.db.execute(sql.replace("%s", "?"), args)

    def __init__(self):
        self.db = sqlite3.connect(":memory:", check_same_thread=False)
        self.db.execute(history.SCHEMA)

    @contextmanager
    def transaction(self):
        with self.db:
            yield self


class HistoryTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.dict(routes.traffic, clear=True))
        self.client = TestClient(app)
        self.a = {"Authorization": "Bearer " + os.urandom(32).hex()}
        self.b = {"Authorization": "Bearer " + os.urandom(32).hex()}
        self.chat = dict(id=str(uuid4()), title="Pilot", updated=100, turns=[],
                         doc=dict(name="brief.txt", sections=[dict(text="Willow")],
                                  handle="x"*43, chunks=1, bytes=6))
        db = LocalDB()
        self.addCleanup(db.db.close)
        self.enterContext(patch.object(history, "transaction", db.transaction))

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

    def test_missing_token(self):
        self.assertEqual(self.client.post("/history/load", json={}).status_code, 401)

    def test_invalid_payload(self):
        response = self.client.post("/history/save", headers=self.a,
                                    json={"revision":0, "chats":[self.chat, self.chat]})
        self.assertEqual(response.status_code, 422)
        self.assertNotIn("Willow", response.text)

    @unittest.skipUnless(os.getenv("TEST_DATABASE_URL"), "Requires test PostgreSQL")
    def test_postgres(self):
        import psycopg
        with patch.object(history, "connect", lambda: psycopg.connect(os.environ["TEST_DATABASE_URL"])), \
                patch.object(history, "transaction", real_transaction):
            self.roundtrip()


real_transaction = history.transaction


class OutageTests(unittest.TestCase):
    @patch.object(history, "connect", side_effect=RuntimeError("sensitive"))
    def test_outage(self, _):
        result = TestClient(app).post("/history/load", json={},
                                     headers={"Authorization":"Bearer "+"a"*64})
        self.assertEqual(result.status_code, 503)
        self.assertNotIn("sensitive", result.text)
