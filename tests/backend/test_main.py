"""The Decky RPC surface: key hand-off to the frontend, per-provider keys, model caching."""
import asyncio
import json
import shutil
import tempfile
import unittest
import urllib.parse
from pathlib import Path
from unittest import mock

import api_key
import key_handoff
import main
import paths
import plugin_settings
import providers


class MainTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: shutil.rmtree(self.root, ignore_errors=True))
        self.settings = self.root / "settings.json"
        self.dsh_home = self.root / "dsh"
        self.workspace = self.root / "workspace"
        for patcher in (mock.patch.object(paths, "SETTINGS_FILE", self.settings),
                        mock.patch.object(paths, "DSH_HOME", self.dsh_home)):
            patcher.start()
            self.addCleanup(patcher.stop)
        self.addCleanup(main.KEY_HANDOFF.stop)
        self.plugin = main.Plugin()

    def run_async(self, coroutine):
        return asyncio.run(coroutine)

    def configure(self, provider=None):
        changes = {"workspace": str(self.workspace)}
        if provider is not None:
            changes["provider"] = provider
        return plugin_settings.save(changes)

    def draft_target(self, preset="custom", protocol="openai-completions",
                     base_url="https://proxy.test/v1"):
        return providers.key_target({"preset": preset, "protocol": protocol, "base_url": base_url})

    def raw_target(self, preset="custom", protocol="openai-completions",
                   base_url="https://proxy.test/v1"):
        return {"preset": preset, "protocol": protocol, "base_url": base_url}

    def saved_target_handoff(self, target, key="sk-draft-1234567890"):
        handoff = key_handoff.KeyHandoff(
            check=lambda key, target: "ok",
            save=lambda key, target: api_key.save(key, target["env_name"]),
            address=lambda: "127.0.0.1", ports=range(18900, 18920))
        self.addCleanup(handoff.stop)
        state = handoff.start("en", "自定义", target)
        self.assertEqual(state["phase"], "waiting")
        token = urllib.parse.parse_qs(urllib.parse.urlsplit(state["url"]).query)["t"][0]
        self.assertEqual(handoff._receive(token, key), (200, "ok"))
        return handoff

    def test_get_settings_reports_the_masked_key_never_the_key(self):
        self.configure()
        secret = "sk-deepseek-1234567890"
        api_key.save(secret, "DEEPSEEK_API_KEY")
        result = self.run_async(self.plugin.get_settings())
        self.assertIs(result["has_api_key"], True)
        self.assertEqual(result["api_key_masked"], "sk-****7890")
        self.assertNotIn(secret, json.dumps(result))
        self.assertNotIn(secret, self.settings.read_text(encoding="utf-8"))

    def test_get_settings_reads_the_key_of_the_current_provider(self):
        self.configure({"preset": "openai", "model": "gpt-4o"})
        api_key.save("sk-deepseek-1234567890", "DEEPSEEK_API_KEY")
        api_key.save("sk-openai-abcdefgh", "OPENAI_API_KEY")
        result = self.run_async(self.plugin.get_settings())
        self.assertEqual(result["api_key_masked"], "sk-****efgh")
        self.assertNotIn("sk-openai-abcdefgh", json.dumps(result))
        self.assertNotIn("sk-deepseek-1234567890", json.dumps(result))

    def test_get_settings_without_a_key(self):
        self.configure()
        result = self.run_async(self.plugin.get_settings())
        self.assertIs(result["has_api_key"], False)
        self.assertEqual(result["api_key_masked"], "")

    def test_a_local_provider_has_no_key_even_when_other_keys_exist(self):
        self.configure({"preset": "ollama", "model": "llama3"})
        api_key.save("sk-deepseek-1234567890", "DEEPSEEK_API_KEY")
        result = self.run_async(self.plugin.get_settings())
        self.assertIs(result["has_api_key"], False)
        self.assertEqual(result["api_key_masked"], "")
        self.assertNotIn("sk-deepseek-1234567890", json.dumps(result))

    def test_save_api_key_writes_the_current_providers_variable_and_restarts(self):
        self.configure({"preset": "openai", "model": "gpt-4o"})
        with mock.patch.object(main.CHAT, "restart") as restart:
            saved = self.run_async(self.plugin.save_api_key("sk-openai-111122223333"))
        self.assertIs(saved, True)
        self.assertEqual(api_key.read("OPENAI_API_KEY"), "sk-openai-111122223333")
        self.assertEqual(api_key.read("DEEPSEEK_API_KEY"), "")
        self.assertEqual(restart.call_count, 1)
        self.assertNotIn("sk-openai-111122223333", self.settings.read_text(encoding="utf-8"))

    def test_save_api_key_rejects_bad_keys_without_restarting(self):
        self.configure({"preset": "openai", "model": "gpt-4o"})
        with mock.patch.object(main.CHAT, "restart") as restart:
            self.assertIs(self.run_async(self.plugin.save_api_key("bad key")), False)
            self.assertIs(self.run_async(self.plugin.save_api_key(123)), False)
            self.assertIs(self.run_async(self.plugin.save_api_key("")), False)
        self.assertEqual(restart.call_count, 0)
        self.assertEqual(api_key.read("OPENAI_API_KEY"), "")

    def test_save_api_key_on_a_local_provider_is_refused(self):
        self.configure({"preset": "ollama", "model": "llama3"})
        with mock.patch.object(main.CHAT, "restart") as restart:
            saved = self.run_async(self.plugin.save_api_key("sk-should-not-be-stored"))
        self.assertIs(saved, False)
        self.assertEqual(restart.call_count, 0)
        self.assertFalse(self.dsh_home.joinpath(".env").exists())

    def test_clear_api_key_removes_only_the_current_providers_line(self):
        self.configure({"preset": "openai", "model": "gpt-4o"})
        api_key.save("sk-deepseek-1234567890", "DEEPSEEK_API_KEY")
        api_key.save("sk-openai-abcdefgh", "OPENAI_API_KEY")
        with mock.patch.object(main.CHAT, "restart") as restart:
            removed = self.run_async(self.plugin.clear_api_key())
        self.assertIs(removed, True)
        self.assertEqual(api_key.read("OPENAI_API_KEY"), "")
        self.assertEqual(api_key.read("DEEPSEEK_API_KEY"), "sk-deepseek-1234567890")
        self.assertEqual(restart.call_count, 1)
        with mock.patch.object(main.CHAT, "restart") as restart:
            self.assertIs(self.run_async(self.plugin.clear_api_key()), False)
        self.assertEqual(restart.call_count, 0)

    def test_clear_api_key_on_a_local_provider_is_refused(self):
        self.configure({"preset": "ollama", "model": "llama3"})
        api_key.save("sk-deepseek-1234567890", "DEEPSEEK_API_KEY")
        with mock.patch.object(main.CHAT, "restart") as restart:
            removed = self.run_async(self.plugin.clear_api_key())
        self.assertIs(removed, False)
        self.assertEqual(api_key.read("DEEPSEEK_API_KEY"), "sk-deepseek-1234567890")
        self.assertEqual(restart.call_count, 0)

    def test_check_api_key_uses_the_deepseek_endpoint_for_the_deepseek_preset(self):
        self.configure()
        with mock.patch.object(main.api_key, "check", return_value="ok") as check:
            result = self.run_async(self.plugin.check_api_key("sk-deepseek-test"))
        self.assertEqual(result, "ok")
        check.assert_called_once_with("sk-deepseek-test")

    def test_check_api_key_uses_the_current_providers_protocol_and_base_url(self):
        cases = (
            ({"preset": "openai", "model": "gpt-4o"},
             "openai-completions", "https://api.openai.com/v1"),
            ({"preset": "gemini", "model": "gemini-2.5-pro"},
             "google-generative-ai", "https://generativelanguage.googleapis.com/v1beta"),
            ({"preset": "custom", "protocol": "anthropic-messages",
              "base_url": "https://proxy.test/v1", "model": "claude-test"},
             "anthropic-messages", "https://proxy.test/v1"),
        )
        for provider, protocol, base_url in cases:
            with self.subTest(preset=provider["preset"]):
                self.configure(provider)
                with mock.patch.object(main.api_key, "check", return_value="ok") as check:
                    result = self.run_async(self.plugin.check_api_key("sk-provider-test"))
                self.assertEqual(result, "ok")
                check.assert_called_once_with("sk-provider-test", protocol, base_url)

    def test_check_api_key_passes_every_result_through(self):
        for provider in (None, {"preset": "openai", "model": "gpt-4o"}):
            with self.subTest(preset=provider["preset"] if provider else "deepseek"):
                self.configure(provider)
                for result in ("ok", "invalid", "malformed", "unsupported", "network"):
                    with self.subTest(result=result):
                        with mock.patch.object(main.api_key, "check", return_value=result):
                            self.assertEqual(
                                self.run_async(self.plugin.check_api_key("sk-test")), result)

    def test_key_handoff_checks_and_saves_with_the_current_provider(self):
        self.configure({"preset": "openai", "model": "gpt-4o"})
        with mock.patch.object(main.api_key, "check", return_value="ok") as check:
            self.assertEqual(main.KEY_HANDOFF._check("sk-openai-handoff"), "ok")
        check.assert_called_once_with("sk-openai-handoff", "openai-completions",
                                      "https://api.openai.com/v1")
        main.KEY_HANDOFF._save("sk-openai-handoff")
        self.assertEqual(api_key.read("OPENAI_API_KEY"), "sk-openai-handoff")
        self.assertEqual(api_key.read("DEEPSEEK_API_KEY"), "")

    def test_key_handoff_keeps_the_deepseek_endpoint_for_the_deepseek_preset(self):
        self.configure()
        with mock.patch.object(main.api_key, "check", return_value="ok") as check:
            self.assertEqual(main.KEY_HANDOFF._check("sk-deepseek-handoff"), "ok")
        check.assert_called_once_with("sk-deepseek-handoff")
        main.KEY_HANDOFF._save("sk-deepseek-handoff")
        self.assertEqual(api_key.read("DEEPSEEK_API_KEY"), "sk-deepseek-handoff")

    def test_key_handoff_check_passes_every_result_through(self):
        self.configure({"preset": "openai", "model": "gpt-4o"})
        target = self.draft_target()
        for result in ("ok", "invalid", "malformed", "unsupported", "network"):
            with self.subTest(result=result):
                with mock.patch.object(main.api_key, "check", return_value=result):
                    self.assertEqual(main.KEY_HANDOFF._check("sk-test"), result)
                    self.assertEqual(main.KEY_HANDOFF._check("sk-test", target), result)

    def test_an_unsupported_draft_key_is_saved_and_reported_as_saved_unverified(self):
        self.configure()
        target = self.draft_target()
        handoff = key_handoff.KeyHandoff(
            check=main._handoff_check, save=main._handoff_save,
            address=lambda: "127.0.0.1", ports=range(18920, 18940))
        self.addCleanup(handoff.stop)
        state = handoff.start("zh-CN", "自定义", target)
        token = urllib.parse.parse_qs(urllib.parse.urlsplit(state["url"]).query)["t"][0]
        with mock.patch.object(main.api_key, "check", return_value="unsupported") as check:
            self.assertEqual(handoff._receive(token, "sk-draft-1234567890"),
                             (200, "saved_unverified"))
        check.assert_called_once_with("sk-draft-1234567890", "openai-completions",
                                      "https://proxy.test/v1")
        self.assertEqual(handoff.snapshot(), {"phase": "saved", "url": None})
        self.assertEqual(handoff.saved_target(), target)
        self.assertEqual(api_key.read("DECKYDSH_CUSTOM_API_KEY"), "sk-draft-1234567890")

    def test_a_malformed_draft_key_is_not_saved(self):
        self.configure()
        target = self.draft_target()
        handoff = key_handoff.KeyHandoff(
            check=main._handoff_check, save=main._handoff_save,
            address=lambda: "127.0.0.1", ports=range(18920, 18940))
        self.addCleanup(handoff.stop)
        state = handoff.start("zh-CN", "自定义", target)
        token = urllib.parse.parse_qs(urllib.parse.urlsplit(state["url"]).query)["t"][0]
        self.assertEqual(handoff._receive(token, "sk-中文"), (200, "malformed"))
        self.assertEqual(handoff.snapshot()["phase"], "waiting")
        self.assertIsNone(handoff.saved_target())
        self.assertFalse(self.dsh_home.joinpath(".env").exists())

    def test_key_handoff_is_unavailable_for_a_provider_without_a_key(self):
        self.configure({"preset": "ollama", "model": "llama3"})
        with mock.patch.object(main.api_key, "check") as check, \
                mock.patch.object(main.api_key, "save") as save:
            state = self.run_async(self.plugin.key_handoff_start("en"))
        self.assertEqual(state, {"phase": "unavailable", "url": None})
        check.assert_not_called()
        save.assert_not_called()
        self.assertFalse(self.dsh_home.joinpath(".env").exists())

    def test_key_handoff_start_passes_the_provider_name_to_the_handoff(self):
        waiting = {"phase": "waiting", "url": "http://192.0.2.10:8765/?t=token"}
        with mock.patch.object(main.KEY_HANDOFF, "start", return_value=waiting) as start:
            state = self.run_async(self.plugin.key_handoff_start("zh-CN", "OpenRouter"))
            self.assertEqual(state, waiting)
            start.assert_called_once_with("zh-CN", "OpenRouter")
        with mock.patch.object(main.KEY_HANDOFF, "start", return_value=waiting) as start:
            state = self.run_async(self.plugin.key_handoff_start("en"))
            self.assertEqual(state, waiting)
            start.assert_called_once_with("en", "")

    def test_key_handoff_start_forwards_a_normalized_draft_target(self):
        waiting = {"phase": "waiting", "url": "http://192.0.2.10:8765/?t=token"}
        target = {"preset": "custom", "protocol": "anthropic-messages",
                  "base_url": "https://Proxy.Test/v1/"}
        with mock.patch.object(main.KEY_HANDOFF, "start", return_value=waiting) as start:
            state = self.run_async(self.plugin.key_handoff_start("zh-CN", "自定义", target))
        self.assertEqual(state, waiting)
        start.assert_called_once_with("zh-CN", "自定义", {
            "preset": "custom", "protocol": "anthropic-messages",
            "base_url": "https://proxy.test/v1", "env_name": "DECKYDSH_CUSTOM_API_KEY"})

    def test_key_handoff_checks_a_draft_target_with_its_protocol_and_base_url(self):
        target = self.draft_target(protocol="anthropic-messages")
        with mock.patch.object(main.api_key, "check", return_value="ok") as check:
            self.assertEqual(main.KEY_HANDOFF._check("sk-draft", target), "ok")
        check.assert_called_once_with("sk-draft", "anthropic-messages", "https://proxy.test/v1")
        with mock.patch.object(main.api_key, "check", return_value="ok") as check:
            self.assertEqual(main.KEY_HANDOFF._check(
                "sk-deepseek", self.draft_target(preset="deepseek", base_url="https://api.deepseek.com")), "ok")
        check.assert_called_once_with("sk-deepseek")

    def test_key_handoff_saves_a_draft_target_under_its_own_variable(self):
        self.configure({"preset": "openai", "model": "gpt-4o"})
        main.KEY_HANDOFF._save("sk-draft-1234567890", self.draft_target())
        self.assertEqual(api_key.read("DECKYDSH_CUSTOM_API_KEY"), "sk-draft-1234567890")
        self.assertEqual(api_key.read("OPENAI_API_KEY"), "")
        self.assertEqual(api_key.read("DEEPSEEK_API_KEY"), "")

    def test_an_invalid_draft_target_invalidates_the_handoff_and_its_key(self):
        self.configure({"preset": "openai", "model": "gpt-4o"})
        handoff = self.saved_target_handoff(self.draft_target())
        with mock.patch.object(main, "KEY_HANDOFF", handoff):
            self.assertEqual(main._saved_key("openai-completions", "https://proxy.test/v1"),
                             "sk-draft-1234567890")
            state = self.run_async(self.plugin.key_handoff_start("en", "自定义", {"preset": "custom"}))
            self.assertEqual(state, {"phase": "unavailable", "url": None})
            self.assertEqual(handoff.snapshot(), {"phase": "unavailable", "url": None})
            self.assertIsNone(handoff.saved_target())
            self.assertEqual(main._saved_key("openai-completions", "https://proxy.test/v1"), "")

    def test_a_saved_draft_target_supplies_its_key_only_to_the_matching_endpoint(self):
        self.configure({"preset": "openai", "model": "gpt-4o"})
        handoff = self.saved_target_handoff(self.draft_target())
        with mock.patch.object(main, "KEY_HANDOFF", handoff):
            self.assertEqual(main._saved_key("openai-completions", "https://proxy.test/v1/"),
                             "sk-draft-1234567890")
            self.assertEqual(main._saved_key("anthropic-messages", "https://proxy.test/v1"), "")
            self.assertEqual(main._saved_key("openai-completions", "https://other.test/v1"), "")

    def test_a_draft_target_key_is_not_used_before_the_key_is_saved(self):
        self.configure({"preset": "openai", "model": "gpt-4o"})
        api_key.save("sk-custom-1234567890", "DECKYDSH_CUSTOM_API_KEY")
        handoff = key_handoff.KeyHandoff(
            check=lambda key, target: "ok",
            save=lambda key, target: api_key.save(key, target["env_name"]),
            address=lambda: "127.0.0.1", ports=range(18900, 18920))
        self.addCleanup(handoff.stop)
        with mock.patch.object(main, "KEY_HANDOFF", handoff):
            self.assertEqual(handoff.start("en", "自定义", self.draft_target())["phase"], "waiting")
            self.assertEqual(main._saved_key("openai-completions", "https://proxy.test/v1"), "")
            handoff.invalidate()
            self.assertEqual(main._saved_key("openai-completions", "https://proxy.test/v1"), "")

    def test_the_saved_endpoint_wins_over_a_saved_draft_target(self):
        self.configure({"preset": "openai", "protocol": "openai-completions",
                        "base_url": "https://proxy.test/v1", "model": "gpt-4o"})
        api_key.save("sk-saved-openai-1234", "OPENAI_API_KEY")
        handoff = self.saved_target_handoff(self.draft_target())
        with mock.patch.object(main, "KEY_HANDOFF", handoff):
            self.assertEqual(main._saved_key("openai-completions", "https://proxy.test/v1"),
                             "sk-saved-openai-1234")

    def test_fetch_models_for_a_saved_draft_target_uses_the_target_key_without_caching(self):
        self.configure({"preset": "openai", "model": "gpt-4o"})
        handoff = self.saved_target_handoff(self.draft_target())
        before = self.settings.read_bytes()
        result = {"status": "ok", "models": [{"id": "draft-model"}], "message": "ok"}
        with mock.patch.object(main, "KEY_HANDOFF", handoff), \
                mock.patch.object(main.models, "fetch", return_value=result) as fetch, \
                mock.patch.object(main.CHAT, "restart") as restart:
            answer = self.run_async(self.plugin.fetch_models(
                "openai-completions", "https://proxy.test/v1", ""))
        self.assertEqual(answer, result)
        self.assertEqual(fetch.call_args.args[2], "sk-draft-1234567890")
        self.assertEqual(self.settings.read_bytes(), before)
        self.assertEqual(restart.call_count, 0)

    def test_test_connection_for_a_saved_draft_target_uses_the_target_key(self):
        self.configure({"preset": "openai", "model": "gpt-4o"})
        handoff = self.saved_target_handoff(self.draft_target())
        answer = {"status": "ok", "message": "ok", "model_count": 1}
        with mock.patch.object(main, "KEY_HANDOFF", handoff), \
                mock.patch.object(main.models, "test", return_value=answer) as test:
            result = self.run_async(self.plugin.test_connection(
                "openai-completions", "https://proxy.test/v1", "", "draft-model"))
        self.assertEqual(result, answer)
        test.assert_called_once_with("openai-completions", "https://proxy.test/v1",
                                     "sk-draft-1234567890", "draft-model")

    def test_key_handoff_stop_without_a_target_keeps_its_old_behavior(self):
        with mock.patch.object(main.KEY_HANDOFF, "stop") as stop, \
                mock.patch.object(main.KEY_HANDOFF, "stop_target") as stop_target:
            self.run_async(self.plugin.key_handoff_stop())
        stop.assert_called_once_with()
        stop_target.assert_not_called()

    def test_key_handoff_stop_with_an_invalid_target_does_not_stop_anything(self):
        with mock.patch.object(main.KEY_HANDOFF, "stop") as stop, \
                mock.patch.object(main.KEY_HANDOFF, "stop_target") as stop_target:
            self.run_async(self.plugin.key_handoff_stop({"preset": "custom"}))
            self.run_async(self.plugin.key_handoff_stop({"preset": "ollama",
                                                         "protocol": "openai-completions",
                                                         "base_url": "http://127.0.0.1:11434/v1"}))
        stop.assert_not_called()
        stop_target.assert_not_called()

    def test_key_handoff_stop_only_stops_the_matching_draft_target(self):
        handoff = key_handoff.KeyHandoff(
            check=lambda key, target: "ok",
            save=lambda key, target: api_key.save(key, target["env_name"]),
            address=lambda: "127.0.0.1", ports=range(18900, 18920))
        self.addCleanup(handoff.stop)
        with mock.patch.object(main, "KEY_HANDOFF", handoff):
            self.assertEqual(self.run_async(self.plugin.key_handoff_start(
                "en", "自定义", self.raw_target()))["phase"], "waiting")
            self.run_async(self.plugin.key_handoff_stop(self.raw_target(
                base_url="https://other.test/v1")))
            self.assertEqual(handoff.snapshot()["phase"], "waiting")
            self.run_async(self.plugin.key_handoff_stop(self.raw_target()))
            self.assertEqual(handoff.snapshot(), {"phase": "off", "url": None})
            self.assertIsNone(handoff.saved_target())

    def test_fetch_models_reuses_the_saved_key_only_for_the_saved_endpoint(self):
        self.configure({"preset": "openai", "model": "gpt-4o"})
        api_key.save("sk-openai-abcdefgh", "OPENAI_API_KEY")
        result = {"status": "ok", "models": [{"id": "gpt-4o"}, {"id": "gpt-4o-mini"}],
                  "message": "已获取 2 个模型"}
        with mock.patch.object(main.models, "fetch", return_value=result) as fetch:
            answer = self.run_async(self.plugin.fetch_models("openai-completions",
                                                             "https://api.openai.com/v1/", ""))
        self.assertEqual(answer, result)
        fetch.assert_called_once_with("openai-completions", "https://api.openai.com/v1/",
                                      "sk-openai-abcdefgh")
        stored = plugin_settings.load()["provider"]
        self.assertEqual(stored["models"], result["models"])
        self.assertTrue(stored["models_fetched_at"].endswith("Z"))

    def test_a_successful_fetch_caches_the_list_and_restarts_the_chat(self):
        self.configure({"preset": "openai", "model": "gpt-4o"})
        api_key.save("sk-openai-abcdefgh", "OPENAI_API_KEY")
        result = {"status": "ok", "models": [{"id": "gpt-4o", "name": "GPT-4o"}], "message": "ok"}
        with mock.patch.object(main.models, "fetch", return_value=result), \
                mock.patch.object(main.CHAT, "restart") as restart:
            self.run_async(self.plugin.fetch_models("openai-completions", "https://api.openai.com/v1",
                                                    "sk-explicit-key"))
        stored = plugin_settings.load()["provider"]
        self.assertEqual(stored["models"], [{"id": "gpt-4o", "name": "GPT-4o"}])
        self.assertIsNotNone(stored["models_fetched_at"])
        self.assertEqual(restart.call_count, 1)

    def test_an_explicit_key_wins_over_the_saved_key(self):
        self.configure({"preset": "openai", "model": "gpt-4o"})
        api_key.save("sk-openai-abcdefgh", "OPENAI_API_KEY")
        result = {"status": "ok", "models": [], "message": "ok"}
        with mock.patch.object(main.models, "fetch", return_value=result) as fetch, \
                mock.patch.object(main.CHAT, "restart"):
            self.run_async(self.plugin.fetch_models("openai-completions", "https://api.openai.com/v1",
                                                    "sk-explicit-key"))
        self.assertEqual(fetch.call_args.args[2], "sk-explicit-key")

    def test_an_unsaved_endpoint_never_borrows_the_saved_key_or_overwrites_the_cache(self):
        self.configure({"preset": "openai", "model": "gpt-4o"})
        api_key.save("sk-openai-abcdefgh", "OPENAI_API_KEY")
        before = self.settings.read_bytes()
        result = {"status": "ok", "models": [{"id": "other-model"}], "message": "ok"}
        with mock.patch.object(main.models, "fetch", return_value=result) as fetch, \
                mock.patch.object(main.CHAT, "restart") as restart:
            self.run_async(self.plugin.fetch_models("openai-completions", "https://proxy.test/v1", ""))
        self.assertEqual(fetch.call_args.args[2], "")
        self.assertEqual(self.settings.read_bytes(), before)
        self.assertEqual(restart.call_count, 0)
        self.assertEqual(plugin_settings.load()["provider"]["models"], [])

    def test_a_different_protocol_never_borrows_the_saved_key_or_overwrites_the_cache(self):
        self.configure({"preset": "openai", "model": "gpt-4o"})
        api_key.save("sk-openai-abcdefgh", "OPENAI_API_KEY")
        before = self.settings.read_bytes()
        result = {"status": "ok", "models": [{"id": "gpt-4o"}], "message": "ok"}
        with mock.patch.object(main.models, "fetch", return_value=result) as fetch, \
                mock.patch.object(main.CHAT, "restart") as restart:
            self.run_async(self.plugin.fetch_models("openai-responses", "https://api.openai.com/v1", ""))
        self.assertEqual(fetch.call_args.args[2], "")
        self.assertEqual(self.settings.read_bytes(), before)
        self.assertEqual(restart.call_count, 0)

    def test_a_local_provider_fetches_models_without_a_key(self):
        self.configure({"preset": "ollama", "model": "llama3"})
        result = {"status": "ok", "models": [{"id": "llama3"}], "message": "ok"}
        with mock.patch.object(main.models, "fetch", return_value=result) as fetch, \
                mock.patch.object(main.CHAT, "restart") as restart:
            self.run_async(self.plugin.fetch_models("openai-completions", "http://127.0.0.1:11434/v1", ""))
        self.assertEqual(fetch.call_args.args[2], "")
        self.assertEqual(plugin_settings.load()["provider"]["models"], [{"id": "llama3"}])
        self.assertEqual(restart.call_count, 1)

    def test_a_failed_fetch_is_not_cached_and_does_not_restart(self):
        self.configure({"preset": "openai", "model": "gpt-4o"})
        before = self.settings.read_bytes()
        for status in ("network", "invalid", "unsupported", "empty"):
            with self.subTest(status=status):
                result = {"status": status, "models": [], "message": "failed"}
                with mock.patch.object(main.models, "fetch", return_value=result), \
                        mock.patch.object(main.CHAT, "restart") as restart:
                    self.assertEqual(self.run_async(self.plugin.fetch_models(
                        "openai-completions", "https://api.openai.com/v1", "")), result)
                self.assertEqual(self.settings.read_bytes(), before)
                self.assertEqual(restart.call_count, 0)

    def test_a_non_string_key_is_treated_as_blank(self):
        self.configure({"preset": "openai", "model": "gpt-4o"})
        api_key.save("sk-openai-abcdefgh", "OPENAI_API_KEY")
        result = {"status": "network", "models": [], "message": "failed"}
        with mock.patch.object(main.models, "fetch", return_value=result) as fetch:
            self.run_async(self.plugin.fetch_models("openai-completions", "https://api.openai.com/v1", 123))
        self.assertEqual(fetch.call_args.args[2], "sk-openai-abcdefgh")

    def test_test_connection_reuses_the_saved_key_and_passes_the_model(self):
        self.configure({"preset": "openai", "model": "gpt-4o"})
        api_key.save("sk-openai-abcdefgh", "OPENAI_API_KEY")
        answer = {"status": "ok", "message": "ok", "model_count": 2}
        with mock.patch.object(main.models, "test", return_value=answer) as test:
            result = self.run_async(self.plugin.test_connection(
                "openai-completions", "https://api.openai.com/v1/", "", "gpt-4o"))
        self.assertEqual(result, answer)
        test.assert_called_once_with("openai-completions", "https://api.openai.com/v1/",
                                     "sk-openai-abcdefgh", "gpt-4o")

    def test_test_connection_does_not_borrow_the_key_for_another_endpoint(self):
        self.configure({"preset": "openai", "model": "gpt-4o"})
        api_key.save("sk-openai-abcdefgh", "OPENAI_API_KEY")
        answer = {"status": "ok", "message": "ok"}
        with mock.patch.object(main.models, "test", return_value=answer) as test:
            self.run_async(self.plugin.test_connection(
                "openai-completions", "https://proxy.test/v1", "", "gpt-4o"))
        test.assert_called_once_with("openai-completions", "https://proxy.test/v1", "", "gpt-4o")


if __name__ == "__main__":
    unittest.main()
