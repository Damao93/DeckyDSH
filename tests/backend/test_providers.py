"""Provider presets, Base URL rules, settings migration and the acp.patch.yml text."""
import unittest

import agent_context
import plugin_settings
import providers

try:
    import yaml
except ImportError:  # PyYAML is not a plugin dependency; this only adds a structural check.
    yaml = None


def settings_with(preset="deepseek", **provider):
    values = dict(plugin_settings.DEFAULTS)
    block = providers.default_provider(preset)
    block.update(provider)
    values["provider"] = block
    return values


class NormalizeBaseUrlTest(unittest.TestCase):
    def test_trailing_slashes_and_duplicate_slashes_are_removed(self):
        self.assertEqual(providers.normalize_base_url("https://api.openai.com/v1/"), "https://api.openai.com/v1")
        self.assertEqual(providers.normalize_base_url("https://api.openai.com//v1///"), "https://api.openai.com/v1")
        self.assertEqual(providers.normalize_base_url("https://example.com/"), "https://example.com")

    def test_endpoint_suffixes_are_stripped(self):
        for suffix in ("/chat/completions", "/completions", "/responses", "/messages", "/models"):
            with self.subTest(suffix=suffix):
                self.assertEqual(providers.normalize_base_url("https://api.example.com/v1" + suffix),
                                 "https://api.example.com/v1")
        self.assertEqual(providers.normalize_base_url("https://api.openai.com/v1/models/"),
                         "https://api.openai.com/v1")
        # A path that only ends with the suffix text is not an endpoint.
        self.assertEqual(providers.normalize_base_url("https://api.example.com/v1/mymodels"),
                         "https://api.example.com/v1/mymodels")

    def test_a_missing_scheme_is_filled_in(self):
        self.assertEqual(providers.normalize_base_url("api.openai.com/v1"), "https://api.openai.com/v1")
        self.assertEqual(providers.normalize_base_url("localhost:11434/v1"), "http://localhost:11434/v1")
        self.assertEqual(providers.normalize_base_url("127.0.0.1:11434/v1"), "http://127.0.0.1:11434/v1")
        self.assertEqual(providers.normalize_base_url("[::1]:11434/v1"), "http://[::1]:11434/v1")
        self.assertEqual(providers.normalize_base_url("LOCALHOST:11434/v1"), "http://localhost:11434/v1")

    def test_host_is_lower_case_and_default_ports_are_removed(self):
        self.assertEqual(providers.normalize_base_url("HTTPS://API.OPENAI.COM:443/v1/"), "https://api.openai.com/v1")
        self.assertEqual(providers.normalize_base_url("HTTP://API.OPENAI.COM:80/v1/"), "http://api.openai.com/v1")
        self.assertEqual(providers.normalize_base_url("http://example.com:80"), "http://example.com")
        self.assertEqual(providers.normalize_base_url("https://example.com:8443/v1"), "https://example.com:8443/v1")
        self.assertEqual(providers.normalize_base_url("http://127.0.0.1:11434/v1/chat/completions"),
                         "http://127.0.0.1:11434/v1")

    def test_unusable_urls_are_rejected(self):
        for bad in ("", "   ", "ftp://example.com/v1", "https://user:pass@example.com/v1",
                    "https://example.com/v1?x=1", "https://example.com/v1#frag",
                    "https://example.com/v1 /x", "https://", "https://example.com:notaport/v1",
                    "https://example.com/v1\nX=1", None, 123):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    providers.normalize_base_url(bad)

    def test_an_oversized_url_is_rejected(self):
        with self.assertRaises(ValueError):
            providers.normalize_base_url("https://example.com/" + "a" * providers.MAX_URL_LENGTH)


class PresetTest(unittest.TestCase):
    def test_every_preset_has_one_route_and_one_protocol_family(self):
        self.assertEqual(providers.PRESET_ORDER, tuple(providers.PRESETS))
        for name in providers.PRESET_ORDER:
            info = providers.PRESETS[name]
            with self.subTest(preset=name):
                self.assertIn(info["protocol"], providers.PROTOCOLS)
                self.assertIn(info["protocol"], info["protocols"])
                self.assertTrue(info["route"].startswith("deepseek-") or info["route"].startswith("decky-"))
        self.assertEqual(providers.PRESETS["deepseek"]["env_name"], "DEEPSEEK_API_KEY")
        self.assertEqual(providers.PRESETS["openai"]["env_name"], "OPENAI_API_KEY")
        self.assertIsNone(providers.PRESETS["ollama"]["env_name"])
        self.assertEqual(providers.PRESETS["custom"]["protocols"], providers.PROTOCOLS)

    def test_a_fresh_provider_block_matches_its_preset(self):
        block = providers.default_provider("openai")
        self.assertEqual(block["base_url"], "https://api.openai.com/v1")
        self.assertEqual(block["model"], "")
        self.assertEqual(block["models"], [])
        self.assertIsNone(block["models_fetched_at"])
        self.assertTrue(block["vision_enabled"])
        self.assertEqual(providers.default_provider("deepseek", vision_enabled=False)["vision_enabled"], False)


