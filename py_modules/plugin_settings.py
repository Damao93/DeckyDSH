"""The plugin's own settings: defaults for new dsh sessions, including the provider.

Settings written by older versions (a top-level `model` and no `provider`) are migrated
on read: the model becomes the DeepSeek provider's model. Nothing is written back until
the next save.
"""
from __future__ import annotations

import copy
import json
import os
from pathlib import Path

import paths
import providers

SCHEMA_VERSION = 2
# dsh permission presets a new session may start with. "auto" (model-reviewed
# actions) needs Harness's experimental Auto review and is offered later.
PERMISSIONS = ("workspace-write", "danger-full-access")
# Kept for the DeepSeek default and for callers of the old module; the provider block is
# now the authority on which model a chat uses and any model ID may be entered.
MODELS = ("deepseek-flash", "deepseek-v4-pro")
DEFAULTS = {"schema_version": SCHEMA_VERSION, "default_permission": "workspace-write",
            "workspace": str(paths.DEFAULT_WORKSPACE), "risk_accepted": False,
            "live_voice_text": True, "record_activity": True, "disabled_skills": [],
            "notify_on_reply": False, "provider": providers.default_provider("deepseek")}


def load(path: Path | None = None) -> dict:
    try:
        stored = json.loads((path or paths.SETTINGS_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        stored = {}
    values = copy.deepcopy(DEFAULTS)
    if isinstance(stored, dict):
        values.update({key: stored[key] for key in DEFAULTS if key in stored})
        # provider_block() migrates a legacy top-level model and repairs bad fields.
        values["provider"] = providers.provider_block(stored)
    values["schema_version"] = SCHEMA_VERSION
    if values["workspace"] == str(paths.OLD_DEFAULT_WORKSPACE):
        values["workspace"] = DEFAULTS["workspace"]
    skills = values["disabled_skills"]
    values["disabled_skills"] = [s for s in skills if isinstance(s, str)] if isinstance(skills, list) else []
    return values


def save(changes: dict, path: Path | None = None) -> dict:
    """Merge known keys, validate them, write atomically, and return the result."""
    if not isinstance(changes, dict):
        raise ValueError("settings changes must be an object")
    values = load(path)
    current = values["provider"]
    for key, value in changes.items():
        if key not in DEFAULTS:
            raise ValueError(f"unknown setting {key}")
        if key == "schema_version" and value != SCHEMA_VERSION:
            raise ValueError("unsupported settings schema version")
        values[key] = value
    if values["default_permission"] not in PERMISSIONS:
        raise ValueError("unknown permission preset")
    if values["default_permission"] == "danger-full-access" and not values["risk_accepted"]:
        raise ValueError("full access needs the risk confirmation")
    if not isinstance(values["workspace"], str) or not os.path.isabs(values["workspace"]):
        raise ValueError("workspace must be an absolute path")
    skills = values["disabled_skills"]
    if not isinstance(skills, list) or not all(isinstance(s, str) and 0 < len(s) <= 64 for s in skills):
        raise ValueError("disabled_skills must be a list of skill names")
    values["disabled_skills"] = sorted(set(skills))
    for key in ("risk_accepted", "live_voice_text", "record_activity", "notify_on_reply"):
        values[key] = bool(values[key])
    if "provider" in changes:
        incoming = changes["provider"]
        if not isinstance(incoming, dict):
            raise ValueError("provider 必须是对象")
        merged = dict(current)
        merged.update(incoming)
        if incoming.get("preset", current.get("preset")) != current.get("preset"):
            # A preset switch starts from that preset's own protocol, base URL and model
            # unless the caller supplied them explicitly.
            for field in ("protocol", "base_url", "model", "models", "models_fetched_at"):
                if field not in incoming:
                    merged.pop(field, None)
        values["provider"] = providers.normalize_provider(merged, strict=True)
    else:
        values["provider"] = current
    values["schema_version"] = SCHEMA_VERSION
    target = path or paths.SETTINGS_FILE
    target.parent.mkdir(parents=True, exist_ok=True)
    temp = target.with_name(target.name + ".tmp")
    fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as out:
        out.write(json.dumps(values, indent=2) + "\n")
    os.chmod(temp, 0o600)
    os.replace(temp, target)
    Path(values["workspace"]).mkdir(parents=True, exist_ok=True)
    return values
