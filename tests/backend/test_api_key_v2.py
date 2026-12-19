"""Per-provider keys in DSH_HOME/.env: multiple lines, 0600, masking and checks."""
import json
import os
import stat
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

import api_key
import models


class Response:
    def __init__(self, body=b'{"data": []}'):
        self.body = body
        self.closed = False

    def read(self, limit=-1):
        return self.body

    def close(self):
        self.closed = True

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


class Opener:
    def __init__(self, response=None, error=None):
        self.response = response or Response()
        self.error = error
        self.calls = []

    def __call__(self, request, timeout=None):
        self.calls.append((request, timeout))
        if self.error is not None:
            raise self.error
        return self.response


def http_error(code, url="https://api.deepseek.com/models"):
    return urllib.error.HTTPError(url, code, "error", {}, None)


class EnvFileTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.path = self.root / ".env"
        patcher = mock.patch.object(api_key, "env_file", return_value=self.path)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(lambda: __import__("shutil").rmtree(self.root, ignore_errors=True))

    def test_several_providers_live_on_separate_lines(self):
        api_key.save("sk-deep-123456", "DEEPSEEK_API_KEY")
        api_key.save("sk-openai-123456", "OPENAI_API_KEY")
        api_key.save("custom-key-123456", "DECKYDSH_CUSTOM_API_KEY")
        self.assertEqual(api_key.read("DEEPSEEK_API_KEY"), "sk-deep-123456")
        self.assertEqual(api_key.read("OPENAI_API_KEY"), "sk-openai-123456")
        self.assertEqual(api_key.read("DECKYDSH_CUSTOM_API_KEY"), "custom-key-123456")
        self.assertTrue(api_key.has("OPENAI_API_KEY"))
        self.assertEqual(api_key.read("GEMINI_API_KEY"), "")
        self.assertFalse(api_key.has("GEMINI_API_KEY"))
        self.assertTrue(api_key.has())
        self.assertEqual(len(self.path.read_text(encoding="utf-8").splitlines()), 3)

    def test_save_replaces_only_its_own_line_and_keeps_the_rest(self):
        self.path.write_text("OTHER_SETTING=keep me\nDEEPSEEK_API_KEY=old\n"
                             "OPENAI_API_KEY=sk-openai-123456\n", encoding="utf-8")
        api_key.save("sk-new-123456", "DEEPSEEK_API_KEY")
        lines = self.path.read_text(encoding="utf-8").splitlines()
        self.assertEqual(lines, ["OTHER_SETTING=keep me", "OPENAI_API_KEY=sk-openai-123456",
                                 "DEEPSEEK_API_KEY=sk-new-123456"])
        self.assertEqual(api_key.read("OPENAI_API_KEY"), "sk-openai-123456")

    def test_remove_deletes_only_its_own_line(self):
        api_key.save("sk-deep-123456", "DEEPSEEK_API_KEY")
        api_key.save("sk-openai-123456", "OPENAI_API_KEY")
        self.assertTrue(api_key.remove("DEEPSEEK_API_KEY"))
        self.assertFalse(api_key.has("DEEPSEEK_API_KEY"))
        self.assertEqual(api_key.read("OPENAI_API_KEY"), "sk-openai-123456")
        self.assertFalse(api_key.remove("DEEPSEEK_API_KEY"))

    def test_reading_and_removing_without_a_file_is_harmless(self):
        self.assertEqual(api_key.read(), "")
        self.assertFalse(api_key.has())
        self.assertFalse(api_key.remove("DEEPSEEK_API_KEY"))

    def test_an_invalid_env_name_is_rejected_everywhere(self):
        for name in ("", "deepseek_api_key", "1KEY", "DEEPSEEK-API", "DEEPSEEK API", "DEEPSEEK_API_KEY\nX=1", None):
            with self.subTest(name=name):
                for call in (lambda: api_key.read(name), lambda: api_key.has(name),
                             lambda: api_key.save("sk-12345678", name), lambda: api_key.remove(name)):
                    with self.assertRaises(ValueError):
                        call()

    def test_the_file_is_written_with_owner_only_permissions(self):
        real_open = os.open
        real_chmod = os.chmod
        seen = {}

        def spy_open(path, flags, mode=0o777):
            seen["open"] = mode
            return real_open(path, flags, mode)

        def spy_chmod(path, mode):
            seen["chmod"] = mode
            return real_chmod(path, mode)

        with mock.patch.object(api_key.os, "open", side_effect=spy_open), \
                mock.patch.object(api_key.os, "chmod", side_effect=spy_chmod):
            api_key.save("sk-12345678")
        self.assertEqual(seen.get("open"), 0o600)
        self.assertEqual(seen.get("chmod"), 0o600)
        self.assertTrue(self.path.exists())
        self.assertFalse(self.path.with_name(".env.tmp").exists())
        if os.name != "nt":
            self.assertEqual(stat.S_IMODE(self.path.stat().st_mode), 0o600)

    def test_saving_replaces_the_file_atomically(self):
        api_key.save("sk-first-123456")
        real_replace = os.replace
        calls = []

        def spy_replace(src, dst):
            calls.append((Path(src), Path(dst)))
            return real_replace(src, dst)

        with mock.patch.object(api_key.os, "replace", side_effect=spy_replace):
            api_key.save("sk-second-123456")
        self.assertEqual(calls, [(self.path.with_name(".env.tmp"), self.path)])
        self.assertEqual(api_key.read(), "sk-second-123456")


