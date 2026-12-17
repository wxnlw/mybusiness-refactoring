import json
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

from pydantic import BaseModel, SecretStr, ValidationError

from app.ai.client import CheckUnavailable, DeepSeekClient
from app.ai.demo import DemoResponder
from app.diagnostic.schemas import FreeScores
from app.learning.assessment import CheckDecision
from app.learning.schemas import Hint
from app.projects.bootstrap import ProjectPrefill
from app.projects.schemas import Recommendations


class UnknownResult(BaseModel):
    required: str


class DemoResponderTests(unittest.TestCase):
    def test_free_scores_use_nonblank_answers(self):
        data = json.dumps([{"id": "a", "answer": " yes "}, {"id": "b", "answer": "  "}])
        self.assertEqual(DemoResponder.respond(data, FreeScores).scores, {"a": True, "b": False})

    def test_short_answer_is_rejected_after_trimming(self):
        result = DemoResponder.respond(json.dumps({"answer": " " + "x" * 19 + " "}), CheckDecision)
        self.assertFalse(result.accepted)
        self.assertTrue(result.remarks)

    def test_twenty_characters_are_accepted(self):
        result = DemoResponder.respond(json.dumps({"answer": "x" * 20}), CheckDecision)
        self.assertTrue(result.accepted)
        self.assertEqual(result.remarks, [])

    def test_hint_validates_against_schema(self):
        self.assertTrue(DemoResponder.respond("{}", Hint).hint)

    def test_recommendations_preserve_order_and_limit_to_three(self):
        ids = [str(uuid4()) for _ in range(5)]
        result = DemoResponder.respond(json.dumps({"mentors": [{"mentor_id": id_} for id_ in ids]}), Recommendations)
        self.assertEqual([str(item.mentor_id) for item in result.recommendations], ids[:3])
        self.assertTrue(all(item.reason for item in result.recommendations))

    def test_prefill_truncates_audience_and_leaves_other_fields_empty(self):
        result = DemoResponder.respond(json.dumps({"answer": "x" * 250}), ProjectPrefill)
        self.assertEqual(result.audience, "x" * 200)
        self.assertTrue(result.title)
        self.assertIsNone(result.problem)
        self.assertIsNone(result.mentor_request)

    def test_empty_prefill_answer_has_no_audience(self):
        self.assertIsNone(DemoResponder.respond("{}", ProjectPrefill).audience)

    def test_unknown_schema_is_still_validated(self):
        with self.assertRaises(ValidationError):
            DemoResponder.respond("{}", UnknownResult)

    def test_invalid_json_propagates(self):
        with self.assertRaises(json.JSONDecodeError):
            DemoResponder.respond("not json", Hint)


class DemoFallbackTests(unittest.IsolatedAsyncioTestCase):
    def make_client(self, local_demo_mode):
        settings = SimpleNamespace(deepseek_api_key=SecretStr(""), local_demo_mode=local_demo_mode)
        with (
            patch("app.ai.client.get_settings", return_value=settings),
            patch("app.ai.client.AsyncOpenAI") as network,
        ):
            client = DeepSeekClient()
        network.assert_not_called()
        self.assertIsNone(client.client)
        return client

    async def test_local_mode_uses_demo_without_network(self):
        client = self.make_client(True)
        result = await client.complete("instructions", "{}", Hint)
        self.assertIsInstance(result, Hint)

    async def test_missing_credentials_outside_demo_are_unavailable(self):
        client = self.make_client(False)
        with self.assertRaisesRegex(CheckUnavailable, "credentials are missing"):
            await client.complete("instructions", "{}", Hint)
