"""settings.json v2: legacy migration, strict saves, preset switching and atomic writes."""
import json
import os
import shutil
import stat
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import paths
import plugin_settings
import providers


class SettingsTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: shutil.rmtree(self.root, ignore_errors=True))
        self.path = self.root / "settings.json"
        self.workspace = self.root / "workspace"

    def save(self, changes=None, **kwargs):
        payload = {"workspace": str(self.workspace)}
        payload.update(changes or {})
        return plugin_settings.save(payload, self.path)

    def write(self, data):
        self.path.write_text(json.dumps(data), encoding="utf-8")

    def stored(self):
        return json.loads(self.path.read_text(encoding="utf-8"))

    def test_a_legacy_top_level_model_becomes_the_deepseek_model(self):
        self.write({"model": "gpt-4o", "default_permission": "workspace-write",
                    "workspace": str(self.workspace), "risk_accepted": False,
                    "live_voice_text": True, "record_activity": True, "disabled_skills": [],
                    "notify_on_reply": False})
        loaded = plugin_settings.load(self.path)
        self.assertEqual(loaded["schema_version"], 2)
        self.assertNotIn("model", loaded)
        provider = loaded["provider"]
        self.assertEqual(provider["preset"], "deepseek")
        self.assertEqual(provider["protocol"], "openai-completions")
        self.assertEqual(provider["base_url"], "https://api.deepseek.com")
        self.assertEqual(provider["model"], "gpt-4o")
        self.assertEqual(provider["models"], [{"id": "deepseek-flash", "name": "DeepSeek-V4.1-Flash"},
                                              {"id": "deepseek-v4-pro", "name": "DeepSeek-V4-Pro"}])
        self.assertIsNone(provider["models_fetched_at"])
        self.assertIs(provider["vision_enabled"], True)

    def test_a_legacy_model_outside_the_old_whitelist_is_kept(self):
        for model in ("deepseek-v4-pro", "custom/model-7b", "anything-goes"):
            with self.subTest(model=model):
                self.write({"model": model})
                self.assertEqual(plugin_settings.load(self.path)["provider"]["model"], model)

    def test_a_missing_or_broken_legacy_model_falls_back_to_the_default(self):
        for stored in ({}, {"model": ""}, {"model": "bad model with spaces"}, {"model": 7}):
            with self.subTest(stored=stored):
                self.write(stored)
                self.assertEqual(plugin_settings.load(self.path)["provider"]["model"], "deepseek-flash")

    def test_loading_a_legacy_file_does_not_write_it_back(self):
        self.write({"model": "gpt-4o"})
        before = self.path.read_bytes()
        plugin_settings.load(self.path)
        self.assertEqual(self.path.read_bytes(), before)
        self.assertFalse(self.path.with_name("settings.json.tmp").exists())

    def test_the_old_default_workspace_follows_the_new_default(self):
        self.write({"workspace": str(paths.OLD_DEFAULT_WORKSPACE)})
        self.assertEqual(plugin_settings.load(self.path)["workspace"], plugin_settings.DEFAULTS["workspace"])

    def test_saving_writes_v2_without_a_top_level_model(self):
        result = self.save({"provider": {"preset": "deepseek", "model": "deepseek-v4-pro"}})
        stored = self.stored()
        self.assertEqual(result["schema_version"], 2)
        self.assertNotIn("model", stored)
        self.assertEqual(stored["schema_version"], 2)
        self.assertEqual(stored["provider"]["model"], "deepseek-v4-pro")
        self.assertEqual(stored["provider"]["preset"], "deepseek")
        self.assertEqual(stored["provider"]["base_url"], "https://api.deepseek.com")
        self.assertEqual(stored["workspace"], str(self.workspace))
        self.assertTrue(self.workspace.is_dir())

    def test_saving_after_a_legacy_load_upgrades_the_file(self):
        self.write({"model": "legacy-model", "notify_on_reply": True})
        result = self.save()
        self.assertEqual(result["provider"]["model"], "legacy-model")
        stored = self.stored()
        self.assertNotIn("model", stored)
        self.assertEqual(stored["provider"]["model"], "legacy-model")
        self.assertTrue(stored["notify_on_reply"])

    def test_any_well_formed_model_id_can_be_saved(self):
        for model in ("gpt-4o", "anthropic/claude-3.5-sonnet", "qwen2.5:7b", "vendor/model@2025", "m_1+2~3"):
            with self.subTest(model=model):
                result = self.save({"provider": {"preset": "custom",
                                                 "base_url": "https://proxy.test/v1",
                                                 "model": model}})
                self.assertEqual(result["provider"]["model"], model)
                self.assertEqual(self.stored()["provider"]["model"], model)

    def test_switching_preset_uses_that_presets_defaults(self):
        self.save({"provider": {"preset": "deepseek", "model": "deepseek-v4-pro"}})
        result = self.save({"provider": {"preset": "openai", "model": "gpt-4o"}})
        provider = result["provider"]
        self.assertEqual(provider["preset"], "openai")
        self.assertEqual(provider["protocol"], "openai-completions")
        self.assertEqual(provider["base_url"], "https://api.openai.com/v1")
        self.assertEqual(provider["model"], "gpt-4o")
        self.assertEqual(provider["models"], [])
        self.assertIsNone(provider["models_fetched_at"])
        self.assertIs(provider["vision_enabled"], True)

    def test_switching_preset_keeps_the_vision_setting_unless_given(self):
        self.save({"provider": {"vision_enabled": False}})
        self.assertIs(self.save({"provider": {"preset": "ollama", "model": "llama3"}})["provider"]["vision_enabled"],
                      False)
        self.assertIs(self.save({"provider": {"preset": "openai", "model": "gpt-4o",
                                              "vision_enabled": True}})["provider"]["vision_enabled"], True)

    def test_switching_to_custom_requires_an_explicit_base_url_and_model(self):
        with self.assertRaises(ValueError):
            self.save({"provider": {"preset": "custom", "model": "m"}})
        with self.assertRaises(ValueError):
            self.save({"provider": {"preset": "custom", "base_url": "https://proxy.test/v1"}})
        result = self.save({"provider": {"preset": "custom", "base_url": "https://proxy.test/v1/",
                                         "model": "m"}})
        self.assertEqual(result["provider"]["base_url"], "https://proxy.test/v1")
        self.assertFalse(self.path.with_name("settings.json.tmp").exists())

    def test_deepseek_always_gets_its_official_base_and_protocol(self):
        result = self.save({"provider": {"preset": "deepseek", "protocol": "anthropic-messages",
                                         "base_url": "https://proxy.test/v1", "model": "deepseek-flash"}})
        self.assertEqual(result["provider"]["protocol"], "openai-completions")
        self.assertEqual(result["provider"]["base_url"], "https://api.deepseek.com")

    def test_a_blank_protocol_on_a_preset_uses_its_default(self):
        result = self.save({"provider": {"preset": "gemini", "protocol": "", "model": "gemini-2.5-pro"}})
        self.assertEqual(result["provider"]["protocol"], "google-generative-ai")
        self.assertEqual(result["provider"]["base_url"], "https://generativelanguage.googleapis.com/v1beta")

    def test_an_explicit_base_url_on_a_preset_is_kept_after_normalization(self):
        result = self.save({"provider": {"preset": "openai", "base_url": "https://proxy.test/v1/chat/completions",
                                         "model": "gpt-4o"}})
        self.assertEqual(result["provider"]["base_url"], "https://proxy.test/v1")

    def test_an_explicit_models_list_is_filtered_and_capped(self):
        entries = [{"id": "a"}, {"id": "a"}, {"id": "bad id"}, {"id": "b", "name": "B"}]
        result = self.save({"provider": {"preset": "openai", "model": "a", "models": entries}})
        self.assertEqual(result["provider"]["models"], [{"id": "a"}, {"id": "b", "name": "B"}])

    def test_unknown_or_invalid_changes_are_rejected(self):
        cases = (
            ({"model": "gpt-4o"}, "unknown setting model"),
            ({"schema_version": 1}, "schema"),
            ({"default_permission": "read-write"}, "permission"),
            ({"default_permission": "danger-full-access"}, "risk"),
            ({"workspace": "relative/path"}, "workspace"),
            ({"workspace": 7}, "workspace"),
            ({"disabled_skills": "not-a-list"}, "disabled_skills"),
            ({"disabled_skills": ["ok", ""]}, "disabled_skills"),
            ({"disabled_skills": ["ok", 7]}, "disabled_skills"),
            ({"disabled_skills": ["x" * 65]}, "disabled_skills"),
            ({"provider": "not-an-object"}, "provider"),
            ({"provider": {"preset": "unknown"}}, "预设"),
            ({"provider": {"preset": "openai", "protocol": "not-a-protocol", "model": "m"}}, "协议"),
            ({"provider": {"preset": "gemini", "protocol": "openai-completions", "model": "m"}}, "协议"),
            ({"provider": {"preset": "openai", "model": "m", "vision_enabled": "yes"}}, "vision"),
            ({"provider": {"preset": "openai", "model": "m", "models_fetched_at": "yesterday"}}, "models_fetched_at"),
            ({"provider": {"preset": "openai", "model": "m", "models_fetched_at": "2025-01-01T00:00:00"}},
             "models_fetched_at"),
            ({"provider": {"preset": "openai", "model": "bad model"}}, "模型"),
            ({"provider": {"preset": "openai", "model": "m", "base_url": "https://proxy.test/v1?x=1"}}, "Base URL"),
            ({"provider": {"preset": "openai", "model": "m", "base_url": "https://user@proxy.test/v1"}}, "Base URL"),
            ({"provider": {"preset": "openai", "model": "m", "base_url": "ftp://proxy.test/v1"}}, "Base URL"),
            ({"provider": {"preset": "openai", "model": "m", "models": "not-a-list"}}, None),
        )
        for changes, needle in cases:
            with self.subTest(changes=changes):
                with self.assertRaises(ValueError) as caught:
                    self.save(changes)
                if needle:
                    self.assertIn(needle.lower(), str(caught.exception).lower())
        self.assertFalse(self.path.exists())

    def test_a_failed_save_leaves_the_previous_file_untouched(self):
        self.save()
        before = self.path.read_bytes()
        with self.assertRaises(ValueError):
            self.save({"provider": {"preset": "openai", "model": "bad model"}})
        self.assertEqual(self.path.read_bytes(), before)
        self.assertFalse(self.path.with_name("settings.json.tmp").exists())

    def test_a_save_is_written_to_a_temporary_file_then_replaced(self):
        self.save()
        real_replace = os.replace
        calls = []

        def spy_replace(src, dst):
            calls.append((Path(src), Path(dst)))
            return real_replace(src, dst)

        with mock.patch.object(plugin_settings.os, "replace", side_effect=spy_replace):
            self.save({"notify_on_reply": True})
        self.assertEqual(calls, [(self.path.with_name("settings.json.tmp"), self.path)])
        self.assertTrue(self.stored()["notify_on_reply"])

    def test_saving_opens_the_temporary_file_with_owner_only_mode(self):
        temp = self.path.with_name("settings.json.tmp")
        with mock.patch.object(plugin_settings.os, "open", wraps=os.open) as open_file, \
                mock.patch.object(plugin_settings.os, "chmod", wraps=os.chmod) as chmod:
            self.save()
        open_file.assert_called_once_with(temp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        chmod.assert_called_once_with(temp, 0o600)
        self.assertTrue(self.path.exists())

    def test_the_saved_settings_file_is_readable_and_owner_only_where_supported(self):
        self.save()
        self.assertEqual(self.stored()["schema_version"], 2)
        if os.name == "posix":
            self.assertEqual(stat.S_IMODE(self.path.stat().st_mode), 0o600)

    def test_boolean_settings_are_coerced_and_skills_are_deduplicated_and_sorted(self):
        result = self.save({"risk_accepted": 1, "live_voice_text": 0, "disabled_skills": ["b", "a", "b"]})
        self.assertIs(result["risk_accepted"], True)
        self.assertIs(result["live_voice_text"], False)
        self.assertEqual(result["disabled_skills"], ["a", "b"])
        self.assertIs(self.stored()["risk_accepted"], True)

    def test_full_access_is_allowed_once_the_risk_is_accepted(self):
        result = self.save({"default_permission": "danger-full-access", "risk_accepted": True})
        self.assertEqual(result["default_permission"], "danger-full-access")

    def test_loading_repairs_bad_provider_fields(self):
        self.write({"provider": {"preset": "openai", "protocol": "bad", "base_url": "ftp://bad",
                                 "model": "bad model", "models": "not-a-list",
                                 "models_fetched_at": "yesterday", "vision_enabled": "yes"}})
        provider = plugin_settings.load(self.path)["provider"]
        self.assertEqual(provider["preset"], "openai")
        self.assertEqual(provider["protocol"], "openai-completions")
        self.assertEqual(provider["base_url"], "https://api.openai.com/v1")
        self.assertEqual(provider["model"], "")
        self.assertEqual(provider["models"], [])
        self.assertIsNone(provider["models_fetched_at"])
        self.assertIs(provider["vision_enabled"], True)

    def test_loading_a_broken_file_returns_defaults(self):
        self.path.write_text("{not json", encoding="utf-8")
        loaded = plugin_settings.load(self.path)
        self.assertEqual(loaded, plugin_settings.DEFAULTS)

    def test_a_provider_update_does_not_drop_other_settings(self):
        self.save({"notify_on_reply": True, "risk_accepted": True,
                   "provider": {"preset": "openai", "model": "gpt-4o"}})
        result = self.save({"provider": {"preset": "openai", "model": "gpt-4o-mini",
                                         "models_fetched_at": "2025-01-01T00:00:00+00:00"}})
        self.assertTrue(result["notify_on_reply"])
        self.assertTrue(result["risk_accepted"])
        self.assertEqual(result["provider"]["model"], "gpt-4o-mini")
        self.assertEqual(result["provider"]["models_fetched_at"], "2025-01-01T00:00:00Z")


if __name__ == "__main__":
    unittest.main()
