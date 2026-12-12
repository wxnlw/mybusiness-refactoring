"""Examples and boundaries of the mentor ranking rule, independent of its weights' names."""

import unittest
from types import SimpleNamespace

from app.audience import Audience
from app.projects.service import mentor_match_score


def mentor(**changes):
    fields = {
        "industry_codes": [],
        "project_stage_codes": [],
        "headline": "",
        "about": "",
        "help_topics": [],
    }
    fields.update(changes)
    return SimpleNamespace(**fields)


class MentorMatchScoreTests(unittest.TestCase):
    def test_empty_profiles_have_zero_score(self):
        self.assertEqual(mentor_match_score(mentor(), {}), 0)

    def test_matching_industry_adds_eight(self):
        self.assertEqual(mentor_match_score(mentor(industry_codes=["it"]), {"industry": "it"}), 8)

    def test_other_industry_does_not_add_points(self):
        self.assertEqual(mentor_match_score(mentor(industry_codes=["it"]), {"industry": "food"}), 0)

    def test_matching_stage_adds_six(self):
        self.assertEqual(
            mentor_match_score(mentor(project_stage_codes=["idea"]), {"stage": "idea"}), 6
        )

    def test_student_audience_matches_profile_text(self):
        self.assertEqual(
            mentor_match_score(mentor(about="Опыт ОБУЧЕНИЯ"), {"project_audience": "student"}), 4
        )

    def test_enum_audience_matches_help_topics(self):
        self.assertEqual(
            mentor_match_score(mentor(help_topics=["MVP"]), {"project_audience": Audience.STARTUP}),
            4,
        )

    def test_self_employed_audience_matches(self):
        self.assertEqual(
            mentor_match_score(
                mentor(headline="Услуги мастера"), {"project_audience": "self_employed"}
            ),
            4,
        )

    def test_unknown_audience_has_no_category_bonus(self):
        self.assertEqual(
            mentor_match_score(mentor(headline="MVP"), {"project_audience": "unknown"}), 0
        )

    def test_three_letter_request_word_is_ignored(self):
        self.assertEqual(mentor_match_score(mentor(headline="MVP"), {"mentor_request": "MVP"}), 0)

    def test_four_letter_request_word_counts(self):
        self.assertEqual(mentor_match_score(mentor(headline="ПЛАН"), {"mentor_request": "план"}), 1)

    def test_repeated_request_word_counts_once(self):
        self.assertEqual(
            mentor_match_score(
                mentor(headline="план"), {"mentor_request": "план план", "problem": "план"}
            ),
            1,
        )

    def test_six_keyword_matches_reach_the_cap(self):
        words = "alpha bravo charlie delta echo foxtrot"
        self.assertEqual(mentor_match_score(mentor(headline=words), {"mentor_request": words}), 6)

    def test_seventh_keyword_match_does_not_exceed_the_cap(self):
        words = "alpha bravo charlie delta echo foxtrot golf"
        self.assertEqual(mentor_match_score(mentor(headline=words), {"mentor_request": words}), 6)

    def test_industry_stage_audience_and_keywords_are_added(self):
        person = mentor(industry_codes=["it"], project_stage_codes=["idea"], headline="MVP план")
        project = {
            "industry": "it",
            "stage": "idea",
            "project_audience": "startup",
            "mentor_request": "план",
        }
        self.assertEqual(mentor_match_score(person, project), 19)

    def test_missing_optional_profile_fields_are_supported(self):
        person = mentor(
            industry_codes=None,
            project_stage_codes=None,
            headline=None,
            about=None,
            help_topics=None,
        )
        self.assertEqual(mentor_match_score(person, {"problem": None}), 0)
