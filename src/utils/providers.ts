import type { ProviderModel, ProviderPreset, ProviderProtocol, ProviderSettings } from "./backend";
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
    defaultModel: "deepseek-flash",
    defaultModels: [
      { id: "deepseek-flash", name: "DeepSeek-V4.1-Flash" },
      { id: "deepseek-v4-pro", name: "DeepSeek-V4-Pro" },
    ],
  },
  openai: {
    labelKey: "presetOpenai", baseUrl: "https://api.openai.com/v1", fixedBaseUrl: false,
    protocol: "openai-completions", protocols: ["openai-completions", "openai-responses"], keyOptional: false,
    defaultModel: "", defaultModels: [],
  },
  openrouter: {
    labelKey: "presetOpenrouter", baseUrl: "https://openrouter.ai/api/v1", fixedBaseUrl: false,
    protocol: "openai-completions", protocols: ["openai-completions"], keyOptional: false,
    defaultModel: "", defaultModels: [],
  },
  gemini: {
    labelKey: "presetGemini", baseUrl: "https://generativelanguage.googleapis.com/v1beta", fixedBaseUrl: false,
    protocol: "google-generative-ai", protocols: ["google-generative-ai"], keyOptional: false,
    defaultModel: "", defaultModels: [],
  },
  siliconflow: {
    labelKey: "presetSiliconflow", baseUrl: "https://api.siliconflow.cn/v1", fixedBaseUrl: false,
    protocol: "openai-completions", protocols: ["openai-completions"], keyOptional: false,
    defaultModel: "", defaultModels: [],
  },
  ollama: {
    labelKey: "presetOllama", baseUrl: "http://127.0.0.1:11434/v1", fixedBaseUrl: false,
    protocol: "openai-completions", protocols: ["openai-completions"], keyOptional: true,
    defaultModel: "", defaultModels: [],
  },
  custom: {
    labelKey: "presetCustom", baseUrl: "", fixedBaseUrl: false,
    protocol: "openai-completions", protocols: PROTOCOL_ORDER, keyOptional: true,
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
