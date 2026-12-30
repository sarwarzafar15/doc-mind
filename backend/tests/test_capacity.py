import unittest
from concurrent.futures import ThreadPoolExecutor
from threading import Event, BoundedSemaphore
from unittest.mock import patch

from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.main import app
from app.routes import limited
from tests.test_rag import Fake


class CapacityTests(unittest.TestCase):
    @patch("app.rag.encoder", return_value=Fake())
    def test_question_during_summary(self, _):
        started, release = Event(), Event()

        def provider(task, evidence, history=()):
            if task.startswith("Summarize"):
                started.set()
                if not release.wait(6):
                    raise AssertionError("Query blocked by summary")
            return "Synthetic [1]"

        client = TestClient(app)
        handle = client.post("/upload", files={"file": ("brief.txt", b"cat")}).json()["handle"]
        with patch("app.rag.generate", side_effect=provider), ThreadPoolExecutor(1) as pool:
            summary = pool.submit(client.post, "/chat", json=dict(handle=handle, mode="summary"))
            try:
                self.assertTrue(started.wait(3))
                answer = client.post("/chat", json=dict(handle=handle, question="cat?"))
                self.assertEqual(answer.status_code, 200)
                self.assertTrue(answer.json()["sources"])
            finally:
                release.set()
            self.assertEqual(summary.result().status_code, 200)

    @patch("app.rag.QUEUE_WAIT", 0.01)
    def test_saturation_and_release_after_error(self):
        slots = BoundedSemaphore(1)
        with slots, self.assertRaises(HTTPException) as err:
            limited(slots, int, "1")
        self.assertEqual(err.exception.status_code, 503)
        self.assertEqual(err.exception.headers["Retry-After"], "5")
        with self.assertRaises(HTTPException):
            limited(slots, int, "invalid")
        self.assertEqual(limited(slots, int, "2"), 2)
