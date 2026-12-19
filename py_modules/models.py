"""Asking a provider which models it offers.

`fetch` and `test` never raise for network or provider failures: they return a small
dict with one of the statuses the settings page understands (ok, invalid, unsupported,
network, empty) and a readable Chinese message. The API key only ever appears in the
request header, never in a result, message or log line.
"""
from __future__ import annotations

import json
import urllib.error
import urllib.request

import net
import providers

LIMIT = 4 * 1024 * 1024
TIMEOUT = 15
USER_AGENT = "DeckyDSH"
GEMINI_PAGE_SIZE = 1000
ANTHROPIC_PAGE_SIZE = 1000
ANTHROPIC_VERSION = "2023-06-01"


def _result(status: str, models: list | None = None, message: str = "") -> dict:
    return {"status": status, "models": models or [], "message": message}


def _valid_key(key: str) -> bool:
    """The same character rules api_key.clean applies; an empty key is allowed here."""
    if not key:
        return True
    if len(key) > 256:
        return False
    return not any(ch.isspace() or ord(ch) < 33 or ord(ch) > 126 or ch in "\"'#$`\\" for ch in key)


def _endpoint(protocol: str, base_url: str) -> str:
    base = providers.normalize_base_url(base_url)
    if protocol == "google-generative-ai":
        return f"{base}/models?pageSize={GEMINI_PAGE_SIZE}"
    if protocol == "anthropic-messages":
        root = base[:-3] if base.endswith("/v1") else base
        return f"{root}/v1/models?limit={ANTHROPIC_PAGE_SIZE}"
    return f"{base}/models"


def _headers(protocol: str, key: str) -> dict:
    headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    if protocol == "google-generative-ai":
        if key:
            headers["x-goog-api-key"] = key
    elif protocol == "anthropic-messages":
        if key:
            headers["x-api-key"] = key
        headers["anthropic-version"] = ANTHROPIC_VERSION
    elif key:
        headers["Authorization"] = f"Bearer {key}"
    return headers


def _http_failure(code: int) -> dict:
    if code in (401, 403):
        return _result("invalid", message=f"服务商拒绝了该 Key（HTTP {code}），请检查 API Key 是否正确")
    if code in (404, 405, 501):
        return _result("unsupported", message=f"该服务商没有提供模型列表接口（HTTP {code}），请手动填写模型 ID")
    if code >= 500:
        return _result("network", message=f"服务商暂时不可用（HTTP {code}），请稍后重试或手动填写模型 ID")
    return _result("network", message=f"获取模型列表失败（HTTP {code}），请稍后重试或手动填写模型 ID")


def _network_message(error) -> str:
    if isinstance(error, TimeoutError):
        return "请求超时，请检查网络或 Base URL 后重试，或手动填写模型 ID"
    return "无法连接服务商，请检查网络或 Base URL 后重试，或手动填写模型 ID"


def _entries_from_payload(payload):
    """The raw model entries a provider returned, or None when the shape is unknown."""
    if isinstance(payload, dict):
        data = payload.get("data")
        if isinstance(data, list):
            return data
        models = payload.get("models")
        if isinstance(models, list):
            return models
        if isinstance(models, dict):
            entries = []
            for key, value in models.items():
                if isinstance(value, dict):
                    entry = dict(value)
                    entry.setdefault("id", key)
                else:
                    entry = {"id": key}
                entries.append(entry)
            return entries
        return None
    if isinstance(payload, list):
        return payload
    return None


def _entry(item):
    """Normalize one provider entry: Gemini uses `name` (with a models/ prefix) and
    `displayName`; OpenAI uses `id`; Anthropic uses `id` and `display_name`."""
    if isinstance(item, str):
        return item
    if not isinstance(item, dict):
        return None
    model_id = item.get("id")
    raw_name = item.get("name")
    if not isinstance(model_id, str):
        if not isinstance(raw_name, str):
            return None
        model_id = raw_name[7:] if raw_name.startswith("models/") else raw_name
    display = item.get("displayName")
    if not isinstance(display, str):
        display = item.get("display_name")
    entry = {"id": model_id}
    if isinstance(display, str) and display.strip():
        entry["name"] = display.strip()
    elif isinstance(raw_name, str) and raw_name.strip() and raw_name != model_id \
            and not raw_name.startswith("models/"):
        entry["name"] = raw_name.strip()
    return entry


def _parse(data: bytes) -> tuple[str, list, str]:
    try:
        payload = json.loads(data.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        return "unsupported", [], "模型列表接口返回的不是 JSON，请手动填写模型 ID"
    raw_entries = _entries_from_payload(payload)
    if raw_entries is None:
        return "unsupported", [], "无法识别模型列表的返回格式，请手动填写模型 ID"
    models = providers.model_entries([_entry(item) for item in raw_entries])
    if not models:
        if not raw_entries:
            return "empty", [], "服务商返回了空的模型列表，请手动填写模型 ID"
        return "unsupported", [], "模型列表里没有可用的模型 ID，请手动填写模型 ID"
    return "ok", models, f"已获取 {len(models)} 个模型"


def fetch(protocol: str, base_url: str, api_key: str = "", opener=net.open_url, timeout: int = TIMEOUT) -> dict:
    """GET the provider's model list. Never raises for provider/network problems."""
    if protocol not in providers.PROTOCOLS:
        return _result("unsupported", message="不支持的协议，请选择四种协议之一")
    try:
        url = _endpoint(protocol, base_url)
    except ValueError as error:
        return _result("unsupported", message=str(error))
    key = api_key if isinstance(api_key, str) else ""
    if not _valid_key(key):
        return _result("invalid", message="API Key 格式不正确，请检查后重试")
    request = urllib.request.Request(url, headers=_headers(protocol, key), method="GET")
    try:
        response = opener(request, timeout=timeout)
    except urllib.error.HTTPError as error:
        return _http_failure(error.code)
    except TimeoutError as error:
        return _result("network", message=_network_message(error))
    except (urllib.error.URLError, OSError, ValueError) as error:
        if isinstance(error, urllib.error.URLError) and isinstance(error.reason, TimeoutError):
            return _result("network", message=_network_message(error.reason))
        return _result("network", message=_network_message(error))
    try:
        try:
            data = response.read(LIMIT + 1)
        except urllib.error.HTTPError as error:
            return _http_failure(error.code)
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as error:
            return _result("network", message=_network_message(error))
    finally:
        close = getattr(response, "close", None)
        if close is not None:
            try:
                close()
            except OSError:
                pass
    if isinstance(data, str):
        data = data.encode("utf-8")
    if data is None:
        data = b""
    if len(data) > LIMIT:
        return _result("unsupported", message="模型列表响应超过 4 MiB 上限，请手动填写模型 ID")
    status, models, message = _parse(data)
    return _result(status, models, message)


def test(protocol: str, base_url: str, api_key: str, model: str = "", opener=net.open_url, timeout: int = TIMEOUT) -> dict:
    """Check that the provider answers and the key is accepted; report whether `model`
    is in the returned list without failing when it is not."""
    result = fetch(protocol, base_url, api_key, opener=opener, timeout=timeout)
    reply = {"status": result["status"], "message": result["message"]}
    if result["status"] == "ok":
        reply["model_count"] = len(result["models"])
        wanted = model.strip() if isinstance(model, str) else ""
        if wanted and wanted not in {entry["id"] for entry in result["models"]}:
            reply["message"] = f"连接成功，但模型列表中没有 {wanted}；仍可手动填写该模型 ID"
    return reply
