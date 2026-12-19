import json
import re
import time
import unittest
import urllib.error
import urllib.parse
import urllib.request

import key_handoff


def post(url, body):
    data = json.dumps(body).encode()
    request = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=5) as response:
            return response.status, json.load(response)
    except urllib.error.HTTPError as error:
        return error.code, json.load(error)


def get(url):
    try:
        with urllib.request.urlopen(url, timeout=5) as response:
            return response.status, response.read().decode()
    except urllib.error.HTTPError as error:
        return error.code, error.read().decode()


def page_parts(page):
    def part(pattern):
        match = re.search(pattern, page, re.S)
        return match.group(1) if match else ""

    return {
        "title": part(r"<title>(.*?)</title>"),
        "heading": part(r"<h1>(.*?)</h1>"),
        "lead": part(r"<h1>.*?</h1><p>(.*?)</p>"),
        "where": part(r"<small>(.*?)</small>"),
    }


def page_messages(page):
    match = re.search(r"const T=(\{.*?\});", page, re.S)
    return json.loads(match.group(1)) if match else {}


class KeyHandoffTest(unittest.TestCase):
    def setUp(self):
        self.saved, self.checked, self.notified = [], [], []
        self.result = "ok"

        def check(key):
            self.checked.append(key)
            return self.result

        self.handoff = key_handoff.KeyHandoff(
            check=check, save=self.saved.append, on_saved=lambda: self.notified.append(True),
            address=lambda: "127.0.0.1", ports=range(18765, 18785))
        self.addCleanup(self.handoff.stop)

    def start(self, language="zh-CN", provider=""):
        state = self.handoff.start(language, provider)
        self.assertEqual(state["phase"], "waiting")
        parts = urllib.parse.urlsplit(state["url"])
        return f"{parts.scheme}://{parts.netloc}", urllib.parse.parse_qs(parts.query)["t"][0], state["url"]

    def test_phone_page_needs_the_token(self):
        base, token, url = self.start()
        status, page = get(url)
        self.assertEqual(status, 200)
        self.assertIn("发送到掌机", page)
        self.assertNotIn(token, page)
        self.assertEqual(get(base + "/?t=wrong")[0], 403)
        self.assertEqual(get(base + "/")[0], 403)

    def test_good_key_is_checked_saved_and_closes_the_server(self):
        base, token, _ = self.start()
        self.assertEqual(post(base + "/key", {"token": token, "key": "  sk-good  "}), (200, {"result": "ok"}))
        self.assertEqual(self.checked, ["sk-good"])
        self.assertEqual(self.saved, ["sk-good"])
        self.assertEqual(self.notified, [True])
        self.assertEqual(self.handoff.snapshot(), {"phase": "saved", "url": None})
        self.assertIsNone(self.handoff.saved_target())
        for _ in range(50):
            try:
                urllib.request.urlopen(base + "/", timeout=0.5)
            except urllib.error.HTTPError:
                time.sleep(0.05)
                continue
            except OSError:
                break
        else:
            self.fail("server still answering after the key was saved")

    def test_refused_key_is_not_saved_and_the_phone_can_retry(self):
        base, token, _ = self.start()
        self.result = "invalid"
        self.assertEqual(post(base + "/key", {"token": token, "key": "sk-bad"}), (200, {"result": "invalid"}))
        self.assertEqual(self.saved, [])
        self.assertEqual(self.handoff.snapshot()["phase"], "waiting")
        self.result = "ok"
        self.assertEqual(post(base + "/key", {"token": token, "key": "sk-good"}), (200, {"result": "ok"}))
        self.assertEqual(self.saved, ["sk-good"])

    def test_a_malformed_key_is_not_saved_and_the_phone_can_retry(self):
        base, token, _ = self.start()
        self.result = "malformed"
        self.assertEqual(post(base + "/key", {"token": token, "key": "sk-\u200bkey"}),
                         (200, {"result": "malformed"}))
        self.assertEqual(self.checked, ["sk-\u200bkey"])
        self.assertEqual(self.saved, [])
        self.assertEqual(self.notified, [])
        self.assertEqual(self.handoff.snapshot()["phase"], "waiting")
        self.result = "ok"
        self.assertEqual(post(base + "/key", {"token": token, "key": "sk-good"}), (200, {"result": "ok"}))
        self.assertEqual(self.saved, ["sk-good"])

    def test_a_network_failure_is_not_saved_and_the_phone_can_retry(self):
        base, token, _ = self.start()
        self.result = "network"
        self.assertEqual(post(base + "/key", {"token": token, "key": "sk-bad"}),
                         (200, {"result": "network"}))
        self.assertEqual(self.saved, [])
        self.assertEqual(self.notified, [])
        self.assertEqual(self.handoff.snapshot()["phase"], "waiting")

    def test_an_unsupported_provider_still_saves_the_key_and_reports_saved_unverified(self):
        base, token, _ = self.start()
        self.result = "unsupported"
        self.assertEqual(post(base + "/key", {"token": token, "key": "sk-good"}),
                         (200, {"result": "saved_unverified"}))
        self.assertEqual(self.checked, ["sk-good"])
        self.assertEqual(self.saved, ["sk-good"])
        self.assertEqual(self.notified, [True])
        self.assertEqual(self.handoff.snapshot(), {"phase": "saved", "url": None})

    def test_wrong_token_never_reaches_the_check(self):
        base, _, _ = self.start()
        self.assertEqual(post(base + "/key", {"token": "guess", "key": "sk-x"}), (403, {"result": "expired"}))
        self.assertEqual(self.checked, [])

    def test_too_many_wrong_tokens_close_the_server(self):
        base, token, _ = self.start()
        for _ in range(key_handoff.MAX_BAD_TOKENS):
            get(base + "/?t=guess")
        self.assertEqual(self.handoff.snapshot(), {"phase": "off", "url": None})

    def test_stop_ends_the_link(self):
        _, _, url = self.start()
        self.handoff.stop()
        self.assertEqual(self.handoff.snapshot(), {"phase": "off", "url": None})

    def test_no_network_is_reported(self):
        handoff = key_handoff.KeyHandoff(address=lambda: None)
        self.assertEqual(handoff.start("en"), {"phase": "unavailable", "url": None})

    def test_a_provider_without_a_key_cannot_start_the_handoff(self):
        checked, saved = [], []
        handoff = key_handoff.KeyHandoff(
            check=lambda key: checked.append(key) or "ok",
            save=saved.append,
            available=lambda: False,
            address=lambda: "127.0.0.1",
            ports=range(18765, 18785),
        )
        self.assertEqual(handoff.start("en"), {"phase": "unavailable", "url": None})
        self.assertEqual(checked, [])
        self.assertEqual(saved, [])

    def test_pages_cover_every_language(self):
        for language in ("en", "zh-CN", "zh-TW"):
            self.assertIn(f'lang="{language}"', key_handoff.render_page(language))
        self.assertIn('lang="en"', key_handoff.render_page("fr"))
        self.assertIn("OpenRouter", key_handoff.render_page("fr", "OpenRouter"))

    def test_every_language_page_names_the_provider_neutrally(self):
        for language, provider_word, send_button in (
            ("en", "provider", "Send to handheld"),
            ("zh-CN", "服务商", "发送到掌机"),
            ("zh-TW", "服務商", "傳送到掌機"),
        ):
            with self.subTest(language=language):
                page = key_handoff.render_page(language, "")
                self.assertIn(provider_word, page)
                self.assertIn(send_button, page)
                self.assertNotIn("DeepSeek", page)
                self.assertNotIn("deepseek.com", page)

    def test_every_language_page_carries_the_new_result_messages(self):
        for language in ("en", "zh-CN", "zh-TW"):
            with self.subTest(language=language):
                messages = page_messages(key_handoff.render_page(language))
                for key in ("malformed", "unsupported", "saved_unverified"):
                    self.assertIn(key, messages)
                    self.assertTrue(messages[key].strip())

    def test_the_page_treats_saved_unverified_as_success(self):
        page = key_handoff.render_page("zh-CN")
        self.assertIn('const good=r==="ok"||r==="saved_unverified";', page)
        self.assertIn('m.className=good?"ok":"bad";', page)
        self.assertIn('if(good){k.value="";f.remove();}', page)

    def test_the_chinese_pages_explain_the_new_results(self):
        simplified = page_messages(key_handoff.render_page("zh-CN"))
        self.assertIn("不可见", simplified["malformed"])
        self.assertIn("重新复制", simplified["malformed"])
        self.assertIn("已保存", simplified["saved_unverified"])
        self.assertIn("手动填写模型名", simplified["saved_unverified"])
        self.assertIn("模型列表", simplified["unsupported"])
        traditional = page_messages(key_handoff.render_page("zh-TW"))
        self.assertIn("不可見", traditional["malformed"])
        self.assertIn("已儲存", traditional["saved_unverified"])
        self.assertIn("手動填寫模型名稱", traditional["saved_unverified"])

    def test_every_language_page_shows_the_provider_name(self):
        for language, provider in (("en", "OpenRouter"), ("zh-CN", "DeepSeek 官方"), ("zh-TW", "自訂服務")):
            with self.subTest(language=language):
                parts = page_parts(key_handoff.render_page(language, provider))
                for where in ("title", "heading", "lead", "where"):
                    self.assertIn(provider, parts[where], where)

    def test_a_blank_provider_keeps_the_neutral_page(self):
        for language in ("en", "zh-CN", "zh-TW"):
            with self.subTest(language=language):
                neutral = key_handoff.render_page(language)
                for blank in ("", "   ", "\n\t ", "\u200b\ufeff"):
                    self.assertEqual(key_handoff.render_page(language, blank), neutral)

    def test_a_non_string_provider_keeps_the_neutral_page(self):
        neutral = key_handoff.render_page("en")
        for value in (None, 123, ["OpenRouter"]):
            with self.subTest(value=value):
                self.assertEqual(key_handoff.render_page("en", value), neutral)

    def test_the_provider_name_is_escaped_as_text(self):
        provider = '<script>alert("x")</script>'
        page = key_handoff.render_page("en", provider)
        self.assertNotIn("<script>alert", page)
        parts = page_parts(page)
        for where in ("title", "heading", "lead", "where"):
            self.assertIn("&lt;script&gt;alert(&quot;x&quot;)&lt;/script&gt;", parts[where], where)

    def test_the_provider_name_never_reaches_the_script_block(self):
        provider = "OpenRouter</script><script>alert(1)</script>"
        page = key_handoff.render_page("en", provider)
        script = page.split("<script>", 1)[1]
        self.assertNotIn("OpenRouter", script)
        self.assertNotIn("alert(1)", script)

    def test_control_and_zero_width_characters_are_removed_from_the_provider_name(self):
        parts = page_parts(key_handoff.render_page("zh-CN", "  Open\nRouter\t\u200b官方\x00\x07  "))
        for where in ("title", "heading", "lead", "where"):
            self.assertIn("Open Router 官方", parts[where], where)
            for bad in ("\x00", "\x07", "\u200b", "\n", "\t"):
                self.assertNotIn(bad, parts[where], where)

    def test_a_long_provider_name_is_cut_to_64_characters(self):
        page = key_handoff.render_page("en", "A" * 100)
        self.assertIn("A" * 64, page)
        self.assertNotIn("A" * 65, page)

    def test_the_page_shows_no_key_or_endpoint(self):
        page = key_handoff.render_page("en", "OpenRouter")
        self.assertNotIn("sk-test-1234567890abcdef", page)
        self.assertNotIn("https://openrouter.ai/api/v1", page)

    def test_the_served_page_shows_the_provider_passed_to_start(self):
        _, _, url = self.start("en", "OpenRouter")
        status, page = get(url)
        self.assertEqual(status, 200)
        self.assertIn("<title>DeckyDSH · OpenRouter API key</title>", page)
        self.assertIn("DeckyDSH · OpenRouter API key", page)

    def test_starting_again_updates_the_running_page(self):
        _, _, url = self.start("en", "OpenRouter")
        state = self.handoff.start("zh-CN", "DeepSeek 官方")
        self.assertEqual(state, {"phase": "waiting", "url": url})
        status, page = get(url)
        self.assertEqual(status, 200)
        self.assertIn("DeckyDSH · DeepSeek 官方 API Key", page)
        self.assertIn("发送到掌机", page)
        self.assertNotIn("OpenRouter", page)


