import { Dropdown, Focusable, TextField, ToggleField } from "@decky/ui";
import { useEffect, useState, type CSSProperties, type Dispatch, type SetStateAction } from "react";
import {
  clearApiKey,
  fetchModels as fetchModelsRpc,
  saveApiKey,
  testConnection as testConnectionRpc,
  type KeyCheck,
  type ProviderPreset,
  type ProviderProtocol,
  type ProviderSettings as ProviderSettingsState,
  type Settings,
  type SettingsChanges,
  type SettingsView,
} from "../utils/backend";
import { useT } from "../utils/i18n";
import {
  PRESET_ORDER, PRESETS, providerDefaults, providerKeyEntryVisible, providerKeyTarget, protocolLabelKey, type PresetInfo,
} from "../utils/providers";
import {
  formatFetchedAt, keyCheckOutcome, probeKeyNotice, providerModelOptions, providerTargetKey, sameKeyEndpoint,
  sameProvider, savedKeyUsable, statusText, type KeyCheckOutcome,
} from "../utils/providerForm";
import { colors } from "../utils/theme";
import { Button, SectionTitle } from "./shell";
import PhoneHandoff from "./PhoneHandoff";

type T = ReturnType<typeof useT>;
export type ProviderNotice = { tone: "ok" | "error" | "info"; text: string; scope: "provider" | "key" };
type Busy = "key" | "clear" | "fetch" | "test" | null;

// bIsPassword alone leaves the key readable on screen; the input type hides it.
const PASSWORD = { type: "password" } as object;

const cardStyle: CSSProperties = {
  background: colors.card, border: "1px solid rgba(124,196,255,.25)", borderRadius: 4,
  padding: "12px 14px", display: "flex", flexDirection: "column", gap: 12,
};
const stackStyle: CSSProperties = { display: "flex", flexDirection: "column", gap: 12, minWidth: 0 };
const fieldStyle: CSSProperties = { minWidth: 0, display: "flex", flexDirection: "column", gap: 6 };
const fieldLabel: CSSProperties = { fontSize: 13, color: colors.muted };
const gridStyle: CSSProperties = {
  display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(min(220px, 100%), 1fr))", gap: 12,
};
const buttonRow: CSSProperties = { display: "flex", flexWrap: "wrap", gap: 8, alignItems: "center" };
const hintStyle: CSSProperties = { fontSize: 12, color: colors.muted, overflowWrap: "anywhere" };

function cloneProvider(provider: ProviderSettingsState): ProviderSettingsState {
  return { ...provider, models: provider.models.map(model => ({ ...model })) };
}

function errorText(error: unknown): string {
  if (error instanceof Error) return error.message;
  if (typeof error === "string") return error;
  if (error && typeof error === "object" && "message" in error) {
    const message = (error as { message?: unknown }).message;
    if (typeof message === "string") return message;
  }
  return String(error ?? "");
}

export interface ProviderFormOptions {
  t: T;
  settings: SettingsView;
  onChange: (changes: SettingsChanges) => Promise<Settings | void>;
  onRefresh: () => Promise<void>;
  /** The first-run wizard verifies the key before saving it; settings only saves. */
  verifyKey?: (value: string) => Promise<KeyCheck>;
  /** Called after a verified key was saved and the check allows advancing. */
  onKeySaved?: () => void | Promise<void>;
  /** Whether the draft's hand-off target already has a key ready. */
  draftKeyReady?: (draft: ProviderSettingsState) => boolean;
}

export interface ProviderFormState {
  draft: ProviderSettingsState;
  setDraft: Dispatch<SetStateAction<ProviderSettingsState>>;
  key: string;
  setKey: Dispatch<SetStateAction<string>>;
  notice: ProviderNotice | null;
  busy: Busy;
  saving: boolean;
  working: boolean;
  info: PresetInfo;
  savedPreset: boolean;
  emptyKeyNotice: "providerKeyEmpty" | "providerKeyOtherProvider" | null;
  dirty: boolean;
  keyDescription: string;
  modelOptions: { data: string; label: string }[];
  choosePreset: (preset: ProviderPreset) => void;
  chooseProtocol: (protocol: ProviderProtocol) => void;
  saveProvider: () => Promise<void>;
  saveKey: () => Promise<void>;
  clearKey: () => Promise<void>;
  fetchModelList: () => Promise<void>;
  testConnection: () => Promise<void>;
  clearKeyNotice: () => void;
}

