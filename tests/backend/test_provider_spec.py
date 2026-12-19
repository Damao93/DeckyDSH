"""Contract tests for docs/dsh-provider-spec.md and docs/security-checklist.md.

These lock the parts of the dsh 0.2.2-rc.2 provider contract the plugin relies on:
the preset table, the generated acp.patch.yml rows, per-provider key isolation, the
minimal child-process environment, and the fact that no RPC returns a plaintext key.
"""
from __future__ import annotations

import asyncio
import json
import os
import stat
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

import agent_context
import api_key
import chat
import main
import models
import paths
import plugin_settings
import providers
import runtime

try:
    import yaml
except ImportError:  # PyYAML is not a plugin dependency; only the structure check uses it.
    yaml = None

KEY = "sk-contract-test-1234567890"


def settings_with(preset="deepseek", **provider):
    values = dict(plugin_settings.DEFAULTS)
    block = providers.default_provider(preset)
    block.update(provider)
    values["provider"] = block
    return values


class FakeResponse:
    def __init__(self, body=b""):
        if isinstance(body, (dict, list)):
            body = json.dumps(body).encode("utf-8")
        elif isinstance(body, str):
            body = body.encode("utf-8")
        self.body = body
        self.closed = False

    def read(self, limit=-1):
        return self.body if limit < 0 else self.body[:limit]

    def close(self):
        self.closed = True

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
        return False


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


def http_error(code):
    return urllib.error.HTTPError("https://api.example.com/v1/models", code, "error", {}, None)


class PresetContractTest(unittest.TestCase):
    def test_the_seven_presets_match_the_spec_table(self):
        expected = {
            "deepseek": ("deepseek-official", "DEEPSEEK_API_KEY", "openai-completions",
                         "https://api.deepseek.com", True, True),
            "openai": ("decky-openai", "OPENAI_API_KEY", "openai-completions",
                       "https://api.openai.com/v1", True, False),
            "openrouter": ("decky-openrouter", "OPENROUTER_API_KEY", "openai-completions",
                           "https://openrouter.ai/api/v1", True, False),
            "gemini": ("decky-gemini", "GEMINI_API_KEY", "google-generative-ai",
                       "https://generativelanguage.googleapis.com/v1beta", True, False),
            "siliconflow": ("decky-siliconflow", "SILICONFLOW_API_KEY", "openai-completions",
                            "https://api.siliconflow.cn/v1", True, False),
            "ollama": ("decky-ollama", None, "openai-completions",
                       "http://127.0.0.1:11434/v1", False, False),
            "custom": ("decky-custom", "DECKYDSH_CUSTOM_API_KEY", "openai-completions",
                       "", False, False),
        }
        self.assertEqual(providers.PRESET_ORDER, tuple(expected))
        for name, (route, env_name, protocol, base_url, needs_key, fixed) in expected.items():
            with self.subTest(preset=name):
                info = providers.PRESETS[name]
                self.assertEqual(info["route"], route)
                self.assertEqual(info["env_name"], env_name)
                self.assertEqual(info["protocol"], protocol)
                self.assertEqual(info["base_url"], base_url)
                self.assertEqual(info["needs_key"], needs_key)
                self.assertEqual(info["fixed_base_url"], fixed)
                self.assertIn(protocol, info["protocols"])

    def test_custom_supports_exactly_the_four_documented_protocols(self):
        self.assertEqual(providers.PRESETS["custom"]["protocols"], providers.PROTOCOLS)
        self.assertEqual(providers.PROTOCOLS, (
            "openai-completions", "openai-responses", "anthropic-messages", "google-generative-ai"))


