"""The /models request for the four protocols: URL, auth headers, parsing and errors."""
import json
import unittest
import urllib.error
from unittest import mock

import models
import providers

KEY = "sk-test-secret-123456"


class FakeResponse:
    def __init__(self, body=b"", read_error=None):
        if isinstance(body, str):
            body = body.encode("utf-8")
        elif isinstance(body, (dict, list)):
            body = json.dumps(body).encode("utf-8")
        self.body = body
        self.read_error = read_error
        self.closed = False

    def read(self, limit=-1):
        if self.read_error is not None:
            raise self.read_error
        return self.body if limit < 0 else self.body[:limit]

    def close(self):
        self.closed = True


class FakeOpener:
    def __init__(self, response=None, error=None):
        self.response = response if response is not None else FakeResponse(b"{}")
        self.error = error
        self.calls = []

    def __call__(self, request, timeout=None):
        self.calls.append((request, timeout))
        if self.error is not None:
            raise self.error
        return self.response

    @property
    def request(self):
        return self.calls[0][0]

    def headers(self):
        return {key.lower(): value for key, value in self.request.header_items()}


def http_error(code, url="https://api.example.com/v1/models"):
    return urllib.error.HTTPError(url, code, "error", {}, None)


class EndpointTest(unittest.TestCase):
    def test_openai_compatible_requests_base_models_with_bearer_auth(self):
        opener = FakeOpener(FakeResponse({"data": [{"id": "gpt-4o"}]}))
        result = models.fetch("openai-completions", "https://api.openai.com/v1/", KEY, opener=opener)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["models"], [{"id": "gpt-4o"}])
        self.assertEqual(opener.request.full_url, "https://api.openai.com/v1/models")
        self.assertEqual(opener.headers()["authorization"], f"Bearer {KEY}")
        self.assertNotIn(KEY, opener.request.full_url)
        self.assertNotIn(KEY, json.dumps(result))

    def test_openai_responses_uses_the_same_models_endpoint(self):
        opener = FakeOpener(FakeResponse({"data": [{"id": "gpt-4o"}]}))
        models.fetch("openai-responses", "https://api.openai.com/v1", KEY, opener=opener)
        self.assertEqual(opener.request.full_url, "https://api.openai.com/v1/models")
        self.assertEqual(opener.headers()["authorization"], f"Bearer {KEY}")

    def test_anthropic_strips_v1_from_the_base_and_uses_x_api_key(self):
        opener = FakeOpener(FakeResponse({"data": [{"id": "claude-3-5-sonnet", "display_name": "Claude"}]}))
        result = models.fetch("anthropic-messages", "https://api.anthropic.com/v1/", KEY, opener=opener)
        self.assertEqual(opener.request.full_url,
                         "https://api.anthropic.com/v1/models?limit=1000")
        headers = opener.headers()
        self.assertEqual(headers["x-api-key"], KEY)
        self.assertEqual(headers["anthropic-version"], "2023-06-01")
        self.assertNotIn("authorization", headers)
        self.assertEqual(result["models"], [{"id": "claude-3-5-sonnet", "name": "Claude"}])

    def test_anthropic_keeps_a_base_that_does_not_end_in_v1(self):
        opener = FakeOpener(FakeResponse({"data": []}))
        models.fetch("anthropic-messages", "https://proxy.test/anthropic", KEY, opener=opener)
        self.assertEqual(opener.request.full_url, "https://proxy.test/anthropic/v1/models?limit=1000")

    def test_gemini_uses_page_size_and_x_goog_api_key(self):
        opener = FakeOpener(FakeResponse({"models": [
            {"name": "models/gemini-2.0-flash", "displayName": "Gemini 2.0 Flash"}]}))
        result = models.fetch("google-generative-ai", "https://generativelanguage.googleapis.com/v1beta",
                              KEY, opener=opener)
        self.assertEqual(opener.request.full_url,
                         "https://generativelanguage.googleapis.com/v1beta/models?pageSize=1000")
        headers = opener.headers()
        self.assertEqual(headers["x-goog-api-key"], KEY)
        self.assertNotIn("authorization", headers)
        self.assertEqual(result["models"], [{"id": "gemini-2.0-flash", "name": "Gemini 2.0 Flash"}])

    def test_a_blank_key_sends_no_authorization_header_but_keeps_anthropic_version(self):
        for protocol, base, expected in (
                ("openai-completions", "http://127.0.0.1:11434/v1", "http://127.0.0.1:11434/v1/models"),
                ("anthropic-messages", "http://127.0.0.1:11434/v1",
                 "http://127.0.0.1:11434/v1/models?limit=1000"),
                ("google-generative-ai", "http://127.0.0.1:11434/v1",
                 "http://127.0.0.1:11434/v1/models?pageSize=1000")):
            with self.subTest(protocol=protocol):
                opener = FakeOpener(FakeResponse({"data": [{"id": "local"}]}))
                result = models.fetch(protocol, base, "", opener=opener)
                self.assertEqual(result["status"], "ok")
                self.assertEqual(opener.request.full_url, expected)
                headers = opener.headers()
                for name in ("authorization", "x-api-key", "x-goog-api-key"):
                    self.assertNotIn(name, headers)
                if protocol == "anthropic-messages":
                    self.assertEqual(headers["anthropic-version"], "2023-06-01")

    def test_an_unsupported_protocol_or_bad_base_url_is_not_sent(self):
        opener = FakeOpener()
        self.assertEqual(models.fetch("nope", "https://api.example.com/v1", KEY, opener=opener)["status"],
                         "unsupported")
        self.assertEqual(models.fetch("openai-completions", "https://user:pass@api.example.com/v1", KEY,
                                      opener=opener)["status"], "unsupported")
        self.assertEqual(opener.calls, [])

    def test_a_malformed_key_is_rejected_before_any_request(self):
        opener = FakeOpener()
        for key in ("sk-test\nX: y", "sk test", "sk-test\"", "x" * 257):
            with self.subTest(key=key):
                result = models.fetch("openai-completions", "https://api.example.com/v1", key, opener=opener)
                self.assertEqual(result["status"], "invalid")
                self.assertNotIn(key, json.dumps(result))
        self.assertEqual(opener.calls, [])

    def test_a_non_ascii_key_is_rejected_before_any_request(self):
        opener = FakeOpener()
        for key in ("sk\u200bkey", "\ufeffsk-test", "sk-中文", "sk－key", "sk😀", "sk\x7fkey"):
            with self.subTest(key=repr(key)):
                result = models.fetch("openai-completions", "https://api.example.com/v1", key, opener=opener)
                self.assertEqual(result["status"], "invalid")
                self.assertNotIn(key, json.dumps(result))
        self.assertEqual(opener.calls, [])