class NormalizeProviderTest(unittest.TestCase):
    def test_defaults_and_round_trip(self):
        block = providers.default_provider("deepseek")
        self.assertEqual(providers.normalize_provider(block), block)
        self.assertEqual(block["models"], [dict(m) for m in providers.DEEPSEEK_MODELS])

    def test_bad_values_fall_back_when_reading_and_raise_when_saving(self):
        self.assertEqual(providers.normalize_provider({"preset": "nope"})["preset"], "deepseek")
        self.assertEqual(providers.normalize_provider({"preset": "openai", "protocol": "nope"})["protocol"],
                         "openai-completions")
        with self.assertRaises(ValueError):
            providers.normalize_provider({"preset": "nope"}, strict=True)
        with self.assertRaises(ValueError):
            providers.normalize_provider({"preset": "openai", "protocol": "anthropic-messages"}, strict=True)
        with self.assertRaises(ValueError):
            providers.normalize_provider("not an object", strict=True)

    def test_deepseek_always_uses_its_official_endpoint_and_protocol(self):
        block = providers.normalize_provider(
            {"preset": "deepseek", "protocol": "anthropic-messages", "base_url": "https://elsewhere.test"},
            strict=True)
        self.assertEqual(block["protocol"], "openai-completions")
        self.assertEqual(block["base_url"], "https://api.deepseek.com")

    def test_custom_needs_a_base_url_and_any_well_formed_model_id(self):
        with self.assertRaises(ValueError):
            providers.normalize_provider({"preset": "custom", "model": "m"}, strict=True)
        block = providers.normalize_provider(
            {"preset": "custom", "protocol": "anthropic-messages", "base_url": "https://proxy.test/v1/",
             "model": "claude-3-5-sonnet"}, strict=True)
        self.assertEqual(block["base_url"], "https://proxy.test/v1")
        self.assertEqual(block["protocol"], "anthropic-messages")
        self.assertEqual(block["model"], "claude-3-5-sonnet")
        # The old hard-coded model list is gone.
        for model in ("gpt-4o-mini", "qwen2.5:7b", "meta-llama/Llama-3", "vendor/model@2025"):
            with self.subTest(model=model):
                self.assertEqual(providers.normalize_provider(
                    {"preset": "openai", "model": model}, strict=True)["model"], model)
        for model in ("bad model", "bad\nmodel", "x" * (providers.MODEL_LIMIT + 1)):
            with self.subTest(model=model):
                with self.assertRaises(ValueError):
                    providers.normalize_provider({"preset": "openai", "model": model}, strict=True)

    def test_vision_must_be_a_boolean(self):
        self.assertTrue(providers.normalize_provider({})["vision_enabled"])
        self.assertFalse(providers.normalize_provider({"vision_enabled": False})["vision_enabled"])
        with self.assertRaises(ValueError):
            providers.normalize_provider({"vision_enabled": "no"}, strict=True)

    def test_models_are_filtered_deduplicated_and_keep_their_order(self):
        block = providers.normalize_provider({"preset": "openai", "models": [
            "a-model", {"id": "b-model", "name": "B"}, {"id": "a-model"}, {"id": "bad id"}, {"id": 5},
            {"id": "c-model", "name": "  C  "}, None]})
        self.assertEqual(block["models"], [{"id": "a-model"}, {"id": "b-model", "name": "B"},
                                           {"id": "c-model", "name": "C"}])
        self.assertEqual(providers.normalize_provider({"preset": "openai"})["models"], [])

    def test_fetched_timestamps_are_normalized_to_utc(self):
        self.assertEqual(providers.normalize_provider(
            {"models_fetched_at": "2025-01-02T03:04:05+00:00"})["models_fetched_at"],
            "2025-01-02T03:04:05Z")
        self.assertEqual(providers.normalize_provider(
            {"models_fetched_at": "2025-01-02T03:04:05.123Z"})["models_fetched_at"],
            "2025-01-02T03:04:05.123000Z")
        self.assertIsNone(providers.normalize_provider({"models_fetched_at": None})["models_fetched_at"])
        for bad in ("2025-01-02T03:04:05", "2025-01-02T03:04:05+08:00", "not a date", ""):
            with self.subTest(bad=bad):
                self.assertIsNone(providers.normalize_provider({"models_fetched_at": bad})["models_fetched_at"])
                with self.assertRaises(ValueError):
                    providers.normalize_provider({"models_fetched_at": bad}, strict=True)

    def test_a_legacy_top_level_model_is_migrated(self):
        migrated = providers.provider_block({"model": "deepseek-v4-pro"})
        self.assertEqual(migrated["preset"], "deepseek")
        self.assertEqual(migrated["model"], "deepseek-v4-pro")
        self.assertEqual(migrated["models"], [dict(m) for m in providers.DEEPSEEK_MODELS])
        self.assertEqual(providers.provider_block({})["model"], "deepseek-flash")
        # Any legacy model ID is preserved now, not only the old whitelist.
        self.assertEqual(providers.provider_block({"model": "gpt-4o"})["model"], "gpt-4o")