class PatchContractTest(unittest.TestCase):
    def patch(self, preset="deepseek", has_key=None, **provider):
        return providers.acp_patch(settings_with(preset, **provider), has_key=has_key)

    @unittest.skipIf(yaml is None, "PyYAML is not installed")
    def test_deepseek_patch_has_the_four_rows_and_no_pi_ai_route(self):
        rows = yaml.safe_load(self.patch("deepseek"))
        self.assertEqual([row["id"] for row in rows],
                         ["permission", "session-log-deepseek", "system-prompt", "acp"])
        self.assertEqual(rows[0]["config"]["presets"], {
            "read-only": {"sandbox": "read-only", "approval": "ask"},
            "workspace-write": {"sandbox": "workspace-write", "approval": "ask"},
            "danger-full-access": {"sandbox": "danger-full-access", "approval": "never"},
        })
        self.assertEqual(rows[1], {"id": "session-log-deepseek", "disabled": True})
        self.assertEqual(rows[2]["config"]["personaPrefix"], agent_context.PERSONA)
        self.assertEqual(rows[3]["config"],
                         {"provider": "deepseek-official", "model": "deepseek-flash"})

    @unittest.skipIf(yaml is None, "PyYAML is not installed")
    def test_a_custom_route_is_used_by_acp_and_declares_every_model(self):
        patch = self.patch("custom", has_key=True, protocol="anthropic-messages",
                           base_url="https://proxy.test/v1/", model="claude-3-5-sonnet",
                           models=[{"id": "claude-3-5-sonnet", "name": "Claude"},
                                   {"id": "claude-3-7-sonnet"}])
        rows = yaml.safe_load(patch)
        by_id = {row["id"]: row for row in rows}
        self.assertEqual([row["id"] for row in rows],
                         ["permission", "session-log-deepseek", "system-prompt", "llm-pi-ai", "acp"])
        self.assertEqual(by_id["acp"]["config"],
                         {"provider": "decky-custom", "model": "claude-3-5-sonnet"})
        route = by_id["llm-pi-ai"]["config"]["providers"]["decky-custom"]
        self.assertEqual(route["api"], "anthropic-messages")
        self.assertEqual(route["baseURL"], "https://proxy.test/v1")
        self.assertEqual(route["apiKeyEnv"], "DECKYDSH_CUSTOM_API_KEY")
        self.assertEqual(route["models"], [
            {"id": "claude-3-5-sonnet", "input": ["text", "image"]},
            {"id": "claude-3-7-sonnet", "input": ["text", "image"]},
        ])
        self.assertNotIn(KEY, patch)

    def test_api_key_env_is_only_written_when_that_provider_has_a_key(self):
        self.assertNotIn("apiKeyEnv", self.patch("openai", has_key=False, model="gpt-4o"))
        self.assertIn("apiKeyEnv: OPENAI_API_KEY", self.patch("openai", has_key=True, model="gpt-4o"))
        ollama = self.patch("ollama", has_key=True, model="llama3")
        self.assertNotIn("apiKeyEnv", ollama)
        self.assertIn("baseURL: http://127.0.0.1:11434/v1", ollama)

    @unittest.skipIf(yaml is None, "PyYAML is not installed")
    def test_vision_off_sends_text_only_inputs(self):
        rows = yaml.safe_load(self.patch("openai", has_key=False, model="gpt-4o",
                                         vision_enabled=False))
        route = rows[-2]["config"]["providers"]["decky-openai"]
        self.assertEqual(route["models"], [{"id": "gpt-4o", "input": ["text"]}])

    def test_an_empty_model_list_falls_back_to_the_selected_model(self):
        patch = self.patch("openai", has_key=False, model="gpt-4o", models=[])
        self.assertIn("          - id: gpt-4o\n            input: [text, image]\n", patch)

    def test_a_missing_model_and_custom_base_url_are_refused(self):
        with self.assertRaises(ValueError):
            self.patch("custom", has_key=False, base_url="https://proxy.test/v1", model="", models=[])
        with self.assertRaises(ValueError):
            self.patch("custom", has_key=False, base_url="", model="m")

    def test_chat_profile_patch_translates_a_provider_error(self):
        with self.assertRaises(chat.ChatError) as caught:
            chat.profile_patch(settings_with("custom", base_url="", model="m"))
        self.assertEqual(caught.exception.code, "start_failed")


class KeyStorageContractTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.patcher = mock.patch.object(paths, "DSH_HOME", Path(self.temp.name))
        self.patcher.start()
        self.addCleanup(self.patcher.stop)

    def test_each_provider_has_its_own_line_and_removal_keeps_the_others(self):
        api_key.save("sk-deep", "DEEPSEEK_API_KEY")
        api_key.save("sk-openai", "OPENAI_API_KEY")
        self.assertEqual(api_key.read("DEEPSEEK_API_KEY"), "sk-deep")
        self.assertEqual(api_key.read("OPENAI_API_KEY"), "sk-openai")
        self.assertTrue(api_key.remove("OPENAI_API_KEY"))
        self.assertEqual(api_key.read("DEEPSEEK_API_KEY"), "sk-deep")
        self.assertEqual(api_key.read("OPENAI_API_KEY"), "")

    @unittest.skipIf(os.name != "posix", "POSIX permission bits are not meaningful on Windows")
    def test_the_env_file_is_owner_only(self):
        api_key.save("sk-deep", "DEEPSEEK_API_KEY")
        self.assertEqual(stat.S_IMODE(api_key.env_file().stat().st_mode), 0o600)

    def test_the_masked_value_never_reveals_the_key(self):
        self.assertEqual(api_key.mask(""), "")
        self.assertEqual(api_key.mask("short"), "****")
        masked = api_key.mask(KEY)
        self.assertEqual(masked, "sk-****7890")
        self.assertNotIn(KEY, masked)

    def test_invalid_key_text_and_env_names_are_refused(self):
        for bad in ("", "sk test", "sk-test\nX=1", "sk-test\"", "x" * 257):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    api_key.clean(bad)
        for name in ("", "lowercase", "1ABC", "A-B", None):
            with self.subTest(name=name):
                with self.assertRaises(ValueError):
                    api_key.read(name)


