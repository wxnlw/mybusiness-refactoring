import unittest
from types import SimpleNamespace

import httpx
from openai import APIStatusError
from pydantic import BaseModel

from app.ai.client import CheckUnavailable, DeepSeekClient


class Result(BaseModel):
    value: str


class CompletionsStub:
    def __init__(self, responses):
        self.responses = iter(responses)
        self.calls = 0

    async def create(self, **kwargs):
        self.calls += 1
        response = next(self.responses)
        if isinstance(response, Exception):
            raise response
        return response


def make_client(responses, retries=2):
    client = DeepSeekClient.__new__(DeepSeekClient)
    client.settings = SimpleNamespace(
        deepseek_max_retries=retries,
        deepseek_timeout_seconds=1,
        deepseek_model="test-model",
        deepseek_max_output_tokens=100,
        deepseek_thinking=False,
    )
    completions = CompletionsStub(responses)
    client.client = SimpleNamespace(chat=SimpleNamespace(completions=completions))
    client._retry_delay = lambda *_: 0
    return client, completions


def make_response(content, finish_reason="stop"):
    return SimpleNamespace(
        choices=[SimpleNamespace(finish_reason=finish_reason, message=SimpleNamespace(content=content))]
    )


def make_status_error(status):
    request = httpx.Request("POST", "https://provider.invalid")
    response = httpx.Response(status, request=request)
    return APIStatusError("provider error", response=response, body=None)


class TransportTests(unittest.IsolatedAsyncioTestCase):
    async def test_retries_transient_status_and_recovers(self):
        client, completions = make_client([make_status_error(503), make_response('{"value":"ok"}')])
        result = await client.complete("instructions", "data", Result)
        self.assertEqual(result.value, "ok")
        self.assertEqual(completions.calls, 2)

    async def test_does_not_retry_non_transient_status(self):
        client, completions = make_client([make_status_error(401)])
        with self.assertRaises(CheckUnavailable):
            await client.complete("instructions", "data", Result)
        self.assertEqual(completions.calls, 1)

    async def test_retries_invalid_json_response(self):
        client, completions = make_client([make_response("not json"), make_response('{"value":"ok"}')])
        result = await client.complete("instructions", "data", Result)
        self.assertEqual(result.value, "ok")
        self.assertEqual(completions.calls, 2)

    async def test_retry_count_is_bounded(self):
        client, completions = make_client([make_status_error(503) for _ in range(3)], retries=2)
        with self.assertRaises(CheckUnavailable):
            await client.complete("instructions", "data", Result)
        self.assertEqual(completions.calls, 3)

    async def test_schema_and_user_data_are_separate(self):
        from unittest.mock import AsyncMock

        client, completions = make_client([])
        completions.create = AsyncMock(return_value=make_response('{"value":"ok"}'))
        await client.complete("instructions", "raw input", Result)
        request = completions.create.call_args.kwargs
        system, user = request["messages"]
        self.assertEqual(system["role"], "system")
        self.assertIn(str(Result.model_json_schema()), system["content"])
        self.assertEqual(user, {"role": "user", "content": "raw input"})
        self.assertEqual(request["response_format"], {"type": "json_object"})

    async def test_truncated_valid_json_is_retried(self):
        client, stub = make_client([make_response('{"value":"early"}', "length"),
                                    make_response('{"value":"final"}')])
        self.assertEqual((await client.complete("instructions", "data", Result)).value, "final")
        self.assertEqual(stub.calls, 2)

    async def test_empty_or_wrong_schema_fails(self):
        for content in ("", "{}", None):
            client, _ = make_client([make_response(content)], retries=0)
            with self.assertRaises(CheckUnavailable):
                await client.complete("instructions", "data", Result)