class KeyRulesTest(unittest.TestCase):
    def test_mask_shows_at_most_the_last_four_characters(self):
        self.assertEqual(api_key.mask(""), "")
        self.assertEqual(api_key.mask(None), "")
        self.assertEqual(api_key.mask("short"), "****")
        self.assertEqual(api_key.mask("12345678"), "****")
        self.assertEqual(api_key.mask("123456789"), "****6789")
        self.assertEqual(api_key.mask("sk-1234567890"), "sk-****7890")
        self.assertEqual(api_key.mask("sk-12345"), "****")
        for key in ("sk-1234567890", "abcdefghijklmnop"):
            with self.subTest(key=key):
                masked = api_key.mask(key)
                self.assertNotIn(key, masked)
                self.assertLessEqual(len(masked), 4 + 4 + 4)

    def test_clean_trims_outer_whitespace_and_rejects_bad_characters(self):
        self.assertEqual(api_key.clean("  sk-123456  "), "sk-123456")
        for bad in ("", "   ", "sk test", "sk\nkey", "sk\tkey", 'sk"key', "sk'key", "sk#key", "sk$key",
                    "sk`key", "sk\\key", "x" * 257, None):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    api_key.clean(bad)

    def test_clean_rejects_non_ascii_characters(self):
        for bad in ("sk\u200bkey", "\ufeffsk-123456", "sk-中文", "sk－key", "sk😀", "sk\x7fkey"):
            with self.subTest(bad=repr(bad)):
                with self.assertRaises(ValueError):
                    api_key.clean(bad)

    def test_clean_accepts_the_ascii_boundaries_and_the_length_limit(self):
        self.assertEqual(api_key.clean("!" + "~" * 255), "!" + "~" * 255)
        self.assertEqual(api_key.clean("!" * 256), "!" * 256)
        with self.assertRaises(ValueError):
            api_key.clean("!" * 257)

    def test_clean_and_models_valid_key_apply_the_same_rules(self):
        keys = ("sk-123456", "sk 123", "sk\nkey", "sk\u200bkey", "\ufeffsk-123456", "sk-中文",
                "sk－key", "sk😀", "sk\x7fkey", 'sk"key', "sk#key", "!" * 256, "!" * 257)
        for key in keys:
            with self.subTest(key=repr(key)):
                try:
                    api_key.clean(key)
                    accepted = True
                except ValueError:
                    accepted = False
                self.assertEqual(accepted, models._valid_key(key))
        # An empty key is the one deliberate difference: clean refuses it, while
        # models.fetch must still be able to ask a local provider without a key.
        with self.assertRaises(ValueError):
            api_key.clean("")
        self.assertTrue(models._valid_key(""))

    def test_save_never_writes_a_malformed_key(self):
        root = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__("shutil").rmtree(root, ignore_errors=True))
        with mock.patch.object(api_key, "env_file", return_value=root / ".env"):
            with self.assertRaises(ValueError):
                api_key.save("sk-bad key")
            self.assertFalse((root / ".env").exists())