class ResponseTest(unittest.TestCase):
    def fetch(self, payload, protocol="openai-completions"):
        return models.fetch(protocol, "https://api.example.com/v1", KEY,
                            opener=FakeOpener(FakeResponse(payload)))

    def test_openai_data_array_and_anthropic_data_array_are_read(self):
        result = self.fetch({"data": [{"id": "a-model", "name": "A"}, {"id": "b-model"}]})
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["models"], [{"id": "a-model", "name": "A"}, {"id": "b-model"}])
        self.assertEqual(result["message"], "已获取 2 个模型")

    def test_gemini_models_list_and_a_mapping_are_read(self):
        gemini = self.fetch({"models": [{"name": "models/gemini-2.5-pro", "displayName": "Gemini 2.5 Pro"}]},
                            "google-generative-ai")
        self.assertEqual(gemini["models"], [{"id": "gemini-2.5-pro", "name": "Gemini 2.5 Pro"}])
        mapping = self.fetch({"models": {"m-1": {"name": "One"}, "m-2": "ignored", "m-3": {}}})
        self.assertEqual(mapping["status"], "ok")
        self.assertEqual(mapping["models"], [{"id": "m-1", "name": "One"}, {"id": "m-2"}, {"id": "m-3"}])

    def test_a_top_level_list_and_a_list_of_strings_are_read(self):
        self.assertEqual(self.fetch([{"id": "a"}, "b", 5, {"id": "bad id"}])["models"],
                         [{"id": "a"}, {"id": "b"}])

    def test_entries_are_filtered_deduplicated_and_capped(self):
        payload = {"data": [{"id": "a"}, {"id": "a", "name": "again"}, {"id": "bad id"}, {"name": "no id"},
                            {"id": 7}, {"id": "b", "name": "  B  "}]}
        self.assertEqual(self.fetch(payload)["models"], [{"id": "a"}, {"id": "b", "name": "B"}])
        many = {"data": [{"id": f"m-{i}"} for i in range(providers.MODELS_LIMIT + 20)]}
        self.assertEqual(len(self.fetch(many)["models"]), providers.MODELS_LIMIT)

    def test_an_empty_list_is_reported_as_empty(self):
        for payload in ({"data": []}, {"models": []}, []):
            with self.subTest(payload=payload):
                result = self.fetch(payload)
                self.assertEqual(result["status"], "empty")
                self.assertEqual(result["models"], [])
                self.assertIn("手动填写", result["message"])

    def test_a_list_with_no_usable_ids_is_unsupported(self):
        result = self.fetch({"data": [{"id": "bad id"}, {"name": "still bad"}]})
        self.assertEqual(result["status"], "unsupported")
        self.assertIn("手动填写", result["message"])

    def test_non_json_and_unknown_shapes_are_unsupported(self):
        for payload in (b"<html>no</html>", b"", b"\xff\xfe", {"unexpected": 1}, {"data": "x"}, b"5", b"null"):
            with self.subTest(payload=payload):
                result = self.fetch(payload)
                self.assertEqual(result["status"], "unsupported")
                self.assertIn("手动填写", result["message"])

    def test_a_response_over_the_size_limit_is_unsupported(self):
        with mock.patch.object(models, "LIMIT", 10):
            result = self.fetch({"data": [{"id": "a-model"}]})
        self.assertEqual(result["status"], "unsupported")
        self.assertIn("4 MiB", result["message"])


