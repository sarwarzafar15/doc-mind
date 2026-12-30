import re
import unittest
from unittest.mock import patch, Mock
import numpy as np
from fastapi.testclient import TestClient

from app.main import app
from app.rag import EMPTY, Index, grounded, generate, respond
from app.routes import Query
from app.documents import Document
from fastapi import HTTPException


class Fake:
    def offsets(self, text):
        return [m.span() for m in re.finditer(r"\S+", text)]

    def vector(self, text):
        return np.array([1., 0.] if "cat" in text else [0., 1.])


@patch("app.rag.encoder", return_value=Fake())
class Pipeline(unittest.TestCase):
    def test_overlap_and_sources(self, _):
        index = Index(Document(sections=[dict(text=" ".join(map(str, range(260))), page=1),
                                         dict(text="cat", page=3)]))
        self.assertEqual(index.chunks[1]["text"].split()[0], "180")
        self.assertEqual(index.search("cat")[0]["page"], 3)
        self.assertEqual(grounded("bad [8]", index.chunks)["answer"], EMPTY)

    @patch("app.rag.generate", side_effect=["one [1]", "two [17]", "both [1] [17]"])
    def test_summary(self, gen, _):
        index = Index(Document(sections=[dict(text="brief")] * 17))
        result = respond(index, Query(handle="a"*43, mode="summary"))
        self.assertEqual(len(result["sources"]), 2)
        self.assertEqual(gen.call_count, 3)

    @patch("app.rag.generate", return_value="Answer [1]")
    def test_isolation_restore(self, gen, _):
        c = TestClient(app)
        a, b = [c.post("/upload", files={"file": ("demo.txt", data)}).json()
                for data in (b"cat", b"dog")]
        def ask(doc):
            return c.post("/chat", json=dict(handle=doc["handle"], question="animal?"))
        self.assertEqual(ask(a).json()["sources"][0]["text"], "cat")
        c.post("/forget", json={"handle": a["handle"]})
        self.assertEqual(ask(a).status_code, 410)
        self.assertEqual(ask(b).json()["sources"][0]["text"], "dog")
        restored = c.post("/restore", json=dict(sections=a["sections"])).json()
        self.assertEqual(ask(restored).json()["sources"][0]["text"], "cat")

    @patch.dict("os.environ", GEMINI_API_KEY="synthetic")
    @patch("app.rag.httpx.post", return_value=Mock(status_code=429))
    def test_quota(self, post, _):
        with self.assertRaises(HTTPException) as ctx:
            generate("question", [])
        self.assertEqual(ctx.exception.status_code, 429)

    @patch.dict("os.environ", GEMINI_API_KEY="synthetic", GEMINI_MODEL="gemini-3.1-flash-lite")
    @patch("app.rag.httpx.post")
    def test_gemini(self, post, _):
        post.return_value.json.return_value = {"choices": [{"message": {"content": "Pilot [1]"}}]}
        self.assertEqual(generate("question", []), "Pilot [1]")
        self.assertEqual(post.call_args.args[0], "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions")
        self.assertEqual(post.call_args.kwargs["headers"]["Authorization"], "Bearer synthetic")
        self.assertEqual(post.call_args.kwargs["json"]["model"], "gemini-3.1-flash-lite")
