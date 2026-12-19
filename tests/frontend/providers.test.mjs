import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { en, zhCN, zhTW } from "../../src/utils/locales.ts";
import {
  formatFetchedAt, probeKeyNotice, providerHandoffKey, providerModelOptions, sameProvider, savedKeyUsable, statusText,
} from "../../src/utils/providerForm.ts";
import {
  PRESETS, PRESET_ORDER, PROTOCOL_ORDER, keyStepHeaderButtons, modelIds, providerDefaults, providerKeyEntryVisible,
  providerKeyInputVisible, providerKeyReady, protocolLabelKey,
} from "../../src/utils/providers.ts";

const provider = (overrides = {}) => ({
  preset: "deepseek", protocol: "openai-completions", base_url: "https://api.deepseek.com",
  model: "deepseek-flash", models: [], models_fetched_at: null, vision_enabled: true, ...overrides,
});

test("every preset is listed once and its default protocol is one it offers", () => {
  assert.deepEqual([...PRESET_ORDER].sort(), Object.keys(PRESETS).sort());
  assert.equal(new Set(PRESET_ORDER).size, PRESET_ORDER.length);
  for (const preset of PRESET_ORDER) {
    const info = PRESETS[preset];
    assert.ok(PROTOCOL_ORDER.includes(info.protocol), preset);
    assert.ok(info.protocols.includes(info.protocol), preset);
    assert.ok(info.protocols.length > 0, preset);
    assert.ok(info.labelKey in en, preset);
  }
});

test("presets carry the agreed defaults", () => {
  assert.equal(PRESETS.deepseek.fixedBaseUrl, true);
  assert.equal(PRESETS.deepseek.baseUrl, "https://api.deepseek.com");
  assert.deepEqual(PRESETS.deepseek.protocols, ["openai-completions"]);
  assert.equal(PRESETS.deepseek.keyOptional, false);
  assert.deepEqual(PRESETS.deepseek.defaultModels.map(model => model.id), ["deepseek-flash", "deepseek-v4-pro"]);
  assert.deepEqual(PRESETS.custom.protocols, PROTOCOL_ORDER);
  assert.equal(PRESETS.custom.baseUrl, "");
  assert.equal(PRESETS.custom.keyOptional, true);
  assert.equal(PRESETS.custom.keyConfigurable, true);
  assert.equal(PRESETS.ollama.keyOptional, true);
  assert.equal(PRESETS.ollama.keyConfigurable, false);
  assert.equal(PRESETS.deepseek.keyConfigurable, true);
  assert.equal(PRESETS.openai.fixedBaseUrl, false);
});

test("providerDefaults keeps vision and does not share the preset model list", () => {
  const first = providerDefaults("deepseek", false);
  assert.equal(first.vision_enabled, false);
  assert.equal(first.models_fetched_at, null);
  assert.equal(first.protocol, "openai-completions");
  first.models[0].name = "changed";
  assert.equal(PRESETS.deepseek.defaultModels[0].name, "DeepSeek-V4.1-Flash");
  assert.deepEqual(providerDefaults("openai", true).models, []);
});

test("model ids keep their order and lose duplicates", () => {
  assert.deepEqual(modelIds([{ id: "a" }, { id: "b" }, { id: "a" }, { id: "c" }]), ["a", "b", "c"]);
  assert.deepEqual(modelIds([]), []);
});

test("protocol labels are distinct translated keys", () => {
  const labels = PROTOCOL_ORDER.map(protocolLabelKey);
  assert.equal(new Set(labels).size, PROTOCOL_ORDER.length);
  for (const label of labels) assert.ok(label in en, label);
});

test("all three catalogs define the same keys and placeholders", () => {
  const keys = Object.keys(en).sort();
  assert.deepEqual(Object.keys(zhCN).sort(), keys);
  assert.deepEqual(Object.keys(zhTW).sort(), keys);
  const placeholders = text => [...String(text).matchAll(/\{(\w+)\}/g)].map(match => match[1]).sort().join(",");
  for (const key of keys) {
    assert.equal(placeholders(zhCN[key]), placeholders(en[key]), `zhCN ${key}`);
    assert.equal(placeholders(zhTW[key]), placeholders(en[key]), `zhTW ${key}`);
  }
});

