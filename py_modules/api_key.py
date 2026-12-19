"""API keys dsh uses, kept in DSH_HOME/.env (mode 600), one line per provider.

The env name is the only thing that says which provider a key belongs to; no key is
ever logged, returned to the settings page or put in settings.json.
"""
from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request
from pathlib import Path

import models
import net
import paths

ENV_NAME = "DEEPSEEK_API_KEY"
ENV_NAME_PATTERN = re.compile(r"^[A-Z][A-Z0-9_]*$")
# Listing models needs a valid key and costs nothing.
CHECK_URL = "https://api.deepseek.com/models"
TIMEOUT = 15


def env_file() -> Path:
    return paths.DSH_HOME / ".env"


def clean(key: str) -> str:
    if not isinstance(key, str):
        raise ValueError("invalid key")
    key = key.strip()
    if not key or len(key) > 256 or any(
        ch.isspace() or ord(ch) < 33 or ord(ch) > 126 or ch in "\"'#$`\\" for ch in key
    ):
        raise ValueError("invalid key")
    return key


def _env_name(name: str) -> str:
    if not isinstance(name, str) or not ENV_NAME_PATTERN.match(name):
        raise ValueError("invalid env name")
    return name


def check(key: str, protocol=None, base_url=None, opener=net.open_url) -> str:
    """'ok', 'invalid', 'malformed', 'unsupported' or 'network'.

    Called with just a key it checks the DeepSeek endpoint as it always did. With a
    protocol it asks that protocol's model list, so the key is tested the way the
    provider will actually be used. The old two-argument form `check(key, opener)` is
    still accepted.

    'invalid' means the provider refused the key, 'malformed' that the key holds
    characters a key cannot contain, 'unsupported' that the provider has no usable
    model list to check against, and 'network' that the provider could not be asked.
    """
    if callable(protocol) and base_url is None and opener is net.open_url:
        opener, protocol = protocol, None
    try:
        key = clean(key) if key else ""
    except ValueError:
        return "malformed"
    if protocol is None:
        if not key:
            return "invalid"
        request = urllib.request.Request(CHECK_URL, headers={"Authorization": f"Bearer {key}", "User-Agent": "DeckyDSH"})
        try:
            with opener(request, timeout=TIMEOUT) as response:
                body = response.read()
        except urllib.error.HTTPError as error:
            return "invalid" if error.code in (401, 403) else "network"
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError, ValueError):
            return "network"
        try:
            data = json.loads(body)
        except ValueError:
            return "unsupported"
        return "ok" if isinstance(data, dict) and isinstance(data.get("data"), list) else "unsupported"
    result = models.fetch(protocol, base_url if base_url is not None else "", key, opener=opener, timeout=TIMEOUT)
    status = result["status"]
    if status in ("ok", "empty"):
        return "ok"
    if status in ("invalid", "unsupported", "network"):
        return status
    return "network"


def read(env_name: str = ENV_NAME) -> str:
    """The key stored for `env_name`, or "" when there is none."""
    name = _env_name(env_name)
    for line in _read_lines() or []:
        if line.startswith(name + "="):
            return line[len(name) + 1:].strip()
    return ""


def has(env_name: str = ENV_NAME) -> bool:
    return bool(read(env_name))


def has_key() -> bool:
    return bool(read())


def save(key: str, env_name: str = ENV_NAME) -> None:
    """Replace only this env name's line in the .env, keep any others, and write it
    readable by its owner alone."""
    name = _env_name(env_name)
    key = clean(key)
    lines = [line for line in (_read_lines() or []) if not line.startswith(name + "=")]
    lines.append(f"{name}={key}")
    _write_lines(lines)


def remove(env_name: str = ENV_NAME) -> bool:
    """Delete this env name's line; True when a line was removed."""
    name = _env_name(env_name)
    lines = _read_lines()
    if lines is None:
        return False
    kept = [line for line in lines if not line.startswith(name + "=")]
    if len(kept) == len(lines):
        return False
    _write_lines(kept)
    return True


def mask(key: str) -> str:
    """What the settings page may see: at most the last four characters."""
    if not isinstance(key, str) or not key:
        return ""
    if len(key) <= 8:
        return "****"
    return ("sk-****" if key.startswith("sk-") else "****") + key[-4:]


def _write_lines(lines: list[str]) -> None:
    path = env_file()
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(".env.tmp")
    fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as out:
        out.write("\n".join(lines) + "\n" if lines else "")
    os.chmod(temp, 0o600)
    os.replace(temp, path)


def _read_lines() -> list[str] | None:
    try:
        return env_file().read_text(encoding="utf-8").splitlines()
    except OSError:
        return None
