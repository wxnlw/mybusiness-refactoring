import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch
from uuid import uuid4

from app.audience import Audience
from app.learning import service
from app.learning.models import Draft, Track
from app.learning.progress import Route


class LearningOutputTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.user_id = uuid4()
        self.step = SimpleNamespace(
            id='step', track_id='track', title='Урок', position=1, type='written',
            blocks=[{'type': 'text', 'text': 'Материал'}], prompt='Вопрос', options=None,
        )
        self.track = SimpleNamespace(
            id='track', audience='student', title='Трек', description='Цель',
            cover_url='/cover.webp', position=1,
        )
        self.route = Route([self.track], {'track': [self.step]}, set(), set(), {})

    def attempt(self, status='accepted', number=1):
        return SimpleNamespace(
            id=uuid4(), step_id='step', number=number, request_key=f'key-{number}',
            answer='Ответ', status=status, remarks=['Комментарий'], prefill_status=None,
        )

    async def both(self, draft=None, attempts=()):
        latest = attempts[0] if attempts else None
        single_db = SimpleNamespace(get=AsyncMock(return_value=draft), scalar=AsyncMock(return_value=latest))
        async def get(model, key):
            self.assertIs(model, Track)
            self.assertEqual(key, 'track')
            return self.track
        bundle_db = SimpleNamespace(
            get=AsyncMock(side_effect=get),
            scalars=AsyncMock(side_effect=[[draft] if draft else [], list(attempts)]),
        )
        with (
            patch.object(service, 'get_route', AsyncMock(return_value=self.route)),
            patch.object(service, 'step_audience', AsyncMock(return_value=Audience.STUDENT)),
        ):
            single = await service.step_out(single_db, self.user_id, self.step)
            bundle = await service.track_steps(bundle_db, self.user_id, 'track')
        self.assertEqual(single.model_dump(), bundle.lessons[0].model_dump())
        single_db.get.assert_awaited_once_with(Draft, (self.user_id, 'step'))
        self.assertEqual(bundle_db.scalars.await_count, 2)
        return single, bundle

    async def test_no_draft_or_attempt_has_explicit_nulls(self):
        single, _ = await self.both()
        self.assertIsNone(single.draft)
        self.assertIsNone(single.last_attempt)
        self.assertEqual(single.blocks[0].text, 'Материал')

    async def test_text_draft_is_preserved_in_both_endpoints(self):
        single, _ = await self.both(SimpleNamespace(step_id='step', answer='Черновик'))
        self.assertEqual(single.draft, 'Черновик')

    async def test_matching_draft_keeps_its_mapping(self):
        self.step.type = 'matching'
        self.step.options = {'left': [{'id': 'l', 'text': 'Л'}], 'right': [{'id': 'r', 'text': 'П'}]}
        single, _ = await self.both(SimpleNamespace(step_id='step', answer={'l': 'r'}))
        self.assertEqual(single.draft, {'l': 'r'})
        self.assertEqual(single.options.left[0].id, 'l')

    async def test_accepted_attempt_retains_remarks_and_identity(self):
        attempt = self.attempt()
        single, _ = await self.both(attempts=[attempt])
        self.assertTrue(single.last_attempt.accepted)
        self.assertEqual(single.last_attempt.id, attempt.id)
        self.assertEqual(single.last_attempt.remarks, ['Комментарий'])

    async def test_rejected_attempt_is_false_rather_than_absent(self):
        single, _ = await self.both(attempts=[self.attempt('rejected')])
        self.assertIs(single.last_attempt.accepted, False)

    async def test_running_attempt_has_unknown_acceptance(self):
        single, _ = await self.both(attempts=[self.attempt('checking')])
        self.assertIsNone(single.last_attempt.accepted)

    async def test_bundle_uses_the_first_latest_attempt_for_each_step(self):
        newer = self.attempt(number=3)
        single, _ = await self.both(attempts=[newer, self.attempt('rejected', number=2)])
        self.assertEqual(single.last_attempt.id, newer.id)
        self.assertEqual(single.last_attempt.number, 3)

    async def test_earned_credit_and_track_projection_match_detail_endpoint(self):
        self.route.credits.add('step')
        single, bundle = await self.both()
        self.assertEqual(single.credit_source, 'earned')
        self.assertFalse(single.can_credit)
        db = SimpleNamespace(get=AsyncMock(return_value=self.track))
        with patch.object(service, 'get_route', AsyncMock(return_value=self.route)):
            detail = await service.track_detail(db, self.user_id, 'track')
        self.assertEqual(detail.model_dump(), bundle.track.model_dump())

    async def test_missing_track_keeps_404_before_loading_a_route(self):
        db = SimpleNamespace(get=AsyncMock(return_value=None))
        with patch.object(service, 'get_route', AsyncMock()) as route:
            for operation in (service.track_detail, service.track_steps):
                with self.assertRaises(Exception) as caught:
                    await operation(db, self.user_id, 'missing')
                self.assertEqual(caught.exception.status_code, 404)
                self.assertEqual(caught.exception.detail['code'], 'TRACK_NOT_FOUND')
            route.assert_not_awaited()
