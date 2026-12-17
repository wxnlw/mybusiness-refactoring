import unittest

from fastapi import HTTPException

from app.learning.assessment import validate_answer


class AnswerValidationTests(unittest.TestCase):
    def setUp(self):
        self.choice = {"choices": [{"id": "a"}, {"id": "b"}]}
        self.matching = {"left": [{"id": "a"}, {"id": "b"}], "right": [{"id": "x"}, {"id": "y"}]}

    def assert_invalid(self, kind, options, answer, *, partial=False):
        with self.assertRaises(HTTPException) as error:
            validate_answer(kind, options, answer, partial=partial)
        self.assertEqual(error.exception.status_code, 422)
        self.assertEqual(error.exception.detail["code"], "INVALID_ANSWER")

    def test_choice_accepts_known_id(self):
        validate_answer("choice", self.choice, "a")

    def test_choice_rejects_unknown_id(self):
        self.assert_invalid("choice", self.choice, "c")

    def test_choice_rejects_missing_options(self):
        self.assert_invalid("choice", None, "a")

    def test_choice_rejects_mapping_even_for_partial_draft(self):
        self.assert_invalid("choice", self.choice, {"a": "b"}, partial=True)

    def test_choice_accepts_empty_id_if_present_in_raw_options(self):
        validate_answer("choice", {"choices": [{"id": ""}]}, "")

    def test_matching_accepts_complete_bijection(self):
        validate_answer("matching", self.matching, {"a": "y", "b": "x"})

    def test_matching_accepts_partial_draft(self):
        validate_answer("matching", self.matching, {"a": "x"}, partial=True)

    def test_matching_accepts_empty_partial_draft(self):
        validate_answer("matching", self.matching, {}, partial=True)

    def test_matching_rejects_incomplete_submission(self):
        self.assert_invalid("matching", self.matching, {"a": "x"})

    def test_matching_rejects_duplicate_right_id(self):
        self.assert_invalid("matching", self.matching, {"a": "x", "b": "x"}, partial=True)

    def test_matching_rejects_unknown_left_id(self):
        self.assert_invalid("matching", self.matching, {"c": "x"}, partial=True)

    def test_matching_rejects_unknown_right_id(self):
        self.assert_invalid("matching", self.matching, {"a": "z"}, partial=True)

    def test_matching_rejects_missing_options(self):
        self.assert_invalid("matching", None, {})

    def test_matching_rejects_string(self):
        self.assert_invalid("matching", self.matching, "a")

    def test_choice_preserves_missing_raw_options_key(self):
        with self.assertRaises(KeyError):
            validate_answer("choice", {}, "a")

    def test_choice_checks_answer_type_before_raw_options_key(self):
        self.assert_invalid("choice", {}, {})

    def test_matching_preserves_missing_raw_options_key(self):
        with self.assertRaises(KeyError):
            validate_answer("matching", {}, {})

    def test_text_accepts_nonblank_answer(self):
        validate_answer("written", None, "  ответ  ")

    def test_text_rejects_blank_submission(self):
        self.assert_invalid("written", None, "  ")

    def test_text_accepts_blank_partial(self):
        validate_answer("written", None, "  ", partial=True)
        validate_answer("written", None, "", partial=True)

    def test_text_rejects_mapping_even_when_partial(self):
        self.assert_invalid("written", None, {}, partial=True)

    def test_unknown_kind_uses_text_rules(self):
        validate_answer("unknown", None, "ответ")
        self.assert_invalid("unknown", None, "")
        self.assert_invalid("unknown", None, {}, partial=True)