test("the provider page has its own wording in every language", () => {
  const keys = [
    "providerPreset", "providerProtocol", "providerBaseUrl", "providerApiKey", "providerKeySaved", "providerKeyNone",
    "providerKeySaveProviderFirst", "providerKeyFetchFirst", "providerKeyOtherProvider", "providerFetchModels", "providerModel", "providerModelManual",
    "providerTestConnection",
    "providerTestOkCount", "providerVision", "providerVisionDeepseekNote", "providerSave", "providerSavedOk",
    "providerUnsaved", "providerStatusOk", "providerStatusInvalid", "providerStatusUnsupported", "providerStatusNetwork",
    "providerStatusEmpty", "chatVisionUnsupported",
  ];
  for (const key of keys) {
    for (const [name, catalog] of [["en", en], ["zhCN", zhCN], ["zhTW", zhTW]]) {
      assert.equal(typeof catalog[key], "string", `${name} ${key}`);
      assert.ok(catalog[key].trim().length > 0, `${name} ${key}`);
    }
  }
});

test("sameProvider notices every field the backend saves", () => {
  const base = provider();
  assert.equal(sameProvider(base, provider()), true);
  assert.equal(sameProvider(base, provider({ preset: "custom" })), false);
  assert.equal(sameProvider(base, provider({ protocol: "openai-responses" })), false);
  assert.equal(sameProvider(base, provider({ base_url: "https://relay.example/v1" })), false);
  assert.equal(sameProvider(base, provider({ model: "deepseek-v4-pro" })), false);
  assert.equal(sameProvider(base, provider({ vision_enabled: false })), false);
  assert.equal(sameProvider(base, provider({ models_fetched_at: "2026-01-02T03:04:05.000Z" })), false);
  assert.equal(sameProvider(base, provider({ models: [{ id: "deepseek-flash" }] })), false);
  assert.equal(sameProvider(
    provider({ models: [{ id: "a", name: "A" }] }),
    provider({ models: [{ id: "a", name: "B" }] }),
  ), false);
  assert.equal(sameProvider(
    provider({ models: [{ id: "a" }, { id: "b" }] }),
    provider({ models: [{ id: "b" }, { id: "a" }] }),
  ), false);
});

test("the model dropdown falls back to the typed id and trims it", () => {
  const models = [{ id: "a", name: "Model A" }, { id: "b" }];
  assert.deepEqual(providerModelOptions(models, ""), [
    { data: "a", label: "Model A (a)" },
    { data: "b", label: "b" },
  ]);
  assert.deepEqual(providerModelOptions(models, " a "), [
    { data: "a", label: "Model A (a)" },
    { data: "b", label: "b" },
  ]);
  assert.deepEqual(providerModelOptions(models, " typed "), [
    { data: "typed", label: "typed" },
    { data: "a", label: "Model A (a)" },
    { data: "b", label: "b" },
  ]);
  assert.deepEqual(providerModelOptions([], "typed"), [{ data: "typed", label: "typed" }]);
});

test("the fetch time is shown as readable UTC", () => {
  assert.equal(formatFetchedAt("2026-01-02T03:04:05.000Z"), "2026-01-02 03:04:05.000 UTC");
});

test("every fetch status has a translated fallback", () => {
  const t = key => `t:${key}`;
  assert.equal(statusText(t, "ok"), "t:providerStatusOk");
  assert.equal(statusText(t, "invalid"), "t:providerStatusInvalid");
  assert.equal(statusText(t, "unsupported"), "t:providerStatusUnsupported");
  assert.equal(statusText(t, "network"), "t:providerStatusNetwork");
  assert.equal(statusText(t, "empty"), "t:providerStatusEmpty");
});

test("the saved key is only reused for the saved endpoint", () => {
  const saved = provider();
  assert.equal(savedKeyUsable(saved, saved, true), true);
  assert.equal(savedKeyUsable(saved, saved, false), false);
  assert.equal(savedKeyUsable(provider({ base_url: "https://api.deepseek.com/" }), saved, true), true);
  assert.equal(savedKeyUsable(provider({ base_url: "https://relay.example/v1" }), saved, true), false);
  assert.equal(savedKeyUsable(provider({ protocol: "openai-responses" }), saved, true), false);
  assert.equal(savedKeyUsable(provider({ preset: "custom" }), saved, true), false);
});

