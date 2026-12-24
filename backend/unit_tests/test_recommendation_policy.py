"""Recommendation ordering and response filtering characterization (fake DB/AI)."""

import json
import unittest
from contextlib import asynccontextmanager
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch
from uuid import UUID, uuid4

from app.projects import service
from app.projects.schemas import Recommendations


class Mentor:
    def __init__(self, key, score, name=None):
        self.id = UUID(int=key)
        self.score = score
        self.name = name or f"mentor-{key}"
        self.headline = "Опытный наставник"
        self.industry_codes = ["food_service"]
        self.project_stage_codes = ["idea"]
        self.help_topics = ["Проверка спроса"]
        self.active = True

    def match_score(self, questionnaire):
        return self.score


class DB:
    def __init__(self, mentors):
        self.mentors = mentors
        self.transaction_closed = False

    @asynccontextmanager
    async def begin(self):
        try:
            yield
        finally:
            self.transaction_closed = True

    async def scalars(self, statement):
        return self.mentors


def project():
    return SimpleNamespace(
        id=uuid4(), user_id=uuid4(), mentor_id=None, archived_at=None,
        title="Проект", industry="food_service", stage="idea", project_audience="startup",
        audience="Студенты", problem="Очередь", solution_benefit="Быстрая выдача",
        mentor_request="Проверить спрос", questionnaire_version=1,
    )


class AI:
    def __init__(self, result):
        self.result = result
        self.complete = AsyncMock(return_value=result)


class RecommendationTests(unittest.IsolatedAsyncioTestCase):
    async def invoke(self, mentors, answer):
        async def owned(*args, **kwargs):
            return project()

        db = DB(mentors)
        ai = AI(answer)
        async def complete(*args):
            self.assertTrue(db.transaction_closed)
            return answer

        ai.complete.side_effect = complete
        with (
            patch.object(service, "get_owned", owned),
            patch.object(service, "update", lambda *args: None),
            patch.object(service, "require_mutable", lambda *args: None),
            patch.object(service, "require_complete", lambda *args: None),
        ):
            result = await service.recommend(
                None, None, SimpleNamespace(user_id=uuid4()), db, ai
            )
        return result, ai

    async def test_score_order_is_descending(self):
        mentors = [Mentor(1, 1), Mentor(2, 9), Mentor(3, 4)]
        result, ai = await self.invoke(mentors, Recommendations(recommendations=[]))
        self.assertEqual([UUID(row["mentor_id"]).int for row in json.loads(ai.complete.await_args.args[1])["mentors"]], [2, 3, 1])
        self.assertEqual(result.recommendations, [])

    async def test_score_ties_sort_by_casefolded_name_then_uuid(self):
        mentors = [Mentor(3, 1, "beta"), Mentor(2, 1, "Alpha"), Mentor(1, 1, "alpha")]
        _, ai = await self.invoke(mentors, Recommendations(recommendations=[]))
        self.assertEqual([UUID(row["mentor_id"]).int for row in json.loads(ai.complete.await_args.args[1])["mentors"]], [1, 2, 3])

    async def test_all_zero_scores_keep_the_name_and_uuid_order(self):
        mentors = [Mentor(3, 0), Mentor(1, 0), Mentor(2, 0)]
        _, ai = await self.invoke(mentors, Recommendations(recommendations=[]))
        self.assertEqual([UUID(row["mentor_id"]).int for row in json.loads(ai.complete.await_args.args[1])["mentors"]], [1, 2, 3])

    async def test_empty_active_mentor_list_skips_ai_call(self):
        result, ai = await self.invoke([], Recommendations(recommendations=[]))
        self.assertEqual(result.recommendations, [])
        ai.complete.assert_not_awaited()

    async def test_response_preserves_ai_order_when_all_ids_are_valid(self):
        mentors = [Mentor(1, 9), Mentor(2, 8), Mentor(3, 7)]
        answer = Recommendations(recommendations=[
            {"mentor_id": UUID(int=3), "reason": "Третий"},
            {"mentor_id": UUID(int=1), "reason": "Первый"},
        ])
        result, _ = await self.invoke(mentors, answer)
        self.assertEqual([item.mentor_id.int for item in result.recommendations], [3, 1])

    async def test_response_drops_unknown_mentor_ids(self):
        mentors = [Mentor(1, 1)]
        answer = Recommendations(recommendations=[
            {"mentor_id": UUID(int=99), "reason": "Нет"},
            {"mentor_id": UUID(int=1), "reason": "Да"},
        ])
        result, _ = await self.invoke(mentors, answer)
        self.assertEqual([item.mentor_id.int for item in result.recommendations], [1])

    async def test_duplicate_valid_id_keeps_first_item_and_reason(self):
        mentor = Mentor(1, 1)
        answer = Recommendations(recommendations=[
            {"mentor_id": mentor.id, "reason": "Первая причина"},
            {"mentor_id": mentor.id, "reason": "Повторная причина"},
        ])
        result, _ = await self.invoke([mentor], answer)
        self.assertEqual(len(result.recommendations), 1)
        self.assertEqual(result.recommendations[0].reason, "Первая причина")

    async def test_response_keeps_first_three_unique_valid_ids_in_ai_order(self):
        mentors = [Mentor(i, 1) for i in range(1, 5)]
        answer = Recommendations(recommendations=[
            {"mentor_id": UUID(int=i), "reason": str(i)} for i in [4, 3, 2, 1]
        ])
        result, _ = await self.invoke(mentors, answer)
        self.assertEqual([item.mentor_id.int for item in result.recommendations], [4, 3, 2])


if __name__ == "__main__":
    unittest.main()
