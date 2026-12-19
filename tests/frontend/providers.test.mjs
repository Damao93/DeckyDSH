import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { en, zhCN, zhTW } from "../../src/utils/locales.ts";
import {
  formatFetchedAt, keyCheckOutcome, probeKeyNotice, providerModelOptions, providerTargetKey, sameKeyEndpoint,
  sameProvider, savedKeyUsable, statusText,
} from "../../src/utils/providerForm.ts";
import {
  PRESETS, PRESET_ORDER, PROTOCOL_ORDER, keyStepHeaderButtons, modelIds, providerDefaults, providerKeyEntryVisible,
  providerKeyInputVisible, providerKeyReady, providerKeyTarget, protocolLabelKey,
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

test("each key check result decides save, message and advance", () => {
  assert.deepEqual(keyCheckOutcome("ok"), { save: true, messageKey: null, advance: true });
  assert.deepEqual(keyCheckOutcome("unsupported"), {
    save: true, messageKey: "keyUnsupportedSaved", advance: false,
  });
  assert.deepEqual(keyCheckOutcome("malformed"), {
    save: false, messageKey: "keyMalformed", advance: false,
  });
  assert.deepEqual(keyCheckOutcome("invalid"), {
    save: false, messageKey: "keyInvalid", advance: false,
  });
  assert.deepEqual(keyCheckOutcome("network"), {
    save: false, messageKey: "keyNetwork", advance: false,
  });
});

test("the saved key is only reused for the saved endpoint", () => {
  const saved = provider();
  assert.equal(savedKeyUsable(saved, saved, true), true);
  assert.equal(savedKeyUsable(saved, saved, false), false);
  assert.equal(savedKeyUsable(provider({ base_url: "https://api.deepseek.com/" }), saved, true), true);
  assert.equal(savedKeyUsable(provider({ base_url: "https://relay.example/v1" }), saved, true), false);
  assert.equal(savedKeyUsable(provider({ protocol: "openai-responses" }), saved, true), false);
  assert.equal(savedKeyUsable(provider({ preset: "custom" }), saved, true), false);
  // The endpoint comparison trims surrounding whitespace and trailing slashes.
  assert.equal(sameKeyEndpoint(provider({ base_url: "  https://api.deepseek.com///  " }), saved), true);
  assert.equal(sameKeyEndpoint(provider({ base_url: "https://api.deepseek.com/v1" }), saved), false);
  assert.equal(sameKeyEndpoint(provider({ protocol: "openai-responses" }), saved), false);
  assert.equal(sameKeyEndpoint(provider({ preset: "custom" }), saved), false);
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

test("the settings page takes a draft key by QR and follows the check result", () => {
  const source = readFileSync(new URL("../../src/views/ProviderSettings.tsx", import.meta.url), "utf8");
  // The QR and manual key field belong to the draft endpoint, even before the
  // provider is saved; Settings always passes the expanded flag for custom.
  assert.match(source, /const keyTarget = providerKeyTarget\(draft, true\);/);
  assert.match(source, /const keyEntryVisible = providerKeyEntryVisible\(draft, true\);/);
  assert.match(source, /\{keyEntryVisible && keyTarget && \(/);
  assert.match(source, /<PhoneHandoff\s+key=\{targetKey\}/);
  assert.match(source, /provider=\{draftProviderName\}/);
  assert.match(source, /t\("settingsKeyQr"\)/);
  assert.match(source, /t\("keyQrDraftNote"\)/);
  assert.match(source, /const keyDraftNote = keyEntryVisible && keyTarget !== null && !sameKeyEndpoint\(draft, settings\.provider\);/);
  // The masked hint only appears for the endpoint the key was saved for.
  assert.match(source, /savedKeyMatches\s*\? t\("providerKeySaved", \{ masked: settings\.api_key_masked \}\)\s*: !savedPreset\s*\? t\("providerKeySaveProviderFirst"\)\s*: settings\.has_api_key\s*\? t\("providerKeyOtherProvider"\)\s*: t\("providerKeyNone"\)/);
  // The check result drives the message, whether the key is saved, and whether
  // a wizard step may advance.
  assert.match(source, /outcome = keyCheckOutcome\(check\);/);
  assert.match(source, /if \(!outcome\.save\)/);
  assert.match(source, /outcome\?\.messageKey \? t\(outcome\.messageKey\) : t\("providerKeySavedOk"\)/);
  assert.match(source, /if \(verifyKey && outcome\?\.advance\) await onKeySaved\?\.\(\);/);
  assert.doesNotMatch(source, /check !== "ok"/);
});

test("a saved provider is ready with a key or when its preset needs none", () => {
  assert.equal(providerKeyReady(provider(), false), false);
  assert.equal(providerKeyReady(provider(), true), true);
  assert.equal(providerKeyReady(provider({ preset: "openai", base_url: "https://api.openai.com/v1" }), false), false);
  assert.equal(providerKeyReady(provider({ preset: "openai", base_url: "https://api.openai.com/v1" }), true), true);
  assert.equal(providerKeyReady(provider({ preset: "ollama", base_url: "http://127.0.0.1:11434/v1" }), false), true);
  assert.equal(providerKeyReady(provider({ preset: "custom", base_url: "https://relay.example/v1" }), false), true);
});

test("the key handoff target is tied to the endpoint, never the model", () => {
  const saved = provider();
  assert.deepEqual(providerKeyTarget(saved), {
    preset: "deepseek", protocol: "openai-completions", base_url: "https://api.deepseek.com",
  });
  assert.equal(providerTargetKey(providerKeyTarget(saved)), providerTargetKey(providerKeyTarget(provider())));
  // DeepSeek's official route is fixed, so editing the draft URL cannot move it.
  assert.equal(providerTargetKey(providerKeyTarget(saved)), providerTargetKey(providerKeyTarget(provider({ base_url: "https://relay.example/v1" }))));
  assert.notEqual(providerTargetKey(providerKeyTarget(saved)), providerTargetKey(providerKeyTarget(provider({ preset: "openai", base_url: "https://api.openai.com/v1" }))));
  assert.notEqual(providerTargetKey(providerKeyTarget(saved)), providerTargetKey(providerKeyTarget(provider({ protocol: "openai-responses" }))));

  const openai = provider({ preset: "openai", base_url: "https://api.openai.com/v1" });
  assert.notEqual(
    providerTargetKey(providerKeyTarget(openai)),
    providerTargetKey(providerKeyTarget(provider({ preset: "openai", base_url: "https://relay.example/v1" }))),
  );
  // A trailing slash is the same endpoint and keeps the same target.
  assert.equal(
    providerTargetKey(providerKeyTarget(openai)),
    providerTargetKey(providerKeyTarget(provider({ preset: "openai", base_url: "https://api.openai.com/v1/" }))),
  );
  // The model, vision switch and cached model list are not part of the target.
  const edited = provider({ model: "deepseek-v4-pro", vision_enabled: false, models: [{ id: "deepseek-v4-pro" }] });
  assert.deepEqual(providerKeyTarget(edited), providerKeyTarget(saved));
  assert.equal(providerTargetKey(providerKeyTarget(edited)), providerTargetKey(providerKeyTarget(saved)));
});

test("the QR follows the draft endpoint, not whether it was saved; keyless presets still have no QR", () => {
  assert.equal(providerKeyEntryVisible(provider(), false), true);
  assert.equal(providerKeyEntryVisible(provider({ preset: "openai", base_url: "https://api.openai.com/v1" }), false), true);
  // A draft with a required key can receive one before the provider is saved.
  assert.equal(providerKeyEntryVisible(provider({ base_url: "https://draft.example/v1" }), true), true);
  assert.equal(providerKeyEntryVisible(provider({ preset: "openai", base_url: "https://draft.example/v1" }), false), true);
  // No base URL means no endpoint to send a key to.
  assert.equal(providerKeyEntryVisible(provider({ preset: "openai", base_url: "   " })), false);
  // Local and custom endpoints are allowed to run without a key.
  assert.equal(providerKeyEntryVisible(provider({ preset: "ollama", base_url: "http://127.0.0.1:11434/v1" }), false), false);
  assert.equal(providerKeyEntryVisible(provider({ preset: "ollama", base_url: "http://127.0.0.1:11434/v1" }), true), false);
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
  assert.equal(providerKeyEntryVisible(custom, true), true);
  assert.equal(providerKeyInputVisible(custom), false);
  assert.equal(providerKeyInputVisible(custom, true), true);
  // Ollama stays strictly keyless even when the flag is passed.
  assert.equal(providerKeyEntryVisible(ollama, false), false);
  assert.equal(providerKeyEntryVisible(ollama, true), false);
  assert.equal(providerKeyInputVisible(ollama, true), false);
  // Required-key presets always offer a key, whether or not they are saved.
  assert.equal(providerKeyEntryVisible(provider(), false), true);
  assert.equal(providerKeyEntryVisible(provider(), true), true);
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
  assert.match(setup, /providerKeyEntryVisible\(draft, keyExpanded\)/);
  assert.match(setup, /providerKeyInputVisible\(draft, keyExpanded\)/);
  assert.match(setup, /providerKeyFetchFirst/);
  assert.match(setup, /<PhoneHandoff\s+key=\{targetKey\}/);
  assert.match(setup, /keyOptionalNote/);
  assert.match(setup, /doneKeyNotNeeded/);
});

test("the custom key area starts open, can be folded, and does not auto-advance", () => {
  const setup = readFileSync(new URL("../../src/views/SetupPage.tsx", import.meta.url), "utf8");
  // A custom relay's optional key area starts expanded; switching to another
  // preset folds it, and switching back opens it again.
  assert.match(setup, /useState\(\(\) => \{\s*const saved = PRESETS\[settings\.provider\.preset\];\s*return saved\.keyConfigurable && saved\.keyOptional;\s*\}\)/);
  assert.match(setup, /const preset = PRESETS\[draft\.preset\];\s*setKeyExpanded\(preset\.keyConfigurable && preset\.keyOptional\);/);
  assert.match(setup, /\{info\.keyOptional && \(\s*<div style=\{\{ \.\.\.providerBox, flexDirection: "row", alignItems: "center", color: colors\.success \}\}>/);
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
    "setupBody", "keyTitle", "keyBody", "keyWhere", "phoneTitle", "phoneSaved", "phoneBody",
    "providerKeyDraftHint", "providerKeyDraftReady",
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
  // state; dirty only disables the save/check button.
  const setup = readFileSync(new URL("../../src/views/SetupPage.tsx", import.meta.url), "utf8");
  assert.match(setup, /const keyOptional = PRESETS\[settings\.provider\.preset\]\.keyOptional;/);
  assert.doesNotMatch(setup, /!dirty && PRESETS\[settings\.provider\.preset\]\.keyOptional/);
  assert.doesNotMatch(setup, /providerKeyEntryVisible\(settings\.provider, dirty/);
  assert.match(setup, /const headerButtons = keyStepHeaderButtons\(settings\.provider, keyExpanded\);/);
  assert.match(setup, /const saveKeyDisabled = dirty \|\| !key\.trim\(\) \|\| working;/);
  assert.match(setup, /disabled=\{saveKeyDisabled\}/);
  assert.match(setup, /\{headerButtons\.showLater && <Button onClick=\{onNext\}>\{t\("keyLater"\)\}<\/Button>\}/);
  assert.doesNotMatch(setup, /\n\s*<Button onClick=\{onNext\}>\{t\("keyLater"\)\}<\/Button>\n\s*<\/Header>/);
});

test("the phone handoff names the draft provider and carries only its endpoint", () => {
  // Every preset has its own display name; the handoff gets that name, never
  // the preset id, a key, a base URL or a model.
  const names = new Set(PRESET_ORDER.map(preset => en[PRESETS[preset].labelKey]));
  assert.equal(names.size, PRESET_ORDER.length);
  for (const [name, catalog] of [["en", en], ["zhCN", zhCN], ["zhTW", zhTW]]) {
    assert.match(catalog.phoneTitle, /\{provider\}/, `${name} phoneTitle`);
    assert.match(catalog.keyManual, /\{provider\}/, `${name} keyManual`);
  }

  const setup = readFileSync(new URL("../../src/views/SetupPage.tsx", import.meta.url), "utf8");
  const handoff = readFileSync(new URL("../../src/views/PhoneHandoff.tsx", import.meta.url), "utf8");
  // The draft preset is the source of the provider name.
  assert.match(setup, /const draftProviderName = t\(PRESETS\[draft\.preset\]\.labelKey\);/);
  // The QR card title and the manual fallback both name that provider.
  assert.match(handoff, /t\("phoneTitle", \{ provider \}\)/);
  assert.match(setup, /t\("keyManual", \{ provider: draftProviderName \}\)/);
  // The handoff remounts on every endpoint field it validates against, and
  // the call carries only the language, display name and endpoint target.
  assert.match(setup, /<PhoneHandoff\s+key=\{targetKey\}\s+t=\{t\}\s+provider=\{draftProviderName\}\s+target=\{keyTarget\}\s+targetKey=\{targetKey\}/);
  assert.match(handoff, /function PhoneHandoff\(\{ t, provider, target, targetKey, onSaved \}: \{/);
  assert.match(handoff, /keyHandoffStart\(getLanguage\(\), provider, target\)\.then\(/);
  assert.match(handoff, /keyHandoffStop\(target\)/);
  assert.doesNotMatch(handoff, /keyHandoffStart\([^)]*(api_key|apiKey|base_url|model)/);
  assert.doesNotMatch(setup, /keyHandoffStart|keyHandoffStop/);
  assert.doesNotMatch(setup, /provider=\{[^}]*settings\.provider/);
  assert.doesNotMatch(setup, /savedProviderName/);

  // QR visibility follows the draft target: Ollama never offers one, a custom
  // relay only after expanding its optional key area, and an unsaved keyed
  // draft still shows one.
  const ollama = provider({ preset: "ollama", base_url: "http://127.0.0.1:11434/v1" });
  assert.equal(providerKeyEntryVisible(ollama, false), false);
  assert.equal(providerKeyEntryVisible(ollama, true), false);
  const custom = provider({ preset: "custom", base_url: "https://relay.example/v1" });
  assert.equal(providerKeyEntryVisible(custom, false), false);
  assert.equal(providerKeyEntryVisible(custom, true), true);
  assert.equal(providerKeyEntryVisible(provider({ base_url: "https://draft.example/v1" })), true);
  assert.match(setup, /\{keyEntryVisible && keyTarget && \(/);
  assert.doesNotMatch(setup, /handoffDoneKey/);
});

test("a handoff target is built from the draft endpoint only", () => {
  const deepseek = provider();
  assert.deepEqual(providerKeyTarget(deepseek), {
    preset: "deepseek", protocol: "openai-completions", base_url: "https://api.deepseek.com",
  });
  // Ollama has no key variable at all.
  assert.equal(providerKeyTarget(provider({ preset: "ollama", base_url: "http://127.0.0.1:11434/v1" }), true), null);
  // Custom is keyless until its optional area is expanded, and needs a URL.
  const custom = provider({ preset: "custom", base_url: "https://relay.example/v1/", protocol: "anthropic-messages" });
  assert.equal(providerKeyTarget(custom), null);
  assert.deepEqual(providerKeyTarget(custom, true), {
    preset: "custom", protocol: "anthropic-messages", base_url: "https://relay.example/v1",
  });
  assert.equal(providerKeyTarget(provider({ preset: "custom", base_url: "   " }), true), null);
  // A required-key preset with no URL has nowhere to send a key.
  assert.equal(providerKeyTarget(provider({ preset: "openai", base_url: "" })), null);
  // The target has exactly the endpoint fields; no key, model or vision flag.
  assert.deepEqual(Object.keys(providerKeyTarget(deepseek)).sort(), ["base_url", "preset", "protocol"]);
  assert.doesNotMatch(JSON.stringify(providerKeyTarget(deepseek)), /deepseek-flash|api_key|vision/i);
});

test("the QR is shown for a dirty keyed draft and hidden without a target", () => {
  const setup = readFileSync(new URL("../../src/views/SetupPage.tsx", import.meta.url), "utf8");
  assert.match(setup, /const keyTarget = providerKeyTarget\(draft, keyExpanded\);/);
  assert.match(setup, /const keyEntryVisible = providerKeyEntryVisible\(draft, keyExpanded\);/);
  assert.match(setup, /\{keyEntryVisible && keyTarget && \(/);
  assert.doesNotMatch(setup, /keyEntryVisible\s*=\s*providerKeyEntryVisible\([^)]*dirty/);
  assert.doesNotMatch(setup, /!dirty[^\n]*(keyEntryVisible|keyTarget|PhoneHandoff)/);
  // A dirty required-key draft and an expanded custom draft still get a target.
  assert.notEqual(providerKeyTarget(provider({ base_url: "https://draft.example/v1" })), null);
  assert.notEqual(providerKeyTarget(provider({ preset: "custom", base_url: "https://relay.example/v1" }), true), null);
  // Ollama, a folded custom relay and an empty URL get none.
  assert.equal(providerKeyTarget(provider({ preset: "ollama", base_url: "http://127.0.0.1:11434/v1" }), true), null);
  assert.equal(providerKeyTarget(provider({ preset: "custom", base_url: "https://relay.example/v1" }), false), null);
  assert.equal(providerKeyTarget(provider({ preset: "openai", base_url: "" })), null);
});

test("the handoff bridge calls carry the target and never a key or model", () => {
  const handoff = readFileSync(new URL("../../src/views/PhoneHandoff.tsx", import.meta.url), "utf8");
  const backend = readFileSync(new URL("../../src/utils/backend.ts", import.meta.url), "utf8");
  assert.match(handoff, /keyHandoffStart\(getLanguage\(\), provider, target\)\.then\(/);
  assert.match(handoff, /keyHandoffStop\(target\)/);
  const targetBlock = backend.match(/export interface ProviderKeyTarget \{([\s\S]*?)\n\}/);
  assert.ok(targetBlock, "ProviderKeyTarget interface");
  assert.match(targetBlock[1], /preset: ProviderPreset;/);
  assert.match(targetBlock[1], /protocol: ProviderProtocol;/);
  assert.match(targetBlock[1], /base_url: string;/);
  assert.doesNotMatch(targetBlock[1], /api_key|apiKey|model|vision/i);
  assert.match(backend, /keyHandoffStart = callable<\[language: string, provider: string, target: ProviderKeyTarget\], KeyHandoffState>/);
  assert.match(backend, /keyHandoffStop = callable<\[target\?: ProviderKeyTarget\], void>/);
});

test("a draft handoff stays on the success card; only a saved keyed provider advances", () => {
  const setup = readFileSync(new URL("../../src/views/SetupPage.tsx", import.meta.url), "utf8");
  const handoff = readFileSync(new URL("../../src/views/PhoneHandoff.tsx", import.meta.url), "utf8");
  // The phone sends the key for the draft target, then the step refreshes.
  assert.match(setup, /onSaved=\{savedTargetKey => \{\s*setHandoffSavedKey\(savedTargetKey\);\s*void onRefresh\(\);\s*\/\/[^\n]*\n\s*\/\/[^\n]*\n\s*if \(!dirty && !keyOptional\) onNext\(\);\s*\}\}/);
  // A saved provider that requires a key keeps its automatic advance.
  assert.match(setup, /if \(!PRESETS\[settings\.provider\.preset\]\.keyOptional\) onNext\(\)/);
  // The success phase renders its own card and no QR code or waiting text.
  const savedStart = handoff.indexOf('if (state.phase === "saved")');
  const unavailableStart = handoff.indexOf('if (state.phase === "unavailable"');
  assert.ok(savedStart > 0 && unavailableStart > savedStart, "saved branch");
  const savedCard = handoff.slice(savedStart, unavailableStart);
  assert.match(savedCard, /t\("phoneSaved", \{ provider \}\)/);
  assert.doesNotMatch(savedCard, /QrCode|phoneWaiting|state\.url/);
  // The parent keeps the component mounted after the scan; it is not hidden by
  // the saved-key state.
  assert.doesNotMatch(setup, /\{keyEntryVisible && [^}]*handoffSavedKey/);
  // PhoneHandoff itself never advances the wizard.
  assert.match(handoff, /onSaved\(targetKey\)/);
  assert.doesNotMatch(handoff, /onNext/);
});

test("a scanned draft key lets empty-key model probes through without weakening the guard", () => {
  const setup = readFileSync(new URL("../../src/views/SetupPage.tsx", import.meta.url), "utf8");
  const settings = readFileSync(new URL("../../src/views/ProviderSettings.tsx", import.meta.url), "utf8");
  assert.match(setup, /draftKeyReady: current => \{/);
  assert.match(setup, /providerTargetKey\(target\) === handoffSavedKey/);
  assert.match(settings, /draftKeyReady\?: \(draft: ProviderSettingsState\) => boolean;/);
  assert.match(settings, /const emptyKeyNotice = \(draftKeyReady\?\.\(draft\) \?\? false\)\s*\n\s*\? null\s*\n\s*: probeKeyNotice\(draft, settings\.provider, settings\.has_api_key, info\.keyOptional\);/);
  // Settings also passes the draft option, so a phone-sent key for the draft
  // target unblocks its empty-key model probes too.
  assert.match(settings, /\} = useProviderForm\(\{\s*t, settings, onChange, onRefresh,\s*\/\/[^\n]*\n\s*\/\/[^\n]*\n\s*draftKeyReady: current => \{/);
  assert.match(settings, /providerTargetKey\(target\) === handoffSavedKey/);
  // Both model probes still stop an empty key when the draft key is not ready.
  assert.equal((settings.match(/if \(!value && emptyKeyNotice\)/g) || []).length, 2);
});

test("a dirty draft never shows the saved provider's masked key or key state", () => {
  const setup = readFileSync(new URL("../../src/views/SetupPage.tsx", import.meta.url), "utf8");
  assert.match(setup, /const savedKeyMatches = savedKeyUsable\(draft, settings\.provider, settings\.has_api_key\);/);
  assert.match(setup, /\{savedKeyMatches && \(\s*<div[^>]*>\s*\{t\("providerKeySaved", \{ masked: settings\.api_key_masked \}\)\}\s*<\/div>\s*\)\}/);
  assert.doesNotMatch(setup, /\{settings\.has_api_key && \(/);
  assert.match(setup, /savedKeyMatches \? t\("keySaved"\)/);
  assert.match(setup, /: draftKeyReady \? t\("providerKeyDraftReady"\)/);
  assert.match(setup, /: dirty \? t\("providerKeyDraftHint"\)/);
});

test("the new handoff wording exists in all three languages", () => {
  for (const key of ["phoneSaved", "providerKeyDraftHint", "providerKeyDraftReady"]) {
    for (const [name, catalog] of [["en", en], ["zhCN", zhCN], ["zhTW", zhTW]]) {
      assert.equal(typeof catalog[key], "string", `${name} ${key}`);
      assert.ok(catalog[key].trim().length > 0, `${name} ${key}`);
      assert.match(catalog[key], /\{provider\}/, `${name} ${key}`);
      assert.doesNotMatch(catalog[key], /DeepSeek|deepseek/i, `${name} ${key}`);
    }
  }
});

test("the new check and QR wording exists in all three languages", () => {
  for (const key of ["keyMalformed", "keyUnsupportedSaved", "settingsKeyQr", "keyQrDraftNote"]) {
    for (const [name, catalog] of [["en", en], ["zhCN", zhCN], ["zhTW", zhTW]]) {
      assert.equal(typeof catalog[key], "string", `${name} ${key}`);
      assert.ok(catalog[key].trim().length > 0, `${name} ${key}`);
      assert.doesNotMatch(catalog[key], /\{\w+\}/, `${name} ${key}`);
    }
  }
});
