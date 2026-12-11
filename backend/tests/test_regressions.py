import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.database import Base
from app.services.intent_classifier import classify_intent
from app.services.query_rewriter import rewrite_query
from app.services.rag_service import generate_rag_response


with patch.object(Base.metadata, "create_all"):
    from app.main import app, get_db


class RegressionTests(unittest.TestCase):
    def test_conversation_history_requires_authentication(self):
        app.dependency_overrides[get_db] = lambda: None
        self.addCleanup(app.dependency_overrides.pop, get_db)

        with TestClient(app) as client:
            response = client.get("/conversations/1/messages")

        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.headers["WWW-Authenticate"], "Bearer")
        self.assertEqual(response.json(), {"detail": "Authentication required."})

    def test_intent_classifier_falls_back_on_invalid_output(self):
        for output in ("not JSON", "[]", "null", '{"intent": []}'):
            with self.subTest(output=output):
                with patch(
                    "app.services.intent_classifier.generate_response",
                    return_value=output,
                ):
                    result = classify_intent("Where is my order?")

                self.assertEqual(result, {"intent": "knowledge"})

    def test_intent_classifier_keeps_valid_intent(self):
        with patch(
            "app.services.intent_classifier.generate_response",
            return_value='{"intent": "order_status"}',
        ):
            result = classify_intent("Where is my order?")

        self.assertEqual(result, {"intent": "order_status"})

    def test_query_rewriter_falls_back_on_invalid_output(self):
        question = "How long does shipping take?"

        for output in (
            "not JSON",
            "[]",
            '{"queries": "shipping"}',
            '{"queries": [123]}',
            '{"queries": [" "]}',
        ):
            with self.subTest(output=output):
                with patch(
                    "app.services.query_rewriter.generate_response",
                    return_value=output,
                ):
                    result = rewrite_query(question)

                self.assertEqual(result, [question])

    def test_query_rewriter_trims_and_limits_queries(self):
        with patch(
            "app.services.query_rewriter.generate_response",
            return_value='{"queries": [" shipping ", "returns", "warranty", "products"]}',
        ):
            result = rewrite_query("Store policies")

        self.assertEqual(result, ["shipping", "returns", "warranty"])

    def test_rag_ranks_results_across_searches(self):
        first_results = [
            {"text": "Less relevant", "source": "shipping.md", "distance": 0.80}
        ]
        second_results = [
            {"text": "More relevant", "source": "returns.md", "distance": 0.20}
        ]

        with (
            patch(
                "app.services.rag_service.rewrite_query",
                return_value=["shipping", "returns"],
            ),
            patch(
                "app.services.rag_service.retrieve",
                side_effect=[first_results, second_results],
            ),
            patch(
                "app.services.rag_service.generate_response",
                return_value="Test answer [source: returns.md]",
            ),
        ):
            result = generate_rag_response("What is your return policy?")

        self.assertEqual(result["sources"], ["returns.md"])