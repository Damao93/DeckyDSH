"""Provider presets, Base URL rules and the acp.patch.yml the plugin starts dsh with.

This module is the backend's authority on what a provider is: the frontend mirrors the
presets in `src/utils/providers.ts`, the RPC layer in `main.py` reads and writes the
`provider` block of settings.json through here, and `chat.py` asks for the patch text.
Only the standard library is used: the patch is written as YAML text with a small,
tested scalar quoting helper instead of a YAML library.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timedelta, timezone
from urllib.parse import urlsplit, urlunsplit

import agent_context

PROTOCOLS = (
    "openai-completions",
    "openai-responses",
    "anthropic-messages",
    "google-generative-ai",
)
# The permission presets dsh ships, restated because a patch replaces the whole row.
PERMISSION_PRESETS = {
    "read-only": ("read-only", "ask"),
    "workspace-write": ("workspace-write", "ask"),
    "danger-full-access": ("danger-full-access", "never"),
}
DEEPSEEK_BASE_URL = "https://api.deepseek.com"
DEEPSEEK_ROUTE = "deepseek-official"
DEEPSEEK_DEFAULT_MODEL = "deepseek-flash"
DEEPSEEK_MODELS = (
    {"id": "deepseek-flash", "name": "DeepSeek-V4.1-Flash"},
    {"id": "deepseek-v4-pro", "name": "DeepSeek-V4-Pro"},
)
MAX_URL_LENGTH = 2048
MODEL_LIMIT = 200
MODELS_LIMIT = 500
MODEL_PATTERN = re.compile(r"^[A-Za-z0-9._:/@+~-]+$")
# A YAML plain scalar is only safe when it starts like an identifier and has no spaces,
# quotes, brackets, commas, ampersands, asterisks, exclamation marks, percent signs,
# braces, pipe, greater-than, backslash, or "#". Everything else gets double quotes.
PLAIN_SCALAR = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/-]*$")
ENDPOINT_SUFFIXES = ("/chat/completions", "/completions", "/responses", "/messages", "/models")

# One row per preset. `env_name` is the variable the plugin stores the key in and passes
# to dsh; None means the preset never takes a key. `needs_key` is what the UI and the
# validation call "required" (custom and ollama may run without one).
PRESETS = {
    "deepseek": {
        "display_name": "DeepSeek 官方",
        "route": DEEPSEEK_ROUTE,
        "protocol": "openai-completions",
        "protocols": ("openai-completions",),
        "base_url": DEEPSEEK_BASE_URL,
        "env_name": "DEEPSEEK_API_KEY",
        "needs_key": True,
        "default_model": DEEPSEEK_DEFAULT_MODEL,
        "models": DEEPSEEK_MODELS,
        "fixed_base_url": True,
    },
    "openai": {
        "display_name": "OpenAI",
        "route": "decky-openai",
        "protocol": "openai-completions",
        "protocols": ("openai-completions", "openai-responses"),
        "base_url": "https://api.openai.com/v1",
        "env_name": "OPENAI_API_KEY",
        "needs_key": True,
        "default_model": "",
        "models": (),
        "fixed_base_url": False,
    },
    "openrouter": {
        "display_name": "OpenRouter",
        "route": "decky-openrouter",
        "protocol": "openai-completions",
        "protocols": ("openai-completions",),
        "base_url": "https://openrouter.ai/api/v1",
        "env_name": "OPENROUTER_API_KEY",
        "needs_key": True,
        "default_model": "",
        "models": (),
        "fixed_base_url": False,
    },
    "gemini": {
        "display_name": "Google Gemini",
        "route": "decky-gemini",
        "protocol": "google-generative-ai",
        "protocols": ("google-generative-ai",),
        "base_url": "https://generativelanguage.googleapis.com/v1beta",
        "env_name": "GEMINI_API_KEY",
        "needs_key": True,
        "default_model": "",
        "models": (),
        "fixed_base_url": False,
    },
    "siliconflow": {
        "display_name": "硅基流动 SiliconFlow",
        "route": "decky-siliconflow",
        "protocol": "openai-completions",
        "protocols": ("openai-completions",),
        "base_url": "https://api.siliconflow.cn/v1",
        "env_name": "SILICONFLOW_API_KEY",
        "needs_key": True,
        "default_model": "",
        "models": (),
        "fixed_base_url": False,
    },
    "ollama": {
        "display_name": "本地 Ollama / llama.cpp",
        "route": "decky-ollama",
        "protocol": "openai-completions",
        "protocols": ("openai-completions",),
        "base_url": "http://127.0.0.1:11434/v1",
        "env_name": None,
        "needs_key": False,
        "default_model": "",
        "models": (),
        "fixed_base_url": False,
    },
    "custom": {
        "display_name": "自定义 OpenAI 兼容中转站",
        "route": "decky-custom",
        "protocol": "openai-completions",
        "protocols": PROTOCOLS,
        "base_url": "",
        "env_name": "DECKYDSH_CUSTOM_API_KEY",
        "needs_key": False,
        "default_model": "",
        "models": (),
        "fixed_base_url": False,
    },
}
PRESET_ORDER = ("deepseek", "openai", "openrouter", "gemini", "siliconflow", "ollama", "custom")


def _host_of(text: str) -> str:
    """The host part of a URL that has no scheme yet, without port or brackets."""
    first = text.split("/", 1)[0]
    if first.startswith("["):
        end = first.find("]")
        return first[1:end] if end > 0 else first[1:]
    return first.split(":", 1)[0]


def normalize_base_url(url: str) -> str:
    """Canonical Base URL: scheme, lower-case host, no default port, no trailing slash and
    no API endpoint suffix. Raises ValueError with a readable reason when it is unusable."""
    if not isinstance(url, str):
        raise ValueError("Base URL 必须是字符串")
    text = url.strip()
    if not text:
        raise ValueError("Base URL 不能为空")
    if len(text) > MAX_URL_LENGTH:
        raise ValueError("Base URL 不能超过 2048 个字符")
    if any(character.isspace() or ord(character) < 32 or ord(character) == 127 for character in text):
        raise ValueError("Base URL 不能包含空白或控制字符")
    if "?" in text:
        raise ValueError("Base URL 不能包含查询串（?）")
    if "#" in text:
        raise ValueError("Base URL 不能包含片段（#）")
    if "@" in text:
        raise ValueError("Base URL 不能包含用户名或密码（@）")
    if not re.match(r"^[A-Za-z][A-Za-z0-9+.-]*://", text):
        host = _host_of(text).lower()
        text = ("http://" if host in ("localhost", "127.0.0.1", "::1") else "https://") + text
    parts = urlsplit(text)
    scheme = parts.scheme.lower()
    if scheme not in ("http", "https"):
        raise ValueError("Base URL 只支持 http 或 https")
    host = parts.hostname
    if not host:
        raise ValueError("Base URL 缺少主机名")
    host = host.lower()
    try:
        port = parts.port
    except ValueError as error:
        raise ValueError("Base URL 的端口无效") from error
    if port == (80 if scheme == "http" else 443):
        port = None
    netloc = f"[{host}]" if ":" in host else host
    if port is not None:
        netloc = f"{netloc}:{port}"
    path = re.sub(r"/+", "/", parts.path)
    path = path.rstrip("/")
    for suffix in ENDPOINT_SUFFIXES:
        if path.endswith(suffix):
            path = path[: -len(suffix)]
            break
    path = path.rstrip("/")
    return urlunsplit((scheme, netloc, path, "", ""))


def _model_entries(raw) -> list:
    """Keep well-formed {id, name?} entries, de-duplicated by id in first-seen order."""
    if not isinstance(raw, list):
        return []
    entries = []
    seen = set()
    for item in raw:
        if isinstance(item, str):
            model_id, name = item.strip(), ""
        elif isinstance(item, dict):
            model_id = item.get("id")
            name = item.get("name")
            if not isinstance(model_id, str):
                continue
            model_id = model_id.strip()
            name = name.strip() if isinstance(name, str) else ""
        else:
            continue
        if not model_id or len(model_id) > MODEL_LIMIT or not MODEL_PATTERN.match(model_id):
            continue
        if model_id in seen:
            continue
        seen.add(model_id)
        entry = {"id": model_id}
        if name:
            entry["name"] = name
        entries.append(entry)
        if len(entries) >= MODELS_LIMIT:
            break
    return entries


def _utc_timestamp(value):
    """An ISO-8601 UTC timestamp, normalized to end in Z; anything else is an error."""
    if value is None:
        return None
    if not isinstance(value, str) or not value.strip():
        raise ValueError("models_fetched_at 必须是 ISO-8601 UTC 时间或 null")
    text = value.strip()
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError as error:
        raise ValueError("models_fetched_at 必须是 ISO-8601 UTC 时间或 null") from error
    if parsed.tzinfo is None or parsed.utcoffset() != timedelta(0):
        raise ValueError("models_fetched_at 必须是 ISO-8601 UTC 时间或 null")
    return parsed.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


# Public name for other backend modules; the helper stays private to this file's rules.
model_entries = _model_entries


def default_provider(preset: str = "deepseek", vision_enabled: bool = True) -> dict:
    """The provider block a fresh install (or a preset switch) starts from."""
    info = PRESETS[preset]
    return {
        "preset": preset,
        "protocol": info["protocol"],
        "base_url": info["base_url"],
        "model": info["default_model"],
        "models": [dict(model) for model in info["models"]],
        "models_fetched_at": None,
        "vision_enabled": bool(vision_enabled),
    }


def normalize_provider(raw, strict: bool = False, legacy_model: str | None = None) -> dict:
    """A complete, valid provider block.

    strict=False is for reading settings: missing or broken fields fall back to the
    preset defaults and a legacy top-level model is preserved. strict=True is for saving:
    invalid input raises ValueError with a readable reason.
    """
    if not isinstance(raw, dict):
        if strict:
            raise ValueError("provider 必须是对象")
        raw = {}
    preset = raw.get("preset")
    if not isinstance(preset, str) or preset not in PRESETS:
        if strict:
            raise ValueError("未知的服务商预设")
        preset = "deepseek"
    info = PRESETS[preset]
    if preset == "deepseek":
        protocol = "openai-completions"
    else:
        protocol = raw.get("protocol")
        if protocol is None or protocol == "":
            # A missing protocol means the preset's default; only an explicit bad
            # choice is an error when saving.
            protocol = info["protocol"]
        elif not isinstance(protocol, str) or protocol not in PROTOCOLS:
            if strict:
                raise ValueError("不支持的协议")
            protocol = info["protocol"]
        elif protocol not in info["protocols"]:
            if strict:
                raise ValueError("该服务商预设不支持所选协议")
            protocol = info["protocol"]
    if info["fixed_base_url"]:
        base = info["base_url"]
    else:
        base = raw.get("base_url", info["base_url"])
        if not isinstance(base, str):
            if strict:
                raise ValueError("Base URL 必须是字符串")
            base = info["base_url"]
    base = base.strip()
    if not base and preset == "custom":
        if strict:
            raise ValueError("自定义服务商需要填写 Base URL")
    else:
        try:
            base = normalize_base_url(base)
        except ValueError:
            if strict:
                raise
            fallback = info["base_url"]
            try:
                base = normalize_base_url(fallback) if fallback else ""
            except ValueError:
                base = ""
    model = raw.get("model")
    model = model.strip() if isinstance(model, str) else ""
    if not model:
        model = (legacy_model or "").strip() if isinstance(legacy_model, str) else ""
        if not model:
            model = info["default_model"]
    if strict and not model:
        raise ValueError("请先选择或填写模型 ID")
    if model and (len(model) > MODEL_LIMIT or not MODEL_PATTERN.match(model)):
        if strict:
            raise ValueError("模型 ID 只能包含字母、数字和 . _ : / @ + ~ -，长度不超过 200")
        model = info["default_model"]
    raw_models = raw.get("models")
    if raw_models is not None and not isinstance(raw_models, list) and strict:
        raise ValueError("models 必须是数组")
    if isinstance(raw_models, list):
        models = _model_entries(raw_models)
    else:
        models = _model_entries([dict(entry) for entry in info["models"]])
    try:
        fetched = _utc_timestamp(raw.get("models_fetched_at"))
    except ValueError:
        if strict:
            raise
        fetched = None
    vision = raw.get("vision_enabled", True)
    if not isinstance(vision, bool):
        if strict:
            raise ValueError("vision_enabled 必须是布尔值")
        vision = True
    return {
        "preset": preset,
        "protocol": protocol,
        "base_url": base,
        "model": model,
        "models": models,
        "models_fetched_at": fetched,
        "vision_enabled": vision,
    }


def key_target(raw) -> dict:
    """The provider a key hand-off is for: a draft's three fields, checked and normalized.

    The frontend sends the provider it is editing, which may not be saved yet. Only the
    three fields that choose the endpoint are accepted, so a key, model or any other
    setting can never ride along. Anything invalid raises ValueError; nothing is guessed.
    """
    if not isinstance(raw, dict):
        raise ValueError("target 必须是对象")
    if set(raw) != {"preset", "protocol", "base_url"}:
        raise ValueError("target 只能包含 preset、protocol、base_url")
    preset, protocol, base_url = raw["preset"], raw["protocol"], raw["base_url"]
    if not isinstance(preset, str) or preset not in PRESETS:
        raise ValueError("未知的服务商预设")
    info = PRESETS[preset]
    if not info["env_name"]:
        raise ValueError("该服务商不需要 API Key")
    if not isinstance(protocol, str) or protocol not in info["protocols"]:
        raise ValueError("该服务商预设不支持所选协议")
    if not isinstance(base_url, str) or not base_url.strip():
        raise ValueError("Base URL 不能为空")
    base_url = normalize_base_url(base_url)
    if info["fixed_base_url"] and base_url != normalize_base_url(info["base_url"]):
        raise ValueError("该服务商预设只能使用官方 Base URL")
    return {"preset": preset, "protocol": protocol, "base_url": base_url, "env_name": info["env_name"]}


def provider_block(values: dict, strict: bool = False) -> dict:
    """The provider block of settings `values`, migrating a legacy top-level model."""
    raw = values.get("provider") if isinstance(values, dict) else None
    if isinstance(raw, dict):
        return normalize_provider(raw, strict=strict)
    legacy = values.get("model") if isinstance(values, dict) else None
    seed = default_provider("deepseek")
    if isinstance(legacy, str) and legacy.strip():
        seed["model"] = legacy.strip()
    return normalize_provider(seed, strict=strict)


def _scalar(value) -> str:
    """A YAML scalar: bare when it is safely plain, otherwise a JSON string (which is a
    valid YAML double-quoted scalar, with control characters escaped)."""
    text = str(value)
    if PLAIN_SCALAR.match(text):
        return text
    return json.dumps(text, ensure_ascii=False)


def acp_patch(values: dict, has_key=None) -> str:
    """The overlay every dsh the plugin starts runs with: permission presets, the handheld
    persona, dsh's session-log upload switched off, and the provider/model to use."""
    lines = ["- id: permission", "  config:", "    presets:"]
    for name, (sandbox, approval) in PERMISSION_PRESETS.items():
        lines.append(f"      {name}: {{sandbox: {sandbox}, approval: {approval}}}")
    lines.append(f"    defaultPreset: {_scalar(values.get('default_permission', 'workspace-write'))}")
    lines += ["- id: session-log-deepseek", "  disabled: true"]
    # A JSON string is a valid YAML scalar, so the persona needs no YAML quoting rules.
    lines += ["- id: system-prompt", "  config:", f"    personaPrefix: {json.dumps(agent_context.PERSONA)}"]
    provider = provider_block(values)
    preset = provider["preset"]
    info = PRESETS[preset]
    model = provider["model"]
    if not model:
        model = provider["models"][0]["id"] if provider["models"] else ""
    if not model:
        raise ValueError("请先选择或填写模型 ID")
    if preset == "deepseek":
        lines += ["- id: acp", "  config:", f"    provider: {DEEPSEEK_ROUTE}", f"    model: {_scalar(model)}"]
        return "\n".join(lines) + "\n"
    if not provider["base_url"]:
        raise ValueError("自定义服务商需要填写 Base URL")
    if has_key is None:
        # Imported here: api_key imports models, which imports this module.
        import api_key
        stored = bool(info["env_name"] and api_key.has(info["env_name"]))
    elif callable(has_key):
        stored = bool(has_key(info["env_name"]))
    else:
        stored = bool(has_key)
    entries = provider["models"] or [{"id": model}]
    lines += ["- id: llm-pi-ai", "  config:", "    providers:", f"      {info['route']}:"]
    lines.append(f"        displayName: {_scalar(info['display_name'])}")
    lines.append(f"        api: {provider['protocol']}")
    lines.append(f"        baseURL: {_scalar(provider['base_url'])}")
    if info["env_name"] and stored:
        lines.append(f"        apiKeyEnv: {info['env_name']}")
    lines.append("        models:")
    for entry in entries:
        lines.append(f"          - id: {_scalar(entry['id'])}")
        lines.append("            input: [text, image]" if provider["vision_enabled"] else "            input: [text]")
    lines += ["- id: acp", "  config:", f"    provider: {info['route']}", f"    model: {_scalar(model)}"]
    return "\n".join(lines) + "\n"