test("an empty key never lets the backend send the saved key to another endpoint", () => {
  const saved = provider();
  assert.equal(probeKeyNotice(saved, saved, true, false), null);
  assert.equal(probeKeyNotice(saved, saved, false, false), "providerKeyEmpty");
  assert.equal(probeKeyNotice(provider({ base_url: "https://relay.example/v1" }), saved, true, false), "providerKeyOtherProvider");
  assert.equal(probeKeyNotice(provider({ preset: "custom", base_url: "https://relay.example/v1" }), saved, true, true), "providerKeyOtherProvider");
  assert.equal(probeKeyNotice(provider({ preset: "custom", base_url: "https://relay.example/v1" }), saved, false, true), null);
  assert.equal(probeKeyNotice(provider({ preset: "ollama", base_url: "http://127.0.0.1:11434/v1" }), saved, false, true), null);
  assert.equal(probeKeyNotice(provider({ preset: "openai", base_url: "https://api.openai.com/v1" }), saved, false, false), "providerKeyEmpty");
});

test("the settings page keeps the key masked and uses the bridge RPCs", () => {
  const source = readFileSync(new URL("../../src/views/ProviderSettings.tsx", import.meta.url), "utf8");
  assert.match(source, /bIsPassword/);
  assert.match(source, /\{\.\.\.PASSWORD\}/);
  // The input is bound to the local draft, never to the masked value from get_settings.
  assert.match(source, /value=\{key\}/);
  assert.doesNotMatch(source, /value=\{settings\.api_key_masked\}/);
  assert.match(source, /masked: settings\.api_key_masked/);
  for (const rpc of ["fetchModelsRpc", "testConnectionRpc", "saveApiKey", "clearApiKey"]) {
    assert.match(source, new RegExp(rpc), rpc);
  }
  assert.match(source, /onChange\(\{ provider: next \}\)/);
  assert.match(source, /providerVisionDeepseekNote/);
  for (const key of [
    "providerPreset", "providerProtocol", "providerBaseUrl", "providerApiKey", "providerFetchModels",
    "providerModel", "providerModelManual", "providerTestConnection", "providerVision", "providerSave",
  ]) {
    assert.match(source, new RegExp(`t\\("${key}"\\)`), key);
  }
});

test("a saved provider is ready with a key or when its preset needs none", () => {
  assert.equal(providerKeyReady(provider(), false), false);
  assert.equal(providerKeyReady(provider(), true), true);
  assert.equal(providerKeyReady(provider({ preset: "openai", base_url: "https://api.openai.com/v1" }), false), false);
  assert.equal(providerKeyReady(provider({ preset: "openai", base_url: "https://api.openai.com/v1" }), true), true);
  assert.equal(providerKeyReady(provider({ preset: "ollama", base_url: "http://127.0.0.1:11434/v1" }), false), true);
  assert.equal(providerKeyReady(provider({ preset: "custom", base_url: "https://relay.example/v1" }), false), true);
});

test("the key handoff is tied to every saved provider field it validates against", () => {
  const saved = provider();
  assert.equal(providerHandoffKey(saved), providerHandoffKey(provider()));
  assert.notEqual(providerHandoffKey(saved), providerHandoffKey(provider({ preset: "openai", base_url: "https://api.openai.com/v1" })));
  assert.notEqual(providerHandoffKey(saved), providerHandoffKey(provider({ protocol: "openai-responses" })));
  assert.notEqual(providerHandoffKey(saved), providerHandoffKey(provider({ base_url: "https://relay.example/v1" })));
  assert.notEqual(providerHandoffKey(saved), providerHandoffKey(provider({ model: "deepseek-v4-pro" })));
});

