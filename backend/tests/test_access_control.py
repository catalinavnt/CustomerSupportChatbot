import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base
from app.models.database_models import Conversation, Order, User
from app.services.auth_service import create_access_token, hash_password


with patch.object(Base.metadata, "create_all"):
    from app.main import app, get_db


class AccessControlTests(unittest.TestCase):
    def setUp(self):
        engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        self.addCleanup(engine.dispose)
        Base.metadata.create_all(bind=engine)
        sessions = sessionmaker(bind=engine)
        self.alex_password = "test-password-only"

        with sessions.begin() as db:
            db.add_all([
                User(
                    id=1,
                    email="alex@example.com",
                    password_hash=hash_password(self.alex_password),
                ),
                User(id=2, email="sam@example.com", password_hash="unused"),
            ])
            db.flush()

            db.add_all([
                Conversation(id=10, user_id=1),
                Conversation(id=20, user_id=2),
                Order(
                    id=12345, user_id=1, status="shipped",
                    carrier="Carrier A", estimated_delivery="2 days",
                    can_cancel=False,
                ),
                Order(
                    id=54321, user_id=2, status="processing",
                    carrier="Carrier B", estimated_delivery="3 days",
                    can_cancel=True,
                ),
            ])

        def get_test_db():
            with sessions() as db:
                yield db

        self.enterContext(patch.dict(app.dependency_overrides, {get_db: get_test_db}))
        self.client = self.enterContext(TestClient(app))
        self.alex_headers = {"Authorization": f"Bearer {create_access_token(1)}"}

    def test_guest_conversation_is_transferred_on_login(self):
        guest_session_id = "00000000-0000-4000-8000-000000000001"
        question = "What is your return policy?"
        answer = "You can return items within 30 days."

        with (
            patch("app.main.classify_intent", return_value={"intent": "knowledge"}),
            patch(
                "app.main.generate_rag_response",
                return_value={"response": answer, "sources": ["returns.md"]},
            ),
        ):
            guest_chat = self.client.post(
                "/chat",
                json={"message": question, "guest_session_id": guest_session_id},
            )

        self.assertEqual(guest_chat.status_code, 200, guest_chat.text)
        conversation_id = guest_chat.json()["conversation_id"]
        self.assertIsNotNone(conversation_id)
        history_url = f"/conversations/{conversation_id}/messages"

        before_login = self.client.get(history_url, headers=self.alex_headers)
        self.assertEqual(before_login.status_code, 404, before_login.text)

        login = self.client.post(
            "/auth/login",
            json={
                "email": "alex@example.com",
                "password": self.alex_password,
                "guest_session_id": guest_session_id,
            },
        )

        self.assertEqual(login.status_code, 200, login.text)
        self.assertEqual(login.json()["conversation_id"], conversation_id)

        token = login.json()["access_token"]
        history = self.client.get(
            history_url,
            headers={"Authorization": f"Bearer {token}"},
        )

        self.assertEqual(history.status_code, 200, history.text)
        self.assertEqual(
            [message["text"] for message in history.json()],
            [question, answer],
        )

    def test_alex_can_look_up_own_order_only(self):
        with (
            patch("app.main.classify_intent", return_value={"intent": "order_status"}),
            patch(
                "app.main.generate_order_response",
                side_effect=lambda question, order_id, order: order.carrier,
            ) as generate,
        ):
            other = self.client.post(
                "/chat",
                json={"message": "Where is order #54321?"},
                headers=self.alex_headers,
            )
            self.assertEqual(other.status_code, 200)
            self.assertEqual(other.json()["response"], "I couldn't find that order.")
            generate.assert_not_called()

            own = self.client.post(
                "/chat",
                json={"message": "Where is order #12345?"},
                headers=self.alex_headers,
            )
            self.assertEqual(own.status_code, 200)
            self.assertEqual(own.json()["response"], "Carrier A")
            generate.assert_called_once()

    def test_alex_can_read_own_conversation_only(self):
        own = self.client.get("/conversations/10/messages", headers=self.alex_headers)
        other = self.client.get("/conversations/20/messages", headers=self.alex_headers)

        self.assertEqual(own.status_code, 200)
        self.assertEqual(other.status_code, 404)