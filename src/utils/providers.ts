import type { ProviderKeyTarget, ProviderModel, ProviderPreset, ProviderProtocol, ProviderSettings } from "./backend";
import type { Translations } from "./locales";

/**
 * What the settings page knows about each preset before it talks to the backend.
 * The backend's py_modules/providers.py is the authority for routes, key
 * variables and validation; this table only drives the controls and defaults.
 */
export interface PresetInfo {
  labelKey: keyof Translations;
  /** The default base URL; empty when the player has to type one. */
  baseUrl: string;
  /** Whether the base URL is fixed (DeepSeek's official route). */
  fixedBaseUrl: boolean;
  protocol: ProviderProtocol;
  /** The protocols the page offers; a single entry disables the dropdown. */
  protocols: ProviderProtocol[];
  /** Whether an empty key makes sense (Ollama, or a custom relay). */
  keyOptional: boolean;
  /** Whether the player may add a key even though the preset can run without one. */
  keyConfigurable: boolean;
  defaultModel: string;
  defaultModels: ProviderModel[];
}

export const PROTOCOL_ORDER: ProviderProtocol[] = [
  "openai-completions", "openai-responses", "anthropic-messages", "google-generative-ai",
];

export const PRESET_ORDER: ProviderPreset[] = [
  "deepseek", "openai", "openrouter", "gemini", "siliconflow", "ollama", "custom",
];

export const PRESETS: Record<ProviderPreset, PresetInfo> = {
  deepseek: {
    labelKey: "presetDeepseek", baseUrl: "https://api.deepseek.com", fixedBaseUrl: true,
    protocol: "openai-completions", protocols: ["openai-completions"], keyOptional: false,
    keyConfigurable: true,
    defaultModel: "deepseek-flash",
    defaultModels: [
      { id: "deepseek-flash", name: "DeepSeek-V4.1-Flash" },
      { id: "deepseek-v4-pro", name: "DeepSeek-V4-Pro" },
    ],
  },
  openai: {
    labelKey: "presetOpenai", baseUrl: "https://api.openai.com/v1", fixedBaseUrl: false,
    protocol: "openai-completions", protocols: ["openai-completions", "openai-responses"], keyOptional: false,
    keyConfigurable: true,
    defaultModel: "", defaultModels: [],
  },
  openrouter: {
    labelKey: "presetOpenrouter", baseUrl: "https://openrouter.ai/api/v1", fixedBaseUrl: false,
    protocol: "openai-completions", protocols: ["openai-completions"], keyOptional: false,
    keyConfigurable: true,
    defaultModel: "", defaultModels: [],
  },
  gemini: {
    labelKey: "presetGemini", baseUrl: "https://generativelanguage.googleapis.com/v1beta", fixedBaseUrl: false,
    protocol: "google-generative-ai", protocols: ["google-generative-ai"], keyOptional: false,
    keyConfigurable: true,
    defaultModel: "", defaultModels: [],
  },
  siliconflow: {
    labelKey: "presetSiliconflow", baseUrl: "https://api.siliconflow.cn/v1", fixedBaseUrl: false,
    protocol: "openai-completions", protocols: ["openai-completions"], keyOptional: false,
    keyConfigurable: true,
    defaultModel: "", defaultModels: [],
  },
  ollama: {
    labelKey: "presetOllama", baseUrl: "http://127.0.0.1:11434/v1", fixedBaseUrl: false,
    protocol: "openai-completions", protocols: ["openai-completions"], keyOptional: true,
    keyConfigurable: false,
    defaultModel: "", defaultModels: [],
  },
  custom: {
    labelKey: "presetCustom", baseUrl: "", fixedBaseUrl: false,
    protocol: "openai-completions", protocols: PROTOCOL_ORDER, keyOptional: true,
    keyConfigurable: true,
    defaultModel: "", defaultModels: [],
  },
};