test("the QR stays hidden for a draft or keyless preset; a keyed draft can still enter a key to fetch models", () => {
  assert.equal(providerKeyEntryVisible(provider(), false), true);
  assert.equal(providerKeyEntryVisible(provider({ preset: "openai", base_url: "https://api.openai.com/v1" }), false), true);
  // An unsaved draft still belongs to the previous saved provider.
  assert.equal(providerKeyEntryVisible(provider(), true), false);
  assert.equal(providerKeyEntryVisible(provider({ preset: "openai", base_url: "https://api.openai.com/v1" }), true), false);
  // Local and custom endpoints are allowed to run without a key.
  assert.equal(providerKeyEntryVisible(provider({ preset: "ollama", base_url: "http://127.0.0.1:11434/v1" }), false), false);
  assert.equal(providerKeyEntryVisible(provider({ preset: "custom", base_url: "https://relay.example/v1" }), false), false);
  // A keyed draft needs its own key to fetch models before the provider is saved.
  assert.equal(providerKeyInputVisible(provider()), true);
  assert.equal(providerKeyInputVisible(provider({ preset: "openai", base_url: "https://api.openai.com/v1" })), true);
  assert.equal(providerKeyInputVisible(provider({ preset: "ollama", base_url: "http://127.0.0.1:11434/v1" })), false);
  assert.equal(providerKeyInputVisible(provider({ preset: "custom", base_url: "https://relay.example/v1" })), false);
});

test("custom exposes an optional key area on demand; Ollama never does", () => {
  const custom = provider({ preset: "custom", base_url: "https://relay.example/v1" });
  const ollama = provider({ preset: "ollama", base_url: "http://127.0.0.1:11434/v1" });
  // Custom is keyless by default and only shows key controls after expanding.
  assert.equal(providerKeyEntryVisible(custom, false), false);
  assert.equal(providerKeyEntryVisible(custom, false, true), true);
  assert.equal(providerKeyEntryVisible(custom, true, true), false);
  assert.equal(providerKeyInputVisible(custom), false);
  assert.equal(providerKeyInputVisible(custom, true), true);
  // Ollama stays strictly keyless even when the flag is passed.
  assert.equal(providerKeyEntryVisible(ollama, false, true), false);
  assert.equal(providerKeyInputVisible(ollama, true), false);
  // Required-key presets keep their existing behavior with or without the flag.
  assert.equal(providerKeyEntryVisible(provider(), false), true);
  assert.equal(providerKeyEntryVisible(provider(), false, false), true);
  assert.equal(providerKeyInputVisible(provider()), true);
  assert.equal(providerKeyInputVisible(provider(), false), true);
});

