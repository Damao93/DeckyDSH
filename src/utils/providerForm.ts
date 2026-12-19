import type { FetchStatus, ProviderModel, ProviderSettings } from "./backend";
import type { Translations } from "./locales";

type Translate = (key: keyof Translations, values?: Record<string, string>) => string;

/** Whether two provider blocks would save to the same settings. */
export function sameProvider(a: ProviderSettings, b: ProviderSettings): boolean {
  return a.preset === b.preset
    && a.protocol === b.protocol
    && a.base_url === b.base_url
    && a.model === b.model
    && a.vision_enabled === b.vision_enabled
    && a.models_fetched_at === b.models_fetched_at
    && a.models.length === b.models.length
    && a.models.every((model, index) => model.id === b.models[index].id && model.name === b.models[index].name);
}

/** Dropdown options for the cached models, with the typed id first when it is not in the list. */
export function providerModelOptions(models: ProviderModel[], model: string): { data: string; label: string }[] {
  const options = models.map(entry => ({
    data: entry.id,
    label: entry.name ? `${entry.name} (${entry.id})` : entry.id,
  }));
  const typed = model.trim();
  if (typed && !options.some(option => option.data === typed)) {
    options.unshift({ data: typed, label: typed });
  }
  return options;
}

/** "2026-01-02T03:04:05.000Z" → "2026-01-02 03:04:05.000 UTC". */
export function formatFetchedAt(iso: string): string {
  return iso.replace("T", " ").replace("Z", " UTC");
}

/** A safe, translated fallback for a fetch/test status without a backend message. */
export function statusText(t: Translate, status: FetchStatus): string {
  if (status === "ok") return t("providerStatusOk");
  if (status === "invalid") return t("providerStatusInvalid");
  if (status === "unsupported") return t("providerStatusUnsupported");
  if (status === "network") return t("providerStatusNetwork");
  return t("providerStatusEmpty");
}

/**
 * Whether an empty key may stand for the saved one. Only the endpoint that was
 * saved with that key qualifies: an edited base URL or protocol must not send
 * the stored key to a different host.
 */
export function savedKeyUsable(draft: ProviderSettings, saved: ProviderSettings, hasApiKey: boolean): boolean {
  return hasApiKey
    && draft.preset === saved.preset
    && draft.protocol === saved.protocol
    && draft.base_url.trim().replace(/\/+$/, "") === saved.base_url.replace(/\/+$/, "");
}

/**
 * What the page must say before probing with an empty key, or null when the
 * probe may go out without one. The backend reads an empty key as "use the
 * saved one", so an optional key may only stay empty when no saved key exists
 * or when the endpoint is the one that key was saved for.
 */
export function probeKeyNotice(
  draft: ProviderSettings,
  saved: ProviderSettings,
  hasApiKey: boolean,
  keyOptional: boolean,
): "providerKeyEmpty" | "providerKeyOtherProvider" | null {
  if (savedKeyUsable(draft, saved, hasApiKey)) return null;
  if (keyOptional && !hasApiKey) return null;
  return hasApiKey ? "providerKeyOtherProvider" : "providerKeyEmpty";
}

/**
 * Identity of the saved provider for remounting the phone handoff. Changing
 * the preset, protocol, base URL or model must stop the old handoff and start
 * one that checks and saves against the newly saved provider.
 */
export function providerHandoffKey(provider: ProviderSettings): string {
  return [provider.preset, provider.protocol, provider.base_url, provider.model].join("|");
}
