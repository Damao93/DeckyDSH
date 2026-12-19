import { callable } from "@decky/api";

/** Mirrors Plugin.get_status() in main.py. */
export interface RuntimeStatus {
  dsh: string;
  platform: string;
  supported: boolean;
  reason: "unsupported_cpu" | "old_glibc" | null;
  glibc: string | null;
  required_glibc: string;
  download_size: number | null;
  installed: boolean;
  has_api_key: boolean;
  voice_supported: boolean;
  voice_installed: boolean;
  voice_download_size: number | null;
  plugin_version: string;
}

export type InstallPhase = "idle" | "downloading" | "verifying" | "unpacking" | "testing" | "done" | "cancelled" | "error";
export type InstallError = "unsupported_cpu" | "disk_space" | "network" | "checksum" | "extract" | "smoke" | "unexpected";

/** Mirrors installer.Installer.snapshot(). */
export interface InstallState {
  phase: InstallPhase;
  done: number;
  total: number;
  error: InstallError | null;
}

export type KeyCheck = "ok" | "invalid" | "malformed" | "unsupported" | "network";
export type Permission = "workspace-write" | "danger-full-access";

/** The service presets in py_modules/providers.py PRESETS. */
export type ProviderPreset = "deepseek" | "openai" | "openrouter" | "gemini" | "siliconflow" | "ollama" | "custom";
/** The four protocol strings pi-ai accepts. DeepSeek's official route ignores it. */
export type ProviderProtocol = "openai-completions" | "openai-responses" | "anthropic-messages" | "google-generative-ai";
/** One entry of the cached model list. `name` is for display only. */
export interface ProviderModel { id: string; name?: string }
/** Mirrors the `provider` block of settings.json v2. The API key is never part of it. */
export interface ProviderSettings {
  preset: ProviderPreset;
  protocol: ProviderProtocol;
  base_url: string;
  model: string;
  models: ProviderModel[];
  /** ISO-8601 UTC time of the last successful model fetch, or null. */
  models_fetched_at: string | null;
  vision_enabled: boolean;
}

/** Mirrors settings.DEFAULTS (schema version 2). */
export interface Settings {
  schema_version: number;
  default_permission: Permission;
  workspace: string;
  risk_accepted: boolean;
  /** Show the words while still recording; off waits until X is pressed again. */
  live_voice_text: boolean;
  /** Keep a record of recent games, Steam pages, downloads and device state for the agent. */
  record_activity: boolean;
  /** Shipped skills the player turned off in Settings > Skills. */
  disabled_skills: string[];
  /** The service, protocol, base URL and model new chats start with. */
  provider: ProviderSettings;
  /** Show a toast when a reply is done while the panel is closed. */
  notify_on_reply: boolean;
}

/**
 * The provider endpoint a phone hand-off is for. A draft can start a hand-off
 * before it is saved, so the backend needs the target explicitly; it never
 * carries the key or the model.
 */
export interface ProviderKeyTarget {
  preset: ProviderPreset;
  protocol: ProviderProtocol;
  base_url: string;
}

/** What save_settings accepts. `provider` is always sent whole. */
export type SettingsChanges = Partial<Omit<Settings, "provider">> & { provider?: ProviderSettings };

/** get_settings: settings v2 plus the key facts the page may see (never the key itself). */
export interface SettingsView extends Settings {
  has_api_key: boolean;
  api_key_masked: string;
}

/** Mirrors agent_context.list_skills(): a shipped skill or one added on the device. */
export interface SkillInfo {
  id: string;
  name: string;
  description: string;
  source: "bundled" | "user";
  enabled: boolean;
}
export const skillsList = callable<[], SkillInfo[]>("skills_list");
export const skillsSetEnabled = callable<[id: string, source: string, enabled: boolean], SkillInfo[]>("skills_set_enabled");
export const skillsDelete = callable<[id: string], SkillInfo[]>("skills_delete");

export const getStatus = callable<[], RuntimeStatus>("get_status");
export const startInstall = callable<[], InstallState>("start_install");
export const cancelInstall = callable<[], void>("cancel_install");
export const getInstallState = callable<[], InstallState>("get_install_state");
export const checkApiKey = callable<[key: string], KeyCheck>("check_api_key");
export const saveApiKey = callable<[key: string], boolean>("save_api_key");
/** Deletes the current provider's key line and restarts the chat runtime. */
export const clearApiKey = callable<[], boolean>("clear_api_key");

/** The phone hand-off: a page on the local network that takes the key from a phone. */
export interface KeyHandoffState {
  phase: "off" | "waiting" | "saved" | "unavailable";
  url: string | null;
}
export const keyHandoffStart = callable<[language: string, provider: string, target: ProviderKeyTarget], KeyHandoffState>("key_handoff_start");
export const keyHandoffState = callable<[], KeyHandoffState>("key_handoff_state");
export const keyHandoffStop = callable<[target?: ProviderKeyTarget], void>("key_handoff_stop");
export const getSettings = callable<[], SettingsView>("get_settings");
/** The installed test build whose notice is still to be shown, or "" (also for a release). */
export const testNotice = callable<[], string>("test_notice");
export const acknowledgeTestNotice = callable<[], void>("acknowledge_test_notice");
export const saveSettings = callable<[changes: SettingsChanges], Settings>("save_settings");