const PROTOCOL_KEYS: Record<ProviderProtocol, keyof Translations> = {
  "openai-completions": "protocolOpenaiCompletions",
  "openai-responses": "protocolOpenaiResponses",
  "anthropic-messages": "protocolAnthropicMessages",
  "google-generative-ai": "protocolGoogleGenerativeAi",
};

export function protocolLabelKey(protocol: ProviderProtocol): keyof Translations {
  return PROTOCOL_KEYS[protocol];
}

/** The provider block a preset starts with; the vision switch is kept. */
export function providerDefaults(preset: ProviderPreset, visionEnabled: boolean): ProviderSettings {
  const info = PRESETS[preset];
  return {
    preset,
    protocol: info.protocol,
    base_url: info.baseUrl,
    model: info.defaultModel,
    models: info.defaultModels.map(model => ({ ...model })),
    models_fetched_at: null,
    vision_enabled: visionEnabled,
  };
}

/** The ids of a fetched list, in order and without repeats (matches the backend). */
export function modelIds(models: ProviderModel[]): string[] {
  return [...new Set(models.map(model => model.id))];
}

/**
 * Whether the saved provider is usable without another key: either a key is
 * stored, or the preset is a local/custom endpoint whose key is optional.
 * This must only ever be called with the saved provider, never a draft.
 */
export function providerKeyReady(provider: ProviderSettings, hasApiKey: boolean): boolean {
  return hasApiKey || PRESETS[provider.preset].keyOptional;
}

/**
 * The endpoint a phone hand-off is for, computed from the provider being
 * edited. Ollama has no key variable and never gets one; a custom relay only
 * gets one after the player expands its optional key area; an empty base URL
 * has nowhere to send a key. DeepSeek's official route always uses its fixed
 * preset URL. The target never includes the key or the model.
 */
export function providerKeyTarget(provider: ProviderSettings, expanded = false): ProviderKeyTarget | null {
  const info = PRESETS[provider.preset];
  if (!info.keyConfigurable) return null;
  if (info.keyOptional && !expanded) return null;
  const baseUrl = info.fixedBaseUrl ? info.baseUrl : provider.base_url.trim().replace(/\/+$/, "");
  if (!baseUrl) return null;
  return { preset: provider.preset, protocol: provider.protocol, base_url: baseUrl };
}

/**
 * Whether the wizard should show the key handoff for the provider being
 * edited. It follows the draft target, so changing provider or base URL does
 * not hide the QR code; saving the provider is no longer required first.
 */
export function providerKeyEntryVisible(provider: ProviderSettings, expanded = false): boolean {
  return providerKeyTarget(provider, expanded) !== null;
}

/**
 * Whether the wizard should show the manual key field for the provider being
 * edited. A keyed provider needs it before saving so "Fetch models" can work;
 * a custom relay shows it only after the player expands the optional key
 * area; Ollama never shows it.
 */
export function providerKeyInputVisible(provider: ProviderSettings, expanded = false): boolean {
  const info = PRESETS[provider.preset];
  return !info.keyOptional || (info.keyConfigurable && expanded);
}

/** The buttons the wizard's key step shows in its header. */
export interface KeyStepHeaderButtons {
  /** Primary button: go on, save an optional key, or check and save a required key. */
  primary: "next" | "save" | "check";
  /** Whether "next" is offered next to the primary save button. */
  showNext: boolean;
  /** Whether "later" is offered; only providers that need a key allow skipping it. */
  showLater: boolean;
}

/**
 * Decide the key step header from the saved provider and whether the optional
 * custom key area is expanded. Unsaved edits never change the header: a dirty
 * custom relay is still keyless, and a dirty keyed provider still needs its
 * key. The save button's disabled state is handled separately by the caller.
 */
export function keyStepHeaderButtons(provider: ProviderSettings, expanded = false): KeyStepHeaderButtons {
  const info = PRESETS[provider.preset];
  if (!info.keyOptional) return { primary: "check", showNext: false, showLater: true };
  if (info.keyConfigurable && expanded) return { primary: "save", showNext: true, showLater: false };
  return { primary: "next", showNext: false, showLater: false };
}