class FailureTest(unittest.TestCase):
    def fetch(self, error):
        return models.fetch("openai-completions", "https://api.example.com/v1", KEY, opener=FakeOpener(error=error))

    def test_401_and_403_make_the_key_invalid(self):
        for code in (401, 403):
            with self.subTest(code=code):
                result = self.fetch(http_error(code))
                self.assertEqual(result["status"], "invalid")
                self.assertIn(str(code), result["message"])
                self.assertNotIn(KEY, result["message"])

    def test_404_405_and_501_mean_the_endpoint_is_unsupported(self):
        for code in (404, 405, 501):
            with self.subTest(code=code):
                result = self.fetch(http_error(code))
                self.assertEqual(result["status"], "unsupported")
                self.assertIn("手动填写", result["message"])

    def test_5xx_429_and_other_http_errors_are_network(self):
        for code in (429, 500, 502, 503, 418):
            with self.subTest(code=code):
                result = self.fetch(http_error(code))
                self.assertEqual(result["status"], "network")
                self.assertIn("手动填写", result["message"])

    def test_timeouts_are_network_with_a_timeout_message(self):
        for error in (TimeoutError(), urllib.error.URLError(TimeoutError())):
            with self.subTest(error=type(error).__name__):
                result = self.fetch(error)
                self.assertEqual(result["status"], "network")
                self.assertIn("超时", result["message"])

    def test_dns_and_connection_errors_are_network(self):
        for error in (urllib.error.URLError("name or service not known"), ConnectionResetError("reset"),
                      OSError("network down")):
            with self.subTest(error=type(error).__name__):
                result = self.fetch(error)
                self.assertEqual(result["status"], "network")
                self.assertNotIn(KEY, result["message"])

    def test_a_failure_while_reading_the_body_is_handled_and_the_response_closed(self):
        for error, status in ((http_error(401), "invalid"), (TimeoutError(), "network")):
            with self.subTest(status=status):
                response = FakeResponse(read_error=error)
                opener = FakeOpener(response)
                result = models.fetch("openai-completions", "https://api.example.com/v1", KEY, opener=opener)
                self.assertEqual(result["status"], status)
                self.assertTrue(response.closed)


class ConnectionTestTest(unittest.TestCase):
    def test_ok_reports_the_model_count_and_only_warns_when_the_model_is_absent(self):
        opener = FakeOpener(FakeResponse({"data": [{"id": "a"}, {"id": "b"}]}))
        present = models.test("openai-completions", "https://api.example.com/v1", KEY, "a", opener=opener)
        self.assertEqual(present["status"], "ok")
        self.assertEqual(present["model_count"], 2)
        self.assertEqual(present["message"], "已获取 2 个模型")
        absent = models.test("openai-completions", "https://api.example.com/v1", KEY, "missing", opener=opener)
        self.assertEqual(absent["status"], "ok")
        self.assertEqual(absent["model_count"], 2)
        self.assertIn("missing", absent["message"])
        self.assertIn("仍可手动填写", absent["message"])
        self.assertNotIn(KEY, json.dumps(absent))

    def test_a_blank_model_does_not_warn_and_failures_pass_through(self):
        opener = FakeOpener(FakeResponse({"data": [{"id": "a"}]}))
        self.assertEqual(models.test("openai-completions", "https://api.example.com/v1", KEY, "",
                                     opener=opener)["message"], "已获取 1 个模型")
        failed = models.test("openai-completions", "https://api.example.com/v1", KEY, "a",
                             opener=FakeOpener(error=http_error(401)))
        self.assertEqual(failed, {"status": "invalid",
                                  "message": "服务商拒绝了该 Key（HTTP 401），请检查 API Key 是否正确"})


if __name__ == "__main__":
    unittest.main()