/** How a model list fetch or a connection test ended. */
export type FetchStatus = "ok" | "invalid" | "unsupported" | "network" | "empty";
export interface FetchModelsResult {
  status: FetchStatus;
  /** The fetched list; empty unless status is "ok". */
  models: ProviderModel[];
  /** A message safe to show; never contains the key. */
  message: string;
}
/** An empty `key` means the key already saved for the current provider. */
export const fetchModels = callable<[protocol: ProviderProtocol, base_url: string, key?: string], FetchModelsResult>("fetch_models");
export interface TestConnectionResult {
  status: FetchStatus;
  /** A message safe to show; never contains the key. */
  message: string;
  model_count?: number;
}
/** An empty `key` means the key already saved for the current provider. */
export const testConnection = callable<[protocol: ProviderProtocol, base_url: string, key?: string, model?: string], TestConnectionResult>("test_connection");

/** Chat RPCs answer `{ok, value}` or a refusal the frontend translates. */
export type ChatResult<T> = { ok: true; value: T } | { ok: false; error: string; detail: string };

export interface ChatMeta {
  id: string;
  title: string;
  cwd: string;
  created: number;
  updated: number;
  busy?: boolean;
  starred?: boolean;
  archived?: boolean;
  preset?: Permission;
  model?: string;
}

/** One entry of a chat transcript; mirrors the items in py_modules/chat.py. */
export type ChatItem =
  | { kind: "user"; text: string; files?: string[] }
  | { kind: "assistant" | "thought"; id: string | null; text: string }
  | { kind: "tool"; id: string; title: string; input: string; status: string; output: string; background?: boolean }
  | { kind: "permission"; request: string; tool: string | null; state: "pending" | "allowed" | "rejected" | "cancelled" }
  | { kind: "notice"; code: string; text: string };

export type ChatSnapshot =
  | { version: number; unchanged: true }
  // With `from`, `items` holds only the items from that index on; the ones before it
  // are unchanged since the version the poll sent.
  | { version: number; unchanged?: false; busy: boolean; title: string; items: ChatItem[]; from?: number; usage: { used: number; size: number } | null; model: string; preset: Permission; starred: boolean };

export const chatList = callable<[], ChatResult<ChatMeta[]>>("chat_list");
export const chatNew = callable<[], ChatResult<ChatMeta>>("chat_new");
export const chatSnapshot = callable<[sessionId: string, version: number], ChatResult<ChatSnapshot>>("chat_snapshot");
/** Starts dsh and loads the chat in the background, so the first send has nothing to wait for. */
export const chatPrepare = callable<[sessionId: string], ChatResult<null>>("chat_prepare");
export const chatSend = callable<[sessionId: string, text: string, files: string[]], ChatResult<{ version: number }>>("chat_send");
export const chatUpdate = callable<[sessionId: string, changes: { title?: string; starred?: boolean; archived?: boolean }], ChatResult<ChatMeta>>("chat_update");
export const chatDelete = callable<[sessionId: string], ChatResult<null>>("chat_delete");
/** The panel closed: stops dsh now, or after the running turn, to free its memory. */
export const chatRelease = callable<[], ChatResult<null>>("chat_release");
export const chatCancel = callable<[sessionId: string], ChatResult<null>>("chat_cancel");
export const chatAnswer = callable<[sessionId: string, requestId: string, allow: boolean], ChatResult<null>>("chat_answer");

/** Mirrors main.Plugin.voice_status(). */
export interface VoiceStatus {
  supported: boolean;
  installed: boolean;
  download_size: number | null;
  recording: boolean;
}

/** Longest recording; the backend stops the recorder itself at the same limit (voice.MAX_SECONDS). */
export const VOICE_MAX_SECONDS = 120;
export const voiceStatus = callable<[], VoiceStatus>("voice_status");
export const voiceInstallStart = callable<[], InstallState>("voice_install_start");
export const voiceInstallCancel = callable<[], void>("voice_install_cancel");
export const voiceInstallState = callable<[], InstallState>("voice_install_state");
/** Voice RPCs answer like the chat ones; `error` is a VoiceError code. */
/** `language` is a SenseVoice language code ("zh", "en", "auto"...): what the player is expected to speak. */
export const voiceStart = callable<[language: string], ChatResult<null>>("voice_start");
/** Ends the recording and resolves to what was said ("" for silence). */
export const voiceStop = callable<[], ChatResult<string>>("voice_stop");
/** What has been said so far, while still recording ("" before any speech). */
export const voicePreview = callable<[], ChatResult<string>>("voice_preview");
export const voiceCancel = callable<[], void>("voice_cancel");
/** Loudness of the last 2.4 s while recording, oldest first, each 0..1. */
export const voiceLevels = callable<[], number[]>("voice_levels");

export interface LogLine { time: string; level: string; message: string }
/** The newest log entries, oldest first. */
export const getLog = callable<[limit?: number], LogLine[]>("get_log");
export const clearLog = callable<[], void>("clear_log");
/** Where the export folder picker opens: ~/Downloads, or home without it. */
export const getLogExportDirectory = callable<[], string>("get_log_export_directory");
/** Writes the whole log into `directory` and resolves to the file, with ~ for home. */
export const exportLog = callable<[directory: string], string>("export_log");