class SettingsContractTest(unittest.TestCase):
    def test_legacy_model_is_migrated_without_writing_the_file(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "settings.json"
            path.write_text(json.dumps({"model": "deepseek-v4-pro"}), encoding="utf-8")
            before = path.read_bytes()
            values = plugin_settings.load(path)
            self.assertEqual(values["provider"]["preset"], "deepseek")
            self.assertEqual(values["provider"]["model"], "deepseek-v4-pro")
            self.assertEqual(values["schema_version"], plugin_settings.SCHEMA_VERSION)
            self.assertEqual(path.read_bytes(), before)

    def test_saved_settings_contain_no_key_material(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "settings.json"
            values = plugin_settings.save({
                "workspace": str(Path(temp) / "workspace"),
                "provider": dict(providers.default_provider("openai"), model="gpt-4o"),
            }, path)
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("sk-", text)
            self.assertNotIn("api_key", text)
            self.assertEqual(values["schema_version"], plugin_settings.SCHEMA_VERSION)
            self.assertEqual(values["provider"]["preset"], "openai")

    def test_full_access_requires_the_risk_confirmation(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "settings.json"
            with self.assertRaises(ValueError):
                plugin_settings.save({
                    "workspace": str(Path(temp) / "workspace"),
                    "default_permission": "danger-full-access",
                }, path)


class ModelListContractTest(unittest.TestCase):
    def fetch(self, protocol, base_url, payload, key=KEY):
        opener = FakeOpener(FakeResponse(payload))
        result = models.fetch(protocol, base_url, key, opener=opener)
        return result, opener

    def test_the_three_protocol_families_use_the_documented_url_and_header(self):
        result, opener = self.fetch("openai-completions", "https://api.example.com/v1",
                                    {"data": [{"id": "gpt-4o"}]})
        self.assertEqual(opener.request.full_url, "https://api.example.com/v1/models")
        self.assertEqual(opener.headers()["authorization"], f"Bearer {KEY}")
        self.assertEqual(result["models"], [{"id": "gpt-4o"}])

        result, opener = self.fetch("anthropic-messages", "https://api.anthropic.com/v1",
                                    {"data": [{"id": "claude", "display_name": "Claude"}]})
        self.assertEqual(opener.request.full_url,
                         "https://api.anthropic.com/v1/models?limit=1000")
        self.assertEqual(opener.headers()["x-api-key"], KEY)
        self.assertEqual(opener.headers()["anthropic-version"], "2023-06-01")
        self.assertNotIn("authorization", opener.headers())
        self.assertEqual(result["models"], [{"id": "claude", "name": "Claude"}])

        result, opener = self.fetch("google-generative-ai", "https://generativelanguage.googleapis.com/v1beta",
                                    {"models": [{"name": "models/gemini-2.5-pro",
                                                 "displayName": "Gemini 2.5 Pro"}]})
        self.assertEqual(opener.request.full_url,
                         "https://generativelanguage.googleapis.com/v1beta/models?pageSize=1000")
        self.assertEqual(opener.headers()["x-goog-api-key"], KEY)
        self.assertEqual(result["models"], [{"id": "gemini-2.5-pro", "name": "Gemini 2.5 Pro"}])
        for response in (result,):
            self.assertNotIn(KEY, json.dumps(response))

    def test_http_status_maps_to_the_four_documented_states(self):
        for code, status in ((401, "invalid"), (403, "invalid"), (404, "unsupported"),
                             (405, "unsupported"), (501, "unsupported"), (429, "network"),
                             (500, "network"), (503, "network")):
            with self.subTest(code=code):
                opener = FakeOpener(error=http_error(code))
                result = models.fetch("openai-completions", "https://api.example.com/v1", KEY,
                                      opener=opener)
                self.assertEqual(result["status"], status)
                self.assertNotIn(KEY, json.dumps(result))

    def test_empty_and_unusable_lists_are_distinguished(self):
        self.assertEqual(self.fetch("openai-completions", "https://api.example.com/v1",
                                    {"data": []})[0]["status"], "empty")
        self.assertEqual(self.fetch("openai-completions", "https://api.example.com/v1",
                                    {"data": [{"id": "bad id"}]})[0]["status"], "unsupported")
        self.assertEqual(self.fetch("openai-completions", "https://api.example.com/v1",
                                    b"<html>no</html>")[0]["status"], "unsupported")

    def test_the_response_size_limit_is_four_mib(self):
        with mock.patch.object(models, "LIMIT", 10):
            result = models.fetch("openai-completions", "https://api.example.com/v1", KEY,
                                  opener=FakeOpener(FakeResponse({"data": [{"id": "gpt-4o"}]})))
        self.assertEqual(result["status"], "unsupported")
        self.assertIn("4 MiB", result["message"])

    def test_connection_test_reports_the_count_without_failing_on_a_missing_model(self):
        opener = FakeOpener(FakeResponse({"data": [{"id": "a"}, {"id": "b"}]}))
        result = models.test("openai-completions", "https://api.example.com/v1", KEY, "missing",
                             opener=opener)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["model_count"], 2)
        self.assertIn("missing", result["message"])
        self.assertNotIn(KEY, json.dumps(result))


class KeyCheckContractTest(unittest.TestCase):
    def test_the_old_call_form_still_checks_the_deepseek_endpoint(self):
        opener = FakeOpener(FakeResponse({"data": []}))
        self.assertEqual(api_key.check("sk-test", opener), "ok")
        self.assertEqual(opener.request.full_url, api_key.CHECK_URL)
        self.assertEqual(opener.headers()["authorization"], "Bearer sk-test")

    def test_a_protocol_uses_that_providers_model_list_and_maps_the_states(self):
        for status, expected in (("ok", "ok"), ("empty", "ok"), ("invalid", "invalid"),
                                 ("unsupported", "unsupported"), ("network", "network")):
            with self.subTest(status=status):
                with mock.patch.object(models, "fetch", return_value={
                        "status": status, "message": "", "models": []}) as fetch:
                    result = api_key.check("sk-test", "openai-completions",
                                           "https://api.example.com/v1", opener=object())
                self.assertEqual(result, expected)
                fetch.assert_called_once_with("openai-completions", "https://api.example.com/v1",
                                              "sk-test", opener=mock.ANY, timeout=api_key.TIMEOUT)

    def test_a_malformed_key_is_rejected_before_a_request(self):
        opener = FakeOpener()
        self.assertEqual(api_key.check("sk-test\nX: 1", opener=opener), "malformed")
        self.assertEqual(api_key.check("", opener=opener), "invalid")
        self.assertEqual(opener.calls, [])


class ChatEnvironmentContractTest(unittest.TestCase):
    class FakeProcess:
        def __init__(self, argv, env, cwd, on_notification, on_request, on_exit):
            self.argv, self.env, self.cwd = argv, env, cwd
            self.initialized = False

        def initialize(self, timeout):
            self.initialized = True
            return {"protocolVersion": 1}

        def stop(self, timeout=1.0):
            pass

    def test_only_the_current_provider_key_reaches_the_child_and_vision_off_drops_screenshots(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            values = settings_with("openai", model="gpt-4o", vision_enabled=False)
            with mock.patch.object(plugin_settings, "load", return_value=values), \
                    mock.patch.object(paths, "DATA_DIR", root / "data"), \
                    mock.patch.object(chat, "PATCH_FILE", root / "data" / "acp.patch.yml"), \
                    mock.patch.object(runtime, "load_manifest", return_value={
                        "dsh": "0.2.2-rc.2", "assets": {"linux-x64": {"sha256": "x"}}}), \
                    mock.patch.object(runtime, "platform_key", return_value="linux-x64"), \
                    mock.patch.object(runtime, "is_installed", return_value=True), \
                    mock.patch.object(runtime, "executable", return_value=Path(temp) / "dsh"), \
                    mock.patch.object(chat.installer, "dsh_environment", return_value={"PATH": "x"}), \
                    mock.patch.object(chat.agent_context, "write_instructions"), \
                    mock.patch.object(chat.agent_context, "environment", return_value={
                        "DSH_SCREENSHOT_DIR": str(root / "screenshots"),
                        "DSH_ACTIVITY_DIR": str(root / "activity")}), \
                    mock.patch.object(chat.api_key, "read", return_value="sk-openai"), \
                    mock.patch.object(chat.api_key, "has", return_value=True):
                service = chat.ChatService(self.FakeProcess, root / "chats")
                process = service._start()
            self.assertTrue(process.initialized)
            self.assertEqual(process.env["OPENAI_API_KEY"], "sk-openai")
            self.assertNotIn("DEEPSEEK_API_KEY", process.env)
            self.assertNotIn("DSH_SCREENSHOT_DIR", process.env)
            patch = (root / "data" / "acp.patch.yml").read_text(encoding="utf-8")
            self.assertIn("provider: decky-openai", patch)
            self.assertNotIn("sk-openai", patch)
            self.assertNotIn("DEEPSEEK_API_KEY", patch)


class RpcKeyContractTest(unittest.TestCase):
    def test_the_saved_key_is_reused_only_for_the_saved_protocol_and_endpoint(self):
        values = settings_with("openai", model="gpt-4o")
        with mock.patch.object(main.plugin_settings, "load", return_value=values), \
                mock.patch.object(main.api_key, "read", return_value="sk-saved") as read:
            self.assertEqual(main._saved_key("openai-completions", "https://api.openai.com/v1/"),
                             "sk-saved")
            self.assertEqual(main._saved_key("openai-responses", "https://api.openai.com/v1"), "")
            self.assertEqual(main._saved_key("openai-completions", "https://evil.test/v1"), "")
            self.assertEqual(main._saved_key("openai-completions", "not a url"), "")
            self.assertEqual(read.call_args.args, ("OPENAI_API_KEY",))

    def test_an_ollama_route_never_borrows_a_key(self):
        values = settings_with("ollama", model="llama3")
        with mock.patch.object(main.plugin_settings, "load", return_value=values), \
                mock.patch.object(main.api_key, "read", return_value="sk-saved") as read:
            self.assertEqual(main._saved_key("openai-completions", "http://127.0.0.1:11434/v1"), "")
            read.assert_not_called()

    def test_save_and_clear_use_the_current_provider_env_name(self):
        values = settings_with("openai", model="gpt-4o")
        plugin = main.Plugin()
        with mock.patch.object(main.plugin_settings, "load", return_value=values), \
                mock.patch.object(main.api_key, "save") as save, \
                mock.patch.object(main.api_key, "remove", return_value=True) as remove, \
                mock.patch.object(main.CHAT, "restart") as restart:
            self.assertTrue(asyncio.run(plugin.save_api_key("sk-new")))
            save.assert_called_once_with("sk-new", "OPENAI_API_KEY")
            self.assertTrue(asyncio.run(plugin.clear_api_key()))
            remove.assert_called_once_with("OPENAI_API_KEY")
            self.assertEqual(restart.call_count, 2)

    def test_get_settings_returns_only_the_masked_value(self):
        values = settings_with("openai", model="gpt-4o")
        with mock.patch.object(main.plugin_settings, "load", return_value=values), \
                mock.patch.object(main.api_key, "read", return_value=KEY):
            result = asyncio.run(main.Plugin().get_settings())
        self.assertTrue(result["has_api_key"])
        self.assertEqual(result["api_key_masked"], api_key.mask(KEY))
        self.assertNotIn(KEY, json.dumps(result))


if __name__ == "__main__":
    unittest.main()