class KeyTargetTest(unittest.TestCase):
    def test_a_target_keeps_only_the_four_normalized_fields(self):
        target = providers.key_target({"preset": "custom", "protocol": "anthropic-messages",
                                       "base_url": " https://Proxy.Test/v1/models/ "})
        self.assertEqual(target, {"preset": "custom", "protocol": "anthropic-messages",
                                  "base_url": "https://proxy.test/v1",
                                  "env_name": "DECKYDSH_CUSTOM_API_KEY"})
        self.assertEqual(set(target), {"preset", "protocol", "base_url", "env_name"})

    def test_every_key_preset_accepts_its_protocols(self):
        for preset in ("deepseek", "openai", "openrouter", "gemini", "siliconflow", "custom"):
            info = providers.PRESETS[preset]
            for protocol in info["protocols"]:
                with self.subTest(preset=preset, protocol=protocol):
                    target = providers.key_target({"preset": preset, "protocol": protocol,
                                                   "base_url": info["base_url"] or "https://proxy.test/v1"})
                    self.assertEqual(target["preset"], preset)
                    self.assertEqual(target["protocol"], protocol)
                    self.assertEqual(target["env_name"], info["env_name"])

    def test_deepseek_accepts_the_official_base_url_with_a_trailing_slash(self):
        target = providers.key_target({"preset": "deepseek", "protocol": "openai-completions",
                                       "base_url": "https://API.DeepSeek.com/"})
        self.assertEqual(target["base_url"], "https://api.deepseek.com")
        self.assertEqual(target["env_name"], "DEEPSEEK_API_KEY")

    def test_a_localhost_base_url_is_filled_in(self):
        target = providers.key_target({"preset": "custom", "protocol": "openai-completions",
                                       "base_url": "localhost:11434/v1"})
        self.assertEqual(target["base_url"], "http://localhost:11434/v1")

    def test_invalid_targets_raise_instead_of_being_corrected(self):
        valid = {"preset": "custom", "protocol": "openai-completions",
                 "base_url": "https://proxy.test/v1"}
        cases = (
            ("not a dict", "custom"),
            ("none", None),
            ("list", [valid]),
            ("missing field", {"preset": "custom", "protocol": "openai-completions"}),
            ("extra model field", {**valid, "model": "some-model"}),
            ("env name is derived, not accepted", {**valid, "env_name": "DECKYDSH_CUSTOM_API_KEY"}),
            ("unknown preset", {**valid, "preset": "nope"}),
            ("preset is not a string", {**valid, "preset": 1}),
            ("ollama needs no key", {**valid, "preset": "ollama"}),
            ("protocol not offered by the preset",
             {**valid, "preset": "openai", "protocol": "anthropic-messages",
              "base_url": "https://api.openai.com/v1"}),
            ("protocol is not a string", {**valid, "protocol": None}),
            ("unknown protocol", {**valid, "protocol": "bogus"}),
            ("blank base url", {**valid, "base_url": "   "}),
            ("base url is not a string", {**valid, "base_url": 123}),
            ("deepseek on another host",
             {"preset": "deepseek", "protocol": "openai-completions", "base_url": "https://proxy.test/v1"}),
            ("deepseek with another protocol",
             {"preset": "deepseek", "protocol": "openai-responses", "base_url": "https://api.deepseek.com"}),
            ("url with a query", {**valid, "base_url": "https://proxy.test/v1?x=1"}),
            ("url with credentials", {**valid, "base_url": "https://user:pass@proxy.test/v1"}),
            ("url with an internal control character", {**valid, "base_url": "https://proxy.test/v1\x00"}),
            ("url too long", {**valid, "base_url": "https://proxy.test/" + "a" * 2048}),
            ("url with another scheme", {**valid, "base_url": "ftp://proxy.test/v1"}),
        )
        for name, value in cases:
            with self.subTest(case=name):
                with self.assertRaises(ValueError):
                    providers.key_target(value)


