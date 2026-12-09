import unittest
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.http_middleware import RateLimitMiddleware


class RateLimitTests(unittest.TestCase):
    def test_chat_returns_429_after_limit(self):
        app = FastAPI()
        handled_requests = []

        @app.post("/chat")
        def chat():
            handled_requests.append(True)
            return {"ok": True}

        app.add_middleware(RateLimitMiddleware)

        with patch.dict("os.environ", {"CHAT_RATE_LIMIT_PER_MINUTE": "2"}):
            with TestClient(app) as client:
                self.assertEqual(client.post("/chat").status_code, 200)
                self.assertEqual(client.post("/chat").status_code, 200)
                blocked = client.post("/chat")

        self.assertEqual(blocked.status_code, 429)
        self.assertIn("Retry-After", blocked.headers)
        self.assertGreater(int(blocked.headers["Retry-After"]), 0)
        self.assertEqual(len(handled_requests), 2)