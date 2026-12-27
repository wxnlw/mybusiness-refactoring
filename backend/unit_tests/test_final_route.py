import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch
from uuid import uuid4

from app.audience import Audience
from app.learning import progress as p


class FinalRouteTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.db = Mock(get=AsyncMock(return_value=None), execute=AsyncMock())
        self.user = uuid4()
        self.route = p.Route(
            [SimpleNamespace(id=i) for i in "abc"], {i: [] for i in "abc"}, set(), set(), {}
        )
        self.project = AsyncMock(return_value=uuid4())
        for name, value in (
            ("ensure_first_project", self.project),
            ("get_route", AsyncMock(return_value=self.route)),
        ):
            self.enterContext(patch.object(p, name, value))

    async def finish(self, rows):
        self.db.execute.return_value = Mock(all=Mock(return_value=rows))
        await p.finish_if_ready(self.db, self.user, Audience.STUDENT)

    async def test_latest_field_wins_and_raw_value_survives(self):
        await self.finish(
            [
                ("succeeded", {"title": "A", "industry": "IT"}),
                ("failed", None),
                ("succeeded", {"title": " B "}),
            ]
        )
        record = self.db.add.call_args.args[0]
        self.assertEqual(record.project_prefill, {"industry": "IT", "title": " B "})
        self.assertEqual(self.project.call_args.kwargs["project_prefill"].title, "B")
        self.assertEqual(record.first_project_id, self.project.return_value)

    async def test_empty_fields_still_complete(self):
        await self.finish([("failed", None)] * 3)
        self.assertEqual(self.db.add.call_args.args[0].project_prefill, {})

    async def test_pending_or_missing_final(self):
        for rows in ([("checking", None)] * 3, [("succeeded", {})] * 2):
            await self.finish(rows)
        self.project.assert_not_awaited()

    async def test_required_step_blocks_completion(self):
        self.route.steps["a"] = [SimpleNamespace(id="missing")]
        await self.finish([])
        self.db.execute.assert_not_awaited()

    async def test_wrong_track_count(self):
        self.route.tracks.pop()
        await self.finish([])
        self.db.execute.assert_not_awaited()

    async def test_no_second_project(self):
        self.db.get.return_value = object()
        await self.finish([])
        self.project.assert_not_awaited()
        self.db.add.assert_not_called()