class AcpPatchTest(unittest.TestCase):
    def test_deepseek_keeps_the_official_route_and_writes_no_llm_pi_ai(self):
        patch = providers.acp_patch(settings_with("deepseek"))
        self.assertIn("- id: acp\n  config:\n    provider: deepseek-official\n    model: deepseek-flash\n", patch)
        self.assertNotIn("llm-pi-ai", patch)
        self.assertNotIn("apiKeyEnv", patch)
        self.assertIn("provider: deepseek-official", patch)

    def test_a_non_deepseek_provider_gets_its_own_route_and_protocol(self):
        values = settings_with("openai", model="gpt-4o", models=[{"id": "gpt-4o"}, {"id": "gpt-4o-mini"}])
        patch = providers.acp_patch(values, has_key=True)
        self.assertIn("      decky-openai:\n", patch)
        self.assertIn("        displayName: OpenAI\n", patch)
        self.assertIn("        api: openai-completions\n", patch)
        self.assertIn("        baseURL: https://api.openai.com/v1\n", patch)
        self.assertIn("        apiKeyEnv: OPENAI_API_KEY\n", patch)
        self.assertIn("          - id: gpt-4o\n            input: [text, image]\n", patch)
        self.assertIn("- id: acp\n  config:\n    provider: decky-openai\n    model: gpt-4o\n", patch)

    def test_api_key_env_is_omitted_without_a_stored_key_and_always_for_ollama(self):
        openai = providers.acp_patch(settings_with("openai", model="gpt-4o"), has_key=False)
        self.assertNotIn("apiKeyEnv", openai)
        ollama = providers.acp_patch(settings_with("ollama", model="llama3"), has_key=True)
        self.assertNotIn("apiKeyEnv", ollama)
        self.assertIn("        baseURL: http://127.0.0.1:11434/v1\n", ollama)

    def test_has_key_may_be_a_callable_that_receives_the_env_name(self):
        seen = []
        providers.acp_patch(settings_with("gemini", model="gemini-2.0-flash"),
                            has_key=lambda name: seen.append(name) or True)
        self.assertEqual(seen, ["GEMINI_API_KEY"])

    def test_vision_off_writes_text_only_inputs_for_non_deepseek(self):
        patch = providers.acp_patch(settings_with("openai", model="gpt-4o", vision_enabled=False), has_key=False)
        self.assertNotIn("input: [text, image]", patch)
        self.assertIn("            input: [text]\n", patch)

    def test_a_custom_provider_requires_a_base_url(self):
        with self.assertRaises(ValueError):
            providers.acp_patch(settings_with("custom", model="m"), has_key=False)

    def test_scalars_are_quoted_only_when_plain_yaml_would_be_unsafe(self):
        self.assertEqual(providers._scalar("deepseek-flash"), "deepseek-flash")
        self.assertEqual(providers._scalar("gpt-4o"), "gpt-4o")
        self.assertEqual(providers._scalar("a b"), '"a b"')
        self.assertEqual(providers._scalar("a: b"), '"a: b"')
        self.assertEqual(providers._scalar("line\nbreak"), '"line\\nbreak"')
        self.assertEqual(providers._scalar("中文"), '"中文"')

    @unittest.skipIf(yaml is None, "PyYAML is not installed")
    def test_the_generated_patch_is_valid_yaml(self):
        parsed = yaml.safe_load(providers.acp_patch(
            settings_with("custom", base_url="https://proxy.test/v1", protocol="anthropic-messages",
                          model="claude-3-5-sonnet", models=[{"id": "claude-3-5-sonnet", "name": "Claude"}]),
            has_key=False))
        self.assertIsInstance(parsed, list)
        by_id = {}
        for row in parsed:
            by_id.setdefault(row["id"], []).append(row)
        self.assertEqual(by_id["acp"][-1]["config"], {"provider": "decky-custom", "model": "claude-3-5-sonnet"})
        route = by_id["llm-pi-ai"][0]["config"]["providers"]["decky-custom"]
        self.assertEqual(route["api"], "anthropic-messages")
        self.assertEqual(route["baseURL"], "https://proxy.test/v1")
        self.assertEqual(route["models"], [{"id": "claude-3-5-sonnet", "input": ["text", "image"]}])
        self.assertNotIn("apiKeyEnv", route)
        self.assertEqual(by_id["system-prompt"][0]["config"]["personaPrefix"], agent_context.PERSONA)


if __name__ == "__main__":
    unittest.main()