/**
 * The provider form logic shared by Settings and the first-run wizard. The
 * provider block stays a local draft until it is saved; the key is saved
 * separately, because the backend stores it per provider. The wizard passes
 * verifyKey/onKeySaved so its key is checked before saving and the step can
 * advance; Settings keeps its save-without-check behavior, but both pages can
 * hand a key over from a phone for the draft endpoint.
 */
export function useProviderForm({
  t, settings, onChange, onRefresh, verifyKey, onKeySaved, draftKeyReady,
}: ProviderFormOptions): ProviderFormState {
  const [draft, setDraft] = useState<ProviderSettingsState>(() => cloneProvider(settings.provider));
  const [key, setKey] = useState("");
  const [notice, setNotice] = useState<ProviderNotice | null>(null);
  const [busy, setBusy] = useState<Busy>(null);
  const [saving, setSaving] = useState(false);

  const info = PRESETS[draft.preset];
  const working = busy !== null || saving;
  // get_settings only describes the key of the saved provider, so the key
  // controls stay on that provider until the switch itself is saved.
  const savedPreset = draft.preset === settings.provider.preset;
  // An empty key may only reuse the saved one for the saved endpoint.
  const emptyKeyNotice = (draftKeyReady?.(draft) ?? false)
    ? null
    : probeKeyNotice(draft, settings.provider, settings.has_api_key, info.keyOptional);
  const dirty = !sameProvider(draft, settings.provider);
  const keyDescription = info.keyOptional ? `${t("providerKeyHint")} ${t("providerKeyOptional")}.` : t("providerKeyHint");

  const modelOptions = providerModelOptions(draft.models, draft.model);

  const choosePreset = (preset: ProviderPreset) => {
    if (preset === draft.preset) return;
    setDraft(providerDefaults(preset, draft.vision_enabled));
    setKey("");
    setNotice(null);
  };

  const chooseProtocol = (protocol: ProviderProtocol) => {
    if (protocol === draft.protocol) return;
    setDraft(prev => ({ ...prev, protocol }));
    setNotice(null);
  };

  const saveProvider = async () => {
    if (working) return;
    const baseUrl = draft.base_url.trim();
    if (!baseUrl) { setNotice({ tone: "error", scope: "provider", text: t("providerBaseUrlRequired") }); return; }
    const model = draft.model.trim();
    if (!model) { setNotice({ tone: "error", scope: "provider", text: t("providerModelRequired") }); return; }
    const next: ProviderSettingsState = { ...draft, base_url: baseUrl, model };
    if (sameProvider(next, settings.provider)) {
      setNotice({ tone: "ok", scope: "provider", text: t("providerSavedOk") });
      return;
    }
    setSaving(true);
    setNotice(null);
    try {
      const saved = await onChange({ provider: next });
      // The backend normalizes the URL and may clean up the cached list; take
      // its version rather than leaving the draft out of sync.
      if (saved) setDraft(cloneProvider(saved.provider));
      setNotice({ tone: "ok", scope: "provider", text: t("providerSavedOk") });
    } catch (error) {
      setNotice({ tone: "error", scope: "provider", text: t("providerSaveFailed", { detail: errorText(error) }) });
    } finally {
      setSaving(false);
    }
  };

  const saveKey = async () => {
    if (working) return;
    if (!savedPreset) { setNotice({ tone: "error", scope: "key", text: t("providerKeySaveProviderFirst") }); return; }
    const value = key.trim();
    if (!value) { setNotice({ tone: "error", scope: "key", text: t("providerKeyEmpty") }); return; }
    setBusy("key");
    setNotice(verifyKey ? { tone: "info", scope: "key", text: t("keyChecking") } : null);
    try {
      let outcome: KeyCheckOutcome | null = null;
      if (verifyKey) {
        let check: KeyCheck;
        try {
          check = await verifyKey(value);
        } catch {
          check = "network";
        }
        outcome = keyCheckOutcome(check);
        if (!outcome.save) {
          setNotice({ tone: "error", scope: "key", text: t(outcome.messageKey ?? "keyNetwork") });
          return;
        }
      }
      const ok = await saveApiKey(value);
      if (!ok) { setNotice({ tone: "error", scope: "key", text: t("providerKeyFailed", { detail: "" }) }); return; }
      setKey("");
      await onRefresh();
      setNotice({
        tone: "ok", scope: "key",
        text: outcome?.messageKey ? t(outcome.messageKey) : t("providerKeySavedOk"),
      });
      if (verifyKey && outcome?.advance) await onKeySaved?.();
    } catch (error) {
      setNotice({ tone: "error", scope: "key", text: t("providerKeyFailed", { detail: errorText(error) }) });
    } finally {
      setBusy(null);
    }
  };

  const clearKey = async () => {
    if (working) return;
    if (!savedPreset) { setNotice({ tone: "error", scope: "key", text: t("providerKeySaveProviderFirst") }); return; }
    setBusy("clear");
    setNotice(null);
    try {
      const ok = await clearApiKey();
      if (!ok) { setNotice({ tone: "error", scope: "key", text: t("providerKeyFailed", { detail: "" }) }); return; }
      setKey("");
      await onRefresh();
      setNotice({ tone: "ok", scope: "key", text: t("providerKeyCleared") });
    } catch (error) {
      setNotice({ tone: "error", scope: "key", text: t("providerKeyFailed", { detail: errorText(error) }) });
    } finally {
      setBusy(null);
    }
  };

  const fetchModelList = async () => {
    if (working) return;
    const baseUrl = draft.base_url.trim();
    if (!baseUrl) { setNotice({ tone: "error", scope: "provider", text: t("providerBaseUrlRequired") }); return; }
    const value = key.trim();
    if (!value && emptyKeyNotice) { setNotice({ tone: "error", scope: "provider", text: t(emptyKeyNotice) }); return; }
    setBusy("fetch");
    setNotice(null);
    try {
      const result = await fetchModelsRpc(draft.protocol, baseUrl, value);
      if (result.status !== "ok") {
        setNotice({ tone: "error", scope: "provider", text: result.message || statusText(t, result.status) });
        return;
      }
      const models = result.models;
      setDraft(prev => ({
        ...prev,
        models,
        models_fetched_at: new Date().toISOString(),
        model: prev.model.trim() ? prev.model : (models[0]?.id ?? ""),
      }));
      setNotice({ tone: "ok", scope: "provider", text: result.message || t("providerModelsCount", { count: String(models.length) }) });
    } catch (error) {
      setNotice({ tone: "error", scope: "provider", text: t("providerRequestFailed", { detail: errorText(error) }) });
    } finally {
      setBusy(null);
    }
  };

  const testConnection = async () => {
    if (working) return;
    const baseUrl = draft.base_url.trim();
    if (!baseUrl) { setNotice({ tone: "error", scope: "provider", text: t("providerBaseUrlRequired") }); return; }
    const value = key.trim();
    if (!value && emptyKeyNotice) { setNotice({ tone: "error", scope: "provider", text: t(emptyKeyNotice) }); return; }
    setBusy("test");
    setNotice(null);
    try {
      const result = await testConnectionRpc(draft.protocol, baseUrl, value, draft.model.trim());
      const fallback = result.status === "ok"
        ? (typeof result.model_count === "number"
          ? t("providerTestOkCount", { count: String(result.model_count) })
          : t("providerTestOk"))
        : statusText(t, result.status);
      setNotice({ tone: result.status === "ok" ? "ok" : "error", scope: "provider", text: result.message || fallback });
    } catch (error) {
      setNotice({ tone: "error", scope: "provider", text: t("providerRequestFailed", { detail: errorText(error) }) });
    } finally {
      setBusy(null);
    }
  };

  const clearKeyNotice = () => setNotice(prev => (prev?.scope === "key" ? null : prev));

  return {
    draft, setDraft, key, setKey, notice, busy, saving, working, info, savedPreset,
    emptyKeyNotice, dirty, keyDescription, modelOptions, choosePreset, chooseProtocol,
    saveProvider, saveKey, clearKey, fetchModelList, testConnection, clearKeyNotice,
  };
}

