"""Characterization tests for diagnostic scoring (fake AI, no database/network)."""

import json
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock

from app.ai.client import CheckUnavailable
from app.diagnostic.service import score_answers


def question(question_id, track, kind, *, answer_key=None, prompt=None, criteria=None):
    return SimpleNamespace(
        id=question_id, track_id=track, type=kind, answer_key=answer_key,
        prompt=prompt or f"Prompt {question_id}", criteria=criteria or [f"Criterion {question_id}"],
    )


class FakeAI:
    def __init__(self, scores):
        self.result = SimpleNamespace(scores=scores)
        self.complete = AsyncMock(return_value=self.result)


class ScoreAnswersTests(unittest.IsolatedAsyncioTestCase):
    async def test_all_closed_answers_correct_increment_their_track_scores(self):
        questions = [question("q1", "a", "choice", answer_key="yes"),
                     question("q2", "a", "matching", answer_key={"l": "r"}),
                     question("q3", "b", "choice", answer_key="ok")]
        ai = FakeAI({})

        result = await score_answers(ai, questions, {"q1": "yes", "q2": {"l": "r"}, "q3": "ok"})

        self.assertEqual(result, {"a": 2, "b": 1})
        ai.complete.assert_awaited_once()
        self.assertEqual(json.loads(ai.complete.await_args.args[1]), [])

    async def test_wrong_closed_answers_do_not_increment_scores(self):
        questions = [question("q1", "a", "choice", answer_key="yes"),
                     question("q2", "b", "matching", answer_key={"l": "r"})]
        ai = FakeAI({})

        result = await score_answers(ai, questions, {"q1": "no", "q2": {"l": "x"}})

        self.assertEqual(result, {"a": 0, "b": 0})

    async def test_empty_question_list_still_calls_ai_with_empty_payload(self):
        ai = FakeAI({})

        result = await score_answers(ai, [], {})

        self.assertEqual(result, {})
        self.assertEqual(json.loads(ai.complete.await_args.args[1]), [])

    async def test_free_answer_payload_preserves_prompt_criteria_example_and_answer(self):
        item = question("diag-idea-free", "idea", "free", prompt="Describe a test", criteria=["specific", "measurable"])
        ai = FakeAI({item.id: True})

        result = await score_answers(ai, [item], {item.id: "Talk to three students"})

        payload = json.loads(ai.complete.await_args.args[1])
        self.assertEqual(payload, [{
            "id": item.id, "prompt": "Describe a test", "criteria": ["specific", "measurable"],
            "reference_answer": "На большой перемене у буфета корпуса Б спрошу трёх студентов, которые ушли из очереди. "
            "Вопрос: «Что вы сделали в последний раз, когда у буфета была очередь?»",
            "answer": "Talk to three students",
        }])
        self.assertEqual(result, {"idea": 1})
        self.assertEqual(ai.complete.await_args.args[2].__name__, "FreeScores")

    async def test_free_question_without_reference_example_sends_null_example(self):
        item = question("unlisted-free", "sales", "free")
        ai = FakeAI({item.id: False})

        result = await score_answers(ai, [item], {item.id: "Answer"})

        self.assertIsNone(json.loads(ai.complete.await_args.args[1])[0]["reference_answer"])
        self.assertEqual(result, {"sales": 0})

    async def test_correct_free_answer_adds_one_point_after_closed_scoring(self):
        questions = [question("closed", "track", "choice", answer_key="yes"),
                     question("free", "track", "free")]
        ai = FakeAI({"free": True})

        result = await score_answers(ai, questions, {"closed": "yes", "free": "Good answer"})

        self.assertEqual(result, {"track": 2})

    async def test_incorrect_free_answer_leaves_closed_score_unchanged(self):
        questions = [question("closed", "track", "choice", answer_key="yes"),
                     question("free", "track", "free")]
        ai = FakeAI({"free": False})

        result = await score_answers(ai, questions, {"closed": "yes", "free": "Weak answer"})

        self.assertEqual(result, {"track": 1})

    async def test_missing_free_question_id_in_ai_result_is_rejected(self):
        questions = [question("free-1", "track", "free"), question("free-2", "track", "free")]
        ai = FakeAI({"free-1": True})

        with self.assertRaisesRegex(CheckUnavailable, "неверный набор ID"):
            await score_answers(ai, questions, {"free-1": "a", "free-2": "b"})

    async def test_extra_free_question_id_in_ai_result_is_rejected(self):
        item = question("free-1", "track", "free")
        ai = FakeAI({"free-1": True, "unexpected": True})

        with self.assertRaisesRegex(CheckUnavailable, "неверный набор ID"):
            await score_answers(ai, [item], {item.id: "a"})

    async def test_ai_error_is_propagated_without_score_merge(self):
        item = question("free-1", "track", "free")
        ai = FakeAI({})
        ai.complete.side_effect = CheckUnavailable("provider unavailable")

        with self.assertRaisesRegex(CheckUnavailable, "provider unavailable"):
            await score_answers(ai, [item], {item.id: "a"})

    async def test_ai_request_uses_instructions_and_json_schema_response_type(self):
        item = question("free-1", "track", "free")
        ai = FakeAI({item.id: False})

        await score_answers(ai, [item], {item.id: "answer"})

        instructions, data, result_type = ai.complete.await_args.args
        self.assertIn("критериям", instructions)
        self.assertIn("scores", instructions)
        self.assertIsInstance(data, str)
        self.assertEqual(result_type.__name__, "FreeScores")


if __name__ == "__main__":
    unittest.main()
