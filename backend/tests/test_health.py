import unittest
from fastapi.testclient import TestClient
from app.main import app, origins


class HealthTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_health_contract(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok", "service": "docmind"})

    def test_allowed_origin(self):
        origin = origins.split(",")[0].strip().rstrip("/")
        response = self.client.get("/health", headers={"Origin": origin})
        self.assertEqual(response.headers["access-control-allow-origin"], origin)

    def test_unknown_origin(self):
        response = self.client.get("/health", headers={"Origin": "https://unknown.invalid"})
        self.assertNotIn("access-control-allow-origin", response.headers)