TARGET = {"preset": "openrouter", "protocol": "openai-completions",
          "base_url": "https://openrouter.ai/api/v1", "env_name": "OPENROUTER_API_KEY"}


class TargetHandoffTest(unittest.TestCase):
    def setUp(self):
        self.saved, self.checked, self.notified = [], [], []
        self.result = "ok"

        def check(key, target):
            self.checked.append((key, target))
            return self.result

        def save(key, target):
            self.saved.append((key, target))

        self.handoff = key_handoff.KeyHandoff(
            check=check, save=save, on_saved=lambda: self.notified.append(True),
            address=lambda: "127.0.0.1", ports=range(18805, 18825))
        self.addCleanup(self.handoff.stop)

    def start(self, target=None, language="en", provider="OpenRouter"):
        state = self.handoff.start(language, provider, TARGET if target is None else target)
        self.assertEqual(state["phase"], "waiting")
        parts = urllib.parse.urlsplit(state["url"])
        return f"{parts.scheme}://{parts.netloc}", urllib.parse.parse_qs(parts.query)["t"][0], state["url"]

    def wait_gone(self, url):
        for _ in range(60):
            try:
                status, _ = get(url)
            except OSError:
                return
            if status != 200:
                return
            time.sleep(0.05)
        self.fail("the old link still answers")

    def test_the_phone_submits_to_the_draft_target(self):
        base, token, _ = self.start()
        self.assertEqual(post(base + "/key", {"token": token, "key": "  sk-draft  "}),
                         (200, {"result": "ok"}))
        self.assertEqual(self.checked, [("sk-draft", TARGET)])
        self.assertEqual(self.saved, [("sk-draft", TARGET)])
        self.assertEqual(self.handoff.saved_target(), TARGET)
        self.assertEqual(self.handoff.snapshot(), {"phase": "saved", "url": None})
        self.assertEqual(self.notified, [True])

    def test_a_target_handoff_does_not_need_the_saved_provider_to_be_available(self):
        handoff = key_handoff.KeyHandoff(
            check=lambda key, target: "ok",
            save=lambda key, target: None,
            available=lambda: False,
            address=lambda: "127.0.0.1",
            ports=range(18825, 18845),
        )
        self.addCleanup(handoff.stop)
        self.assertEqual(handoff.start("en", "OpenRouter", TARGET)["phase"], "waiting")

    def test_an_unsupported_check_still_saves_the_target_and_returns_saved_unverified(self):
        base, token, _ = self.start()
        self.result = "unsupported"
        self.assertEqual(post(base + "/key", {"token": token, "key": "  sk-draft  "}),
                         (200, {"result": "saved_unverified"}))
        self.assertEqual(self.checked, [("sk-draft", TARGET)])
        self.assertEqual(self.saved, [("sk-draft", TARGET)])
        self.assertEqual(self.notified, [True])
        self.assertEqual(self.handoff.saved_target(), TARGET)
        self.assertEqual(self.handoff.snapshot(), {"phase": "saved", "url": None})

    def test_a_malformed_key_is_not_saved_or_handed_over(self):
        base, token, _ = self.start()
        self.result = "malformed"
        self.assertEqual(post(base + "/key", {"token": token, "key": "sk-中文"}),
                         (200, {"result": "malformed"}))
        self.assertEqual(self.checked, [("sk-中文", TARGET)])
        self.assertEqual(self.saved, [])
        self.assertEqual(self.notified, [])
        self.assertIsNone(self.handoff.saved_target())
        self.assertEqual(self.handoff.snapshot()["phase"], "waiting")

    def test_starting_again_with_the_same_target_reuses_the_link(self):
        base, token, url = self.start()
        state = self.handoff.start("zh-CN", "OpenRouter", dict(TARGET))
        self.assertEqual(state, {"phase": "waiting", "url": url})
        status, page = get(url)
        self.assertEqual(status, 200)
        self.assertIn("DeckyDSH · OpenRouter API Key", page)

    def test_starting_with_another_target_replaces_the_link_and_the_token(self):
        base, token, old_url = self.start()
        other = {"preset": "openai", "protocol": "openai-completions",
                 "base_url": "https://api.openai.com/v1", "env_name": "OPENAI_API_KEY"}
        state = self.handoff.start("en", "OpenAI", other)
        self.assertEqual(state["phase"], "waiting")
        new_url = state["url"]
        parts = urllib.parse.urlsplit(new_url)
        new_base = f"{parts.scheme}://{parts.netloc}"
        new_token = urllib.parse.parse_qs(parts.query)["t"][0]
        self.assertNotEqual(new_url, old_url)
        self.assertNotEqual(new_token, token)
        self.assertEqual(post(new_base + "/key", {"token": token, "key": "sk-old"}),
                         (403, {"result": "expired"}))
        self.assertEqual(post(new_base + "/key", {"token": new_token, "key": "sk-new"}),
                         (200, {"result": "ok"}))
        self.assertEqual(self.saved, [("sk-new", other)])
        self.assertEqual(self.handoff.saved_target(), other)
        self.wait_gone(old_url)

    def test_an_invalid_target_invalidates_the_link_and_forgets_the_target(self):
        base, token, url = self.start()
        state = self.handoff.start("en", "OpenRouter", {"preset": "custom"})
        self.assertEqual(state, {"phase": "unavailable", "url": None})
        self.assertEqual(self.handoff.snapshot(), {"phase": "unavailable", "url": None})
        self.assertIsNone(self.handoff.saved_target())
        self.assertEqual(self.checked, [])
        self.assertEqual(self.saved, [])
        self.wait_gone(url)

    def test_invalidate_ends_the_link_and_forgets_the_target(self):
        _, _, url = self.start()
        self.assertEqual(self.handoff.invalidate(), {"phase": "unavailable", "url": None})
        self.assertIsNone(self.handoff.saved_target())
        self.assertFalse(self.handoff.stop_target(TARGET))
        self.wait_gone(url)

    def test_stop_clears_the_target(self):
        self.start()
        self.handoff.stop()
        self.assertIsNone(self.handoff.saved_target())
        self.assertFalse(self.handoff.stop_target(TARGET))

    def test_stop_target_only_stops_the_matching_target(self):
        _, _, url = self.start()
        other = {"preset": "openai", "protocol": "openai-completions",
                 "base_url": "https://api.openai.com/v1", "env_name": "OPENAI_API_KEY"}
        self.assertFalse(self.handoff.stop_target(other))
        self.assertFalse(self.handoff.stop_target(None))
        self.assertFalse(self.handoff.stop_target({"preset": "custom"}))
        self.assertEqual(self.handoff.snapshot()["phase"], "waiting")
        self.assertEqual(get(url)[0], 200)
        self.assertTrue(self.handoff.stop_target(TARGET))
        self.assertEqual(self.handoff.snapshot(), {"phase": "off", "url": None})
        self.assertIsNone(self.handoff.saved_target())
        self.wait_gone(url)

    def test_a_saved_target_is_only_available_after_the_key_is_saved(self):
        self.start()
        self.assertIsNone(self.handoff.saved_target())
        base, token, _ = self.start()
        self.assertEqual(post(base + "/key", {"token": token, "key": "sk-draft"}),
                         (200, {"result": "ok"}))
        self.assertEqual(self.handoff.saved_target(), TARGET)
        other = {"preset": "openai", "protocol": "openai-completions",
                 "base_url": "https://api.openai.com/v1", "env_name": "OPENAI_API_KEY"}
        self.assertFalse(self.handoff.stop_target(other))
        self.assertEqual(self.handoff.saved_target(), TARGET)
        self.assertTrue(self.handoff.stop_target(TARGET))
        self.assertIsNone(self.handoff.saved_target())

    def test_the_snapshot_and_page_never_contain_the_target_or_key(self):
        base, token, url = self.start()
        snapshot = json.dumps(self.handoff.snapshot())
        self.assertEqual(set(self.handoff.snapshot()), {"phase", "url"})
        status, page = get(url)
        self.assertEqual(status, 200)
        for secret in ("openrouter.ai", "openrouter_api_key", "openai-completions", "sk-draft"):
            self.assertNotIn(secret, snapshot.lower())
            self.assertNotIn(secret, page.lower())
        self.assertNotIn(token, page)


if __name__ == "__main__":
    unittest.main()
