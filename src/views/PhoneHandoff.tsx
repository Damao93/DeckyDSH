import { useEffect, useState, type CSSProperties } from "react";
import {
  keyHandoffStart,
  keyHandoffState,
  keyHandoffStop,
  type KeyHandoffState,
  type ProviderKeyTarget,
} from "../utils/backend";
import { getLanguage, useT } from "../utils/i18n";
import { colors, mono } from "../utils/theme";
import { CheckIcon, PhoneIcon } from "./icons";
import QrCode from "./QrCode";

type T = ReturnType<typeof useT>;

const HANDOFF_POLL_MS = 1000;

/**
 * A QR code a phone on the same network scans to send the key here, so nobody
 * types it on the handheld. It carries only the draft endpoint, never a key.
 */
export default function PhoneHandoff({ t, provider, target, targetKey, onSaved }: {
  t: T;
  provider: string;
  target: ProviderKeyTarget;
  targetKey: string;
  onSaved: (targetKey: string) => void;
}) {
  const [state, setState] = useState<KeyHandoffState | null>(null);

  useEffect(() => {
    let live = true;
    void keyHandoffStart(getLanguage(), provider, target).then(next => { if (live) setState(next); });
    return () => { live = false; void keyHandoffStop(target); };
  }, [targetKey]);
  const waiting = state?.phase === "waiting";
  useEffect(() => {
    if (!waiting) return;
    const timer = setInterval(() => { void keyHandoffState().then(setState); }, HANDOFF_POLL_MS);
    return () => clearInterval(timer);
  }, [waiting]);
  useEffect(() => { if (state?.phase === "saved") onSaved(targetKey); }, [state?.phase]);

  const card: CSSProperties = {
    width: "100%", maxWidth: 900, minWidth: 0, boxSizing: "border-box", background: colors.card,
    border: "1px solid rgba(124,196,255,.25)", borderRadius: 4, padding: "16px 18px",
    display: "flex", flexWrap: "wrap", alignItems: "center", gap: 20,
  };
  if (!state) return <div style={card}>{t("checking")}</div>;
  if (state.phase === "saved")
    return <div style={{ ...card, color: colors.success }}>
      <CheckIcon size={22} />
      <div style={{ flex: 1, minWidth: 0, fontSize: 16, color: colors.text }}>
        {t("phoneSaved", { provider })}
      </div>
    </div>;
  if (state.phase === "unavailable" || state.phase === "off" || !state.url)
    return <div style={{ ...card, color: colors.muted }}><PhoneIcon size={22} />{t("phoneUnavailable")}</div>;
  return <div style={card}>
    <QrCode text={state.url} label={t("phoneQr")} size={150} />
    <div style={{ flex: 1, minWidth: 0, display: "flex", flexDirection: "column", gap: 8 }}>
      <div style={{ display: "flex", alignItems: "center", gap: 10, fontSize: 18, fontWeight: 700 }}>
        <PhoneIcon size={20} color={colors.accentText} />{t("phoneTitle", { provider })}
      </div>
      <div style={{ color: colors.muted, fontSize: 14 }}>{t("phoneBody")}</div>
      <div style={{ ...mono, fontSize: 13, color: colors.soft, overflowWrap: "anywhere" }}>{state.url}</div>
      <div style={{ fontSize: 14, color: colors.accentText }}>{t("phoneWaiting")}</div>
    </div>
  </div>;
}
