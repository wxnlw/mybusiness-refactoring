import unittest
from copy import deepcopy
from unittest.mock import Mock

from fastapi import FastAPI

from app.api_contract import ERROR_SCHEMA, describe_errors
from app.auth.tokens import CSRF_HEADER


class ErrorDescriptionTests(unittest.TestCase):
    def describe(self, path='/projects', method='get', **changes):
        operation = {'responses': {'200': {'description': 'ok'}}, **deepcopy(changes)}
        app = FastAPI()
        app.openapi = Mock(return_value={'paths': {path: {method: operation}}})
        describe_errors(app)
        app.openapi()
        return operation

    def test_public_read_does_not_acquire_session_or_csrf_requirements(self):
        result = self.describe()
        self.assertEqual(set(result['responses']), {'200'})
        self.assertNotIn('parameters', result)

    def test_protected_read_adds_401_but_not_csrf(self):
        result = self.describe(security=[{'cookie': []}])
        self.assertIn('401', result['responses'])
        self.assertNotIn('403', result['responses'])
        self.assertNotIn('parameters', result)

    def test_every_protected_write_requires_access_csrf(self):
        for method in ('post', 'put', 'patch', 'delete'):
            with self.subTest(method=method):
                result = self.describe(method=method, security=[{'cookie': []}])
                header = result['parameters'][0]
                self.assertEqual(header['name'], CSRF_HEADER)
                self.assertTrue(header['required'])
                self.assertIn('csrf_access_token', header['description'])

    def test_refresh_write_uses_refresh_cookie(self):
        result = self.describe('/api/v1/auth/refresh', 'post', security=[{'cookie': []}])
        self.assertIn('csrf_refresh_token', result['parameters'][0]['description'])

    def test_login_and_registration_add_origin_with_public_access(self):
        for suffix in ('login', 'register'):
            with self.subTest(suffix=suffix):
                result = self.describe('/api/v1/auth/' + suffix, 'post')
                self.assertEqual(result['parameters'][0]['name'], 'Origin')
                self.assertNotIn('401', result['responses'])
                self.assertEqual(result['responses']['403']['description'], 'Недопустимый Origin')

    def test_learning_forbidden_description_overrides_generic_csrf(self):
        for tag in ('diagnostic', 'learning'):
            with self.subTest(tag=tag):
                result = self.describe(method='post', security=[{'cookie': []}], tags=[tag])
                self.assertEqual(result['responses']['403']['description'], 'Недостаточно прав или ошибка CSRF')

    def test_existing_descriptions_and_parameters_are_preserved(self):
        result = self.describe(
            method='post', security=[{'cookie': []}],
            responses={'200': {'description': 'ok'}, '401': {'description': 'custom'}},
            parameters=[{'name': 'id', 'in': 'path'}],
        )
        self.assertEqual(result['responses']['401']['description'], 'custom')
        self.assertEqual(result['parameters'][0]['name'], 'id')
        self.assertEqual(len(result['parameters']), 2)

    def test_only_documented_error_statuses_receive_the_error_schema(self):
        statuses = ('200', '401', '403', '404', '409', '422', '503')
        result = self.describe(responses={s: {'description': s} for s in statuses})
        for status in statuses:
            with self.subTest(status=status):
                response = result['responses'][status]
                if status in {'401', '403', '404', '409', '503'}:
                    self.assertEqual(response['content']['application/json']['schema'], ERROR_SCHEMA)
                else:
                    self.assertNotIn('content', response)

    def test_cached_schema_is_returned_without_regeneration_or_duplicate_headers(self):
        app = FastAPI()
        cached = {'paths': {}, 'cached': True}
        app.openapi_schema = cached
        original = Mock()
        app.openapi = original
        describe_errors(app)
        self.assertIs(app.openapi(), cached)
        self.assertIs(app.openapi(), cached)
        original.assert_not_called()