/**
 * Settings > Service provider: preset, protocol, base URL, key, model list and
 * the vision switch. The provider block is edited as a local draft and saved
 * with one call, because saving it restarts the chat runtime and because a
 * fresh preset has no model until the list is fetched. The key itself is
 * saved separately and is never held outside this component's input state.
 */
export function ProviderSettings({ t, settings, onChange, onRefresh }: {
  t: T;
  settings: SettingsView;
  onChange: (changes: SettingsChanges) => Promise<Settings | void>;
  onRefresh: () => Promise<void>;
}) {
  const [handoffSavedKey, setHandoffSavedKey] = useState<string | null>(null);
  const {
    draft, setDraft, key, setKey, notice, busy, saving, working, info, savedPreset, dirty,
    keyDescription, modelOptions, choosePreset, chooseProtocol, saveProvider, saveKey, clearKey,
    fetchModelList, testConnection,
  } = useProviderForm({
    t, settings, onChange, onRefresh,
    // A phone hand-off may run before the provider is saved. Once the phone
    // sent the key for the draft target, empty-key model probes may use it.
    draftKeyReady: current => {
      const target = providerKeyTarget(current, true);
      return target !== null && providerTargetKey(target) === handoffSavedKey;
    },
  });

  const keyTarget = providerKeyTarget(draft, true);
  const targetKey = keyTarget ? providerTargetKey(keyTarget) : "";
  const keyEntryVisible = providerKeyEntryVisible(draft, true);
  const draftProviderName = t(PRESETS[draft.preset].labelKey);
  const savedKeyMatches = savedKeyUsable(draft, settings.provider, settings.has_api_key);
  const keyDraftNote = keyEntryVisible && keyTarget !== null && !sameKeyEndpoint(draft, settings.provider);
  // A changed endpoint invalidates the phone-sent key mark for the old target.
  useEffect(() => { setHandoffSavedKey(null); }, [targetKey]);

  return (
    <Focusable flow-children="column" style={stackStyle}>
      <SectionTitle first>{t("sectionProvider")}</SectionTitle>
      <div style={cardStyle}>
        <Focusable flow-children="column" style={stackStyle}>
          <div style={gridStyle}>
            <div style={fieldStyle}>
              <div style={fieldLabel}>{t("providerPreset")}</div>
              <Dropdown
                menuLabel={t("providerPreset")}
                rgOptions={PRESET_ORDER.map(preset => ({ data: preset, label: t(PRESETS[preset].labelKey) }))}
                selectedOption={draft.preset}
                onChange={option => choosePreset(option.data as ProviderPreset)}
              />
            </div>
            <div style={fieldStyle}>
              <div style={fieldLabel}>{t("providerProtocol")}</div>
              <Dropdown
                menuLabel={t("providerProtocol")}
                rgOptions={info.protocols.map(protocol => ({ data: protocol, label: t(protocolLabelKey(protocol)) }))}
                selectedOption={draft.protocol}
                disabled={info.protocols.length <= 1}
                onChange={option => chooseProtocol(option.data as ProviderProtocol)}
              />
            </div>
          </div>

          <TextField
            label={t("providerBaseUrl")}
            value={draft.base_url}
            disabled={info.fixedBaseUrl}
            spellCheck={false}
            description={info.fixedBaseUrl ? t("providerBaseUrlFixed") : undefined}
            onChange={event => setDraft(prev => ({ ...prev, base_url: event.target.value }))}
          />

          <div style={fieldStyle}>
            {keyEntryVisible && keyTarget && (
              <>
                <div style={fieldLabel}>{t("settingsKeyQr")}</div>
                <PhoneHandoff
                  key={targetKey}
                  t={t}
                  provider={draftProviderName}
                  target={keyTarget}
                  targetKey={targetKey}
                  onSaved={savedTargetKey => {
                    setHandoffSavedKey(savedTargetKey);
                    void onRefresh();
                  }}
                />
              </>
            )}
            {keyDraftNote && <div style={hintStyle}>{t("keyQrDraftNote")}</div>}
            <TextField
              label={t("providerApiKey")}
              value={key}
              bIsPassword
              {...PASSWORD}
              spellCheck={false}
              placeholder={t("providerKeyPlaceholder")}
              description={keyDescription}
              onChange={event => setKey(event.target.value)}
            />
            <div style={hintStyle}>
              {savedKeyMatches
                ? t("providerKeySaved", { masked: settings.api_key_masked })
                : !savedPreset
                  ? t("providerKeySaveProviderFirst")
                  : settings.has_api_key
                    ? t("providerKeyOtherProvider")
                    : t("providerKeyNone")}
            </div>
            <Focusable flow-children="row" style={buttonRow}>
              <Button onClick={() => { void saveKey(); }} disabled={working || !key.trim() || !savedPreset}>
                {busy === "key" ? t("providerKeySaving") : t("providerKeySave")}
              </Button>
              <Button onClick={() => { void clearKey(); }} disabled={working || !savedPreset || !settings.has_api_key}>
                {busy === "clear" ? t("providerKeySaving") : t("providerKeyClear")}
              </Button>
            </Focusable>
          </div>

          <div style={fieldStyle}>
            <div style={fieldLabel}>{t("providerModel")}</div>
            <Focusable flow-children="row" style={buttonRow}>
              <Button onClick={() => { void fetchModelList(); }} disabled={working}>
                {busy === "fetch" ? t("providerFetching") : t("providerFetchModels")}
              </Button>
              <span style={hintStyle}>
                {draft.models.length > 0
                  ? t("providerModelsCount", { count: String(draft.models.length) })
                  : t("providerModelsEmpty")}
              </span>
            </Focusable>
            {draft.models.length > 0 && (
              <Dropdown
                menuLabel={t("providerModel")}
                rgOptions={modelOptions}
                selectedOption={draft.model}
                onChange={option => setDraft(prev => ({ ...prev, model: String(option.data) }))}
              />
            )}
            <TextField
              label={t("providerModelManual")}
              value={draft.model}
              spellCheck={false}
              onChange={event => setDraft(prev => ({ ...prev, model: event.target.value }))}
            />
            {draft.models_fetched_at && (
              <div style={hintStyle}>{t("providerFetchedAt", { time: formatFetchedAt(draft.models_fetched_at) })}</div>
            )}
            <Focusable flow-children="row" style={buttonRow}>
              <Button onClick={() => { void testConnection(); }} disabled={working}>
                {busy === "test" ? t("providerTesting") : t("providerTestConnection")}
              </Button>
            </Focusable>
          </div>

          <div style={fieldStyle}>
            <ToggleField
              label={t("providerVision")}
              description={t("providerVisionDesc")}
              checked={draft.vision_enabled}
              bottomSeparator="none"
              onChange={checked => setDraft(prev => ({ ...prev, vision_enabled: checked }))}
            />
            {draft.preset === "deepseek" && !draft.vision_enabled && (
              <div style={hintStyle}>{t("providerVisionDeepseekNote")}</div>
            )}
          </div>

          <Focusable flow-children="row" style={buttonRow}>
            <Button selected={dirty} onClick={() => { void saveProvider(); }} disabled={working}>
              {saving ? t("providerKeySaving") : t("providerSave")}
            </Button>
            {dirty && <span style={hintStyle}>{t("providerUnsaved")}</span>}
          </Focusable>

          {notice && (
            <div role="status" style={{ ...hintStyle, fontSize: 13, color: notice.tone === "ok" ? colors.success : notice.tone === "error" ? colors.danger : colors.muted }}>
              {notice.text}
            </div>
          )}
        </Focusable>
      </div>
    </Focusable>
  );
}
