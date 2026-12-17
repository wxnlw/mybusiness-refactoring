"""Questionnaire changes and their versioning on a project."""

import unittest
from uuid import uuid4

from fastapi import HTTPException

from app.audience import Audience
from app.projects.models import Project
from app.projects.schemas import Questionnaire
from app.projects.service import update


class ProjectQuestionnaireTests(unittest.TestCase):
    def setUp(self):
        self.project = Project(
            id=uuid4(),
            user_id=uuid4(),
            title="Original",
            industry="Education",
            project_audience=Audience.STUDENT,
            questionnaire_version=1,
        )

    def test_multiple_changes_increment_version_once(self):
        self.project.apply_questionnaire({"title": "New", "industry": "Technology"})
        self.assertEqual(self.project.title, "New")
        self.assertEqual(self.project.industry, "Technology")
        self.assertEqual(self.project.questionnaire_version, 2)

    def test_unchanged_fields_do_not_increment_version(self):
        self.project.apply_questionnaire({"title": "Original"})
        self.assertEqual(self.project.questionnaire_version, 1)

    def test_empty_update_is_a_noop(self):
        self.project.apply_questionnaire({})
        self.assertEqual(self.project.title, "Original")
        self.assertEqual(self.project.questionnaire_version, 1)

    def test_explicit_none_clears_a_field(self):
        self.project.apply_questionnaire({"title": None})
        self.assertIsNone(self.project.title)
        self.assertEqual(self.project.industry, "Education")
        self.assertEqual(self.project.questionnaire_version, 2)

    def test_audience_can_change_before_mentor_assignment(self):
        self.project.apply_questionnaire({"project_audience": Audience.STARTUP})
        self.assertEqual(self.project.project_audience, Audience.STARTUP)
        self.assertEqual(self.project.questionnaire_version, 2)

    def test_locked_audience_rejects_all_changes(self):
        self.project.mentor_id = uuid4()
        with self.assertRaises(HTTPException) as raised:
            self.project.apply_questionnaire({"title": "New", "project_audience": Audience.STARTUP})
        self.assertEqual(raised.exception.status_code, 409)
        self.assertEqual(raised.exception.detail["code"], "PROJECT_AUDIENCE_LOCKED")
        self.assertEqual(self.project.title, "Original")
        self.assertEqual(self.project.project_audience, Audience.STUDENT)
        self.assertEqual(self.project.questionnaire_version, 1)

    def test_assigned_mentor_allows_unchanged_audience_with_other_changes(self):
        self.project.mentor_id = uuid4()
        self.project.apply_questionnaire({"project_audience": Audience.STUDENT, "title": "New"})
        self.assertEqual(self.project.title, "New")
        self.assertEqual(self.project.questionnaire_version, 2)

    def test_service_applies_only_explicit_fields_and_excludes_client_clock(self):
        self.project.saved_at_ms = 123
        update(self.project, Questionnaire(title="  New  ", saved_at_ms=456))
        self.assertEqual(self.project.title, "New")
        self.assertEqual(self.project.industry, "Education")
        self.assertEqual(self.project.project_audience, Audience.STUDENT)
        self.assertEqual(self.project.saved_at_ms, 123)
        self.assertEqual(self.project.questionnaire_version, 2)

    def test_service_preserves_explicit_null(self):
        update(self.project, Questionnaire(industry=None))
        self.assertIsNone(self.project.industry)
        self.assertEqual(self.project.title, "Original")
        self.assertEqual(self.project.questionnaire_version, 2)