test("the wizard and quick access panel use the saved provider, not a draft, for readiness", () => {
  const setup = readFileSync(new URL("../../src/views/SetupPage.tsx", import.meta.url), "utf8");
  const panel = readFileSync(new URL("../../src/views/Panel.tsx", import.meta.url), "utf8");
  for (const source of [setup, panel]) {
    assert.match(source, /providerKeyReady\(settings\.provider, status\.has_api_key\)/);
    assert.doesNotMatch(source, /providerKeyReady\(draft/);
  }
  assert.match(panel, /Promise\.all\(\[getStatus\(\), getSettings\(\)\]\)/);
  assert.match(setup, /useProviderForm\(\{/);
  assert.match(setup, /verifyKey: checkApiKey/);
  assert.match(setup, /providerKeyEntryVisible\(settings\.provider, dirty, keyExpanded\)/);
  assert.match(setup, /providerKeyInputVisible\(draft, keyExpanded\)/);
  assert.match(setup, /providerKeyFetchFirst/);
  assert.match(setup, /<PhoneHandoff\s+key=\{handoffKey\}/);
  assert.match(setup, /keyOptionalNote/);
  assert.match(setup, /doneKeyNotNeeded/);
});

test("the custom key area is opt-in, keeps the masked hint, and does not auto-advance", () => {
  const setup = readFileSync(new URL("../../src/views/SetupPage.tsx", import.meta.url), "utf8");
  assert.match(setup, /keyCustomOptionalNote/);
  assert.match(setup, /keyOptionalShow/);
  assert.match(setup, /keyOptionalHide/);
  assert.match(setup, /keyConfigurable/);
  // Saving a key for a keyless preset stays on the step; keyed presets still advance.
  assert.match(setup, /if \(!PRESETS\[settings\.provider\.preset\]\.keyOptional\) onNext\(\)/);
  // The masked value comes from get_settings, never from the key input.
  assert.match(setup, /providerKeySaved", \{ masked: settings\.api_key_masked \}/);
  assert.doesNotMatch(setup, /masked: key/);
  // Only the custom preset gets an expand button; Ollama is filtered by keyConfigurable.
  assert.match(setup, /info\.keyConfigurable && \(/);
});

test("the first-run key step no longer names DeepSeek as the only provider", () => {
  const keys = [
    "setupBody", "keyTitle", "keyBody", "keyWhere", "phoneTitle", "phoneBody",
    "keyInvalid", "keyNetwork", "keyOptionalNote", "safetyWarning", "doneKeyNotNeeded",
  ];
  for (const key of keys) {
    for (const [name, catalog] of [["en", en], ["zhCN", zhCN], ["zhTW", zhTW]]) {
      assert.equal(typeof catalog[key], "string", `${name} ${key}`);
      assert.doesNotMatch(catalog[key], /DeepSeek|deepseek/i, `${name} ${key}`);
    }
  }
});

test("the key step header follows the saved preset, never the unsaved edits", () => {
  // A saved custom relay keeps "next" while its base URL/model is being edited;
  // only expanding the optional key area adds "save key" beside "next".
  const custom = provider({ preset: "custom", base_url: "https://relay.example/v1" });
  assert.deepEqual(keyStepHeaderButtons(custom), { primary: "next", showNext: false, showLater: false });
  assert.deepEqual(keyStepHeaderButtons(custom, false), { primary: "next", showNext: false, showLater: false });
  assert.deepEqual(keyStepHeaderButtons(provider({ preset: "custom", base_url: "https://relay2.example/v1" })), {
    primary: "next", showNext: false, showLater: false,
  });
  assert.deepEqual(keyStepHeaderButtons(custom, true), { primary: "save", showNext: true, showLater: false });
  assert.deepEqual(keyStepHeaderButtons(provider({ preset: "custom", base_url: "https://relay2.example/v1" }), true), {
    primary: "save", showNext: true, showLater: false,
  });

  // Ollama is strictly keyless in every state: only "next", never "later".
  const ollama = provider({ preset: "ollama", base_url: "http://127.0.0.1:11434/v1" });
  assert.deepEqual(keyStepHeaderButtons(ollama), { primary: "next", showNext: false, showLater: false });
  assert.deepEqual(keyStepHeaderButtons(ollama, true), { primary: "next", showNext: false, showLater: false });

  // Providers that require a key always show "check and save" plus "later",
  // and never an extra "next".
  for (const preset of PRESET_ORDER.filter(name => !PRESETS[name].keyOptional)) {
    const saved = provider({ preset });
    assert.deepEqual(keyStepHeaderButtons(saved), { primary: "check", showNext: false, showLater: true }, preset);
    assert.deepEqual(keyStepHeaderButtons(saved, true), { primary: "check", showNext: false, showLater: true }, preset);
  }

  // The component feeds the decision only the saved provider and expansion
  // state; dirty only disables the save/check button and hides the QR code.
  const setup = readFileSync(new URL("../../src/views/SetupPage.tsx", import.meta.url), "utf8");
  assert.match(setup, /const keyOptional = PRESETS\[settings\.provider\.preset\]\.keyOptional;/);
  assert.doesNotMatch(setup, /!dirty && PRESETS\[settings\.provider\.preset\]\.keyOptional/);
  assert.match(setup, /const headerButtons = keyStepHeaderButtons\(settings\.provider, keyExpanded\);/);
  assert.match(setup, /const saveKeyDisabled = dirty \|\| !key\.trim\(\) \|\| working;/);
  assert.match(setup, /disabled=\{saveKeyDisabled\}/);
  assert.match(setup, /\{headerButtons\.showLater && <Button onClick=\{onNext\}>\{t\("keyLater"\)\}<\/Button>\}/);
  assert.doesNotMatch(setup, /\n\s*<Button onClick=\{onNext\}>\{t\("keyLater"\)\}<\/Button>\n\s*<\/Header>/);
});