class LegacyCheckTest(unittest.TestCase):
    def test_a_key_is_checked_against_deepseek_by_default(self):
        opener = Opener(Response(b'{"data": []}'))
        self.assertEqual(api_key.check("sk-123456", opener), "ok")
        request, timeout = opener.calls[0]
        self.assertEqual(request.full_url, "https://api.deepseek.com/models")
        self.assertEqual(request.get_header("Authorization"), "Bearer sk-123456")
        self.assertEqual(timeout, api_key.TIMEOUT)

    def test_401_and_403_are_invalid_and_other_http_failures_are_network(self):
        for code, expected in ((401, "invalid"), (403, "invalid"), (500, "network"), (404, "network")):
            with self.subTest(code=code):
                self.assertEqual(api_key.check("sk-123456", opener=Opener(error=http_error(code))), expected)

    def test_transport_errors_are_network(self):
        for error in (TimeoutError(), urllib.error.URLError("dns"), ConnectionError("reset"),
                      OSError("down"), ValueError("bad")):
            with self.subTest(error=type(error).__name__):
                self.assertEqual(api_key.check("sk-123456", opener=Opener(error=error)), "network")

    def test_2xx_non_json_or_unknown_shape_is_unsupported(self):
        for body in (b"<html>", b'{"unexpected": 1}', b"[]", b"\xff\xfe"):
            with self.subTest(body=body):
                self.assertEqual(api_key.check("sk-123456", opener=Opener(Response(body))), "unsupported")

    def test_a_malformed_key_is_malformed_without_a_request(self):
        for key in ("sk bad key", "sk\u200bkey", "sk-中文", "sk－key", "sk😀"):
            with self.subTest(key=repr(key)):
                opener = Opener()
                self.assertEqual(api_key.check(key, opener), "malformed")
                self.assertEqual(opener.calls, [])

    def test_an_empty_key_is_invalid_not_malformed_and_sends_nothing(self):
        opener = Opener()
        self.assertEqual(api_key.check("", opener), "invalid")
        self.assertEqual(opener.calls, [])


class ProtocolCheckTest(unittest.TestCase):
    def test_a_protocol_check_uses_that_providers_model_list(self):
        opener = Opener(Response(json.dumps({"data": [{"id": "gpt-4o"}]}).encode("utf-8")))
        self.assertEqual(api_key.check("sk-123456", "openai-completions", "https://api.openai.com/v1",
                                       opener=opener), "ok")
        request, _ = opener.calls[0]
        self.assertEqual(request.full_url, "https://api.openai.com/v1/models")
        self.assertEqual(request.get_header("Authorization"), "Bearer sk-123456")

    def test_protocol_statuses_pass_through_without_folding_unsupported_into_network(self):
        cases = ((401, "invalid"), (403, "invalid"), (404, "unsupported"), (405, "unsupported"),
                 (501, "unsupported"), (429, "network"), (500, "network"))
        for code, expected in cases:
            with self.subTest(code=code):
                opener = Opener(error=http_error(code, "https://api.openai.com/v1/models"))
                self.assertEqual(api_key.check("sk-123456", "openai-completions", "https://api.openai.com/v1",
                                               opener=opener), expected)
        empty = Opener(Response(b'{"data": []}'))
        self.assertEqual(api_key.check("sk-123456", "openai-completions", "https://api.openai.com/v1",
                                       opener=empty), "ok")
        unsupported = Opener(Response(b"<html>"))
        self.assertEqual(api_key.check("sk-123456", "openai-completions", "https://api.openai.com/v1",
                                       opener=unsupported), "unsupported")

    def test_a_protocol_check_rejects_a_malformed_key_without_a_request(self):
        for key in ("sk bad key", "sk\u200bkey", "sk-中文", "sk－key", "sk😀"):
            with self.subTest(key=repr(key)):
                opener = Opener()
                self.assertEqual(api_key.check(key, "openai-completions", "https://api.openai.com/v1",
                                               opener=opener), "malformed")
                self.assertEqual(opener.calls, [])

    def test_a_protocol_check_can_run_without_a_key_for_a_local_provider(self):
        opener = Opener(Response(b'{"data": [{"id": "llama3"}]}'))
        self.assertEqual(api_key.check("", "openai-completions", "http://127.0.0.1:11434/v1",
                                       opener=opener), "ok")
        request, _ = opener.calls[0]
        self.assertEqual(request.full_url, "http://127.0.0.1:11434/v1/models")
        self.assertIsNone(request.get_header("Authorization"))

    def test_the_old_two_argument_form_still_uses_deepseek(self):
        opener = Opener(Response(b'{"data": []}'))
        self.assertEqual(api_key.check("sk-123456", opener), "ok")
        self.assertEqual(opener.calls[0][0].full_url, "https://api.deepseek.com/models")


if __name__ == "__main__":
    unittest.main()
