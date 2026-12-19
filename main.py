from __future__ import annotations

import asyncio
import logging
import os
import signal
import sys
from datetime import datetime, timezone

sys.path.append(os.path.join(os.path.dirname(__file__), "py_modules"))

import activity  # noqa: E402
import agent_context  # noqa: E402
import api_key  # noqa: E402
import chat  # noqa: E402
import decky  # noqa: E402
import installer  # noqa: E402
import key_handoff  # noqa: E402
import models  # noqa: E402
import plugin_log  # noqa: E402
import providers  # noqa: E402
import runtime  # noqa: E402
import test_build  # noqa: E402
import plugin_settings  # noqa: E402
import uninstall_cleanup  # noqa: E402
import voice  # noqa: E402

# Decky kills a plugin still running five seconds after asking it to stop.
UNLOAD_WAIT = 3.0
INSTALLER = installer.Installer()
# Decky's event loop, for events sent from the chat's own threads.
LOOP: list[asyncio.AbstractEventLoop] = []


def _announce_reply(title: str, reply: str, failed: bool) -> None:
    """Tell the frontend a reply is done, when the player asked for a notification."""
    if not LOOP or not plugin_settings.load()["notify_on_reply"]:
        return
    text = " ".join(reply.replace("*", "").replace("`", "").split())
    sent = decky.emit("chat_reply", title, text[:140], failed)
    if asyncio.iscoroutine(sent):
        asyncio.run_coroutine_threadsafe(sent, LOOP[0])


CHAT = chat.ChatService(on_reply=_announce_reply)
VOICE_INSTALLER = voice.VoiceInstaller()
RECORDER = voice.Recorder()
LOG = plugin_log.PluginLog(decky.DECKY_PLUGIN_LOG_DIR, "DeckyDSH")
# Recording follows the setting; the flag saves reading settings.json on every event.
_RECORDING = [plugin_settings.load()["record_activity"]]
ACTIVITY = activity.ActivityLog(enabled=lambda: _RECORDING[0])


def _env_name(provider: dict | None = None) -> str | None:
    """The .env variable of the current (or given) provider; None for Ollama."""
    if provider is None:
        provider = plugin_settings.load()["provider"]
    return providers.PRESETS[provider["preset"]]["env_name"]


def _handoff_check(key: str, target: dict | None = None) -> str:
    """Check a phone-submitted key with the hand-off target, or the saved provider."""
    if target is not None:
        if target["preset"] == "deepseek":
            return api_key.check(key)
        return api_key.check(key, target["protocol"], target["base_url"])
    provider = plugin_settings.load()["provider"]
    if not _env_name(provider):
        return "invalid"
    if provider["preset"] == "deepseek":
        return api_key.check(key)
    return api_key.check(key, provider["protocol"], provider["base_url"])


def _handoff_save(key: str, target: dict | None = None) -> None:
    """Save a phone-submitted key under the target's (or current provider's) variable."""
    if target is not None:
        api_key.save(key, target["env_name"])
        return
    env_name = _env_name()
    if not env_name:
        raise ValueError("this provider has no API key")
    api_key.save(key, env_name)


KEY_HANDOFF = key_handoff.KeyHandoff(
    check=_handoff_check,
    save=_handoff_save,
    available=lambda: _env_name() is not None,
    on_saved=CHAT.restart,
)


def _saved_key(protocol: str, base_url: str) -> str:
    """The stored key for a model-list request, but only for the saved endpoint.

    A blank key from the settings page may reuse the saved one only when protocol and
    Base URL match the saved provider; an unsaved draft must not borrow another
    provider's key. Right after a phone hand-off saves a draft's key, the matching
    saved-phase target may supply it, and only for its own endpoint.
    """
    provider = plugin_settings.load()["provider"]
    if provider["protocol"] == protocol:
        try:
            if providers.normalize_base_url(base_url) == provider["base_url"]:
                env_name = _env_name(provider)
                return api_key.read(env_name) if env_name else ""
        except ValueError:
            pass
    target = KEY_HANDOFF.saved_target()
    if target is None or target["protocol"] != protocol:
        return ""
    try:
        if providers.normalize_base_url(base_url) != target["base_url"]:
            return ""
    except ValueError:
        return ""
    return api_key.read(target["env_name"])


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _cache_models(protocol: str, base_url: str, entries: list) -> None:
    """Remember a fetched list only for the provider that is actually saved.

    The settings page fetches before it saves a draft, so caching an unsaved endpoint
    would overwrite the current provider's list. The draft saves its own copy later.
    """
    provider = plugin_settings.load()["provider"]
    if provider["protocol"] != protocol:
        return
    try:
        if providers.normalize_base_url(base_url) != provider["base_url"]:
            return
    except ValueError:
        return
    updated = dict(provider, models=entries, models_fetched_at=_utc_now())
    try:
        plugin_settings.save({"provider": updated})
    except (OSError, ValueError) as error:
        decky.logger.warning("could not cache the fetched model list: %s", error)
        return
    CHAT.restart()


async def _chat_call(function, *args) -> dict:
    """Run a chat request off the event loop; a refusal comes back as data, not an exception."""
    try:
        return {"ok": True, "value": await asyncio.to_thread(function, *args)}
    except chat.ChatError as error:
        decky.logger.warning("chat request failed (%s): %s", error.code, error)
        return {"ok": False, "error": error.code, "detail": str(error)[:300]}


async def _voice_call(function, *args) -> dict:
    """Run a voice request off the event loop; a refusal comes back as data, not an exception."""
    try:
        return {"ok": True, "value": await asyncio.to_thread(function, *args)}
    except voice.VoiceError as error:
        decky.logger.warning("voice request failed (%s): %s", error.code, error)
        return {"ok": False, "error": error.code, "detail": str(error)[:300]}


def _check_recorder() -> None:
    """Find the microphone recorder that works here before the player reaches for it."""
    try:
        name = RECORDER.check()
        decky.logger.info("voice recorder: %s", name or "none recorded")
    except Exception:  # noqa: BLE001 - a failed check only means recording picks the first installed recorder
        decky.logger.exception("voice recorder check failed")


# Decky stops a plugin with SIGTERM and then closes its socket. Once the socket
# is closed, Decky's read loop in this process (decky-loader 3.3.1) spins
# without yielding, so neither Decky's own SIGTERM callback nor an await in
# _unload is guaranteed to run before the five-second kill. Stopping therefore
# never waits on the event loop: it runs on this thread, within that limit.
def _stop_background_work() -> None:
    KEY_HANDOFF.stop()
    ACTIVITY.stop()
    CHAT.stop()
    RECORDER.cancel()
    # Both installs are told to stop first, so their waits overlap within UNLOAD_WAIT.
    INSTALLER.cancel()
    VOICE_INSTALLER.cancel()
    if not INSTALLER.close(UNLOAD_WAIT / 2):
        decky.logger.warning("DeckyDSH stopped while the runtime install was still stopping")
    if not VOICE_INSTALLER.close(UNLOAD_WAIT / 2):
        decky.logger.warning("DeckyDSH stopped while the speech recognition install was still stopping")
    # Deletes the runtime and speech recognition if this stop was an uninstall; see uninstall_cleanup.
    uninstall_cleanup.schedule()
    decky.logger.info("DeckyDSH unloaded")
    LOG.detach()


def _terminate(signum, frame):
    # A Python-level handler runs between bytecodes, even while the loop spins.
    _stop_background_work()
    logging.shutdown()
    os._exit(0)


class Plugin:
    """Decky's RPC surface. Each method is a thin call into py_modules."""

    async def get_status(self) -> dict:
        status = runtime.status()
        env_name = _env_name()
        status["has_api_key"] = bool(env_name and api_key.has(env_name))
        # Voice is the only input, so setup is not finished until speech recognition is in.
        speech = voice.status()
        status["voice_supported"] = speech["supported"]
        status["voice_installed"] = speech["installed"]
        status["voice_download_size"] = speech["download_size"]
        status["plugin_version"] = decky.DECKY_PLUGIN_VERSION
        return status

    async def start_install(self) -> dict:
        return INSTALLER.start()

    async def cancel_install(self) -> None:
        INSTALLER.cancel()

    async def get_install_state(self) -> dict:
        return INSTALLER.snapshot()

    async def check_api_key(self, key: str) -> str:
        provider = plugin_settings.load()["provider"]
        if provider["preset"] == "deepseek":
            return await asyncio.to_thread(api_key.check, key)
        return await asyncio.to_thread(api_key.check, key, provider["protocol"], provider["base_url"])

    async def save_api_key(self, key: str) -> bool:
        env_name = _env_name()
        if not env_name:
            return False
        try:
            api_key.save(key, env_name)
        except ValueError:
            return False
        CHAT.restart()
        return True

    async def clear_api_key(self) -> bool:
        env_name = _env_name()
        if not env_name:
            return False
        removed = await asyncio.to_thread(api_key.remove, env_name)
        if removed:
            CHAT.restart()
        return removed

    async def fetch_models(self, protocol: str, base_url: str, key: str = "") -> dict:
        """Ask the provider for its models. A blank key may reuse the saved key of the
        saved endpoint only; the result never contains the key."""
        key = key if isinstance(key, str) else ""
        if not key:
            key = await asyncio.to_thread(_saved_key, protocol, base_url)
        result = await asyncio.to_thread(models.fetch, protocol, base_url, key)
        if result["status"] == "ok":
            await asyncio.to_thread(_cache_models, protocol, base_url, result["models"])
        return result

    async def test_connection(self, protocol: str, base_url: str, key: str = "", model: str = "") -> dict:
        key = key if isinstance(key, str) else ""
        if not key:
            key = await asyncio.to_thread(_saved_key, protocol, base_url)
        return await asyncio.to_thread(models.test, protocol, base_url, key, model)

    # The phone hand-off for the key step: start shows a QR code, the step polls state.
    async def key_handoff_start(self, language: str = "en", provider: str = "", target=None) -> dict:
        if target is None:
            return await asyncio.to_thread(KEY_HANDOFF.start, language, provider)
        try:
            wanted = providers.key_target(target)
        except ValueError:
            await asyncio.to_thread(KEY_HANDOFF.invalidate)
            return {"phase": "unavailable", "url": None}
        return await asyncio.to_thread(KEY_HANDOFF.start, language, provider, wanted)

    async def key_handoff_state(self) -> dict:
        return KEY_HANDOFF.snapshot()

    async def key_handoff_stop(self, target=None) -> None:
        if target is None:
            KEY_HANDOFF.stop()
            return
        try:
            wanted = providers.key_target(target)
        except ValueError:
            return
        KEY_HANDOFF.stop_target(wanted)

    async def test_notice(self) -> str:
        return await asyncio.to_thread(test_build.pending)

    async def acknowledge_test_notice(self) -> None:
        await asyncio.to_thread(test_build.acknowledge)

    async def get_settings(self) -> dict:
        values = plugin_settings.load()
        env_name = _env_name(values["provider"])
        key = api_key.read(env_name) if env_name else ""
        values["has_api_key"] = bool(key)
        values["api_key_masked"] = api_key.mask(key) if key else ""
        return values

    async def save_settings(self, changes: dict) -> dict:
        values = plugin_settings.save(changes)
        _RECORDING[0] = values["record_activity"]
        if not values["record_activity"]:
            await asyncio.to_thread(ACTIVITY.clear)
        CHAT.restart()
        return values

    # Settings > Skills: shipped skills are turned off through the settings, the
    # player's own by moving their folder; a change applies from dsh's next start.
    async def skills_list(self) -> list:
        return await asyncio.to_thread(agent_context.list_skills, plugin_settings.load()["disabled_skills"])

    async def skills_set_enabled(self, skill_id: str, source: str, enabled: bool) -> list:
        def change():
            if source == "bundled":
                disabled = set(plugin_settings.load()["disabled_skills"])
                (disabled.discard if enabled else disabled.add)(skill_id)
                plugin_settings.save({"disabled_skills": sorted(disabled)})
            else:
                agent_context.set_user_skill(skill_id, enabled)
            CHAT.restart()
            return agent_context.list_skills(plugin_settings.load()["disabled_skills"])
        return await asyncio.to_thread(change)

    async def skills_delete(self, skill_id: str) -> list:
        def remove():
            agent_context.delete_user_skill(skill_id)
            CHAT.restart()
            return agent_context.list_skills(plugin_settings.load()["disabled_skills"])
        return await asyncio.to_thread(remove)

    async def activity_record(self, category: str, kind: str, data: dict | None = None) -> bool:
        return await asyncio.to_thread(ACTIVITY.record, category, kind, data)

    async def chat_list(self) -> dict:
        return await _chat_call(CHAT.list)

    async def chat_new(self) -> dict:
        result = await _chat_call(CHAT.new)
        if result["ok"]:
            asyncio.get_running_loop().run_in_executor(None, _check_recorder)
        return result

    async def chat_snapshot(self, session_id: str, version: int) -> dict:
        return await _chat_call(CHAT.snapshot, session_id, version)

    async def chat_prepare(self, session_id: str) -> dict:
        return await _chat_call(CHAT.prepare, session_id)

    async def chat_send(self, session_id: str, text: str, files: list | None = None) -> dict:
        return await _chat_call(CHAT.send, session_id, text, files)

    async def chat_update(self, session_id: str, changes: dict) -> dict:
        return await _chat_call(CHAT.update, session_id, changes)

    async def chat_delete(self, session_id: str) -> dict:
        return await _chat_call(CHAT.delete, session_id)

    async def chat_release(self) -> dict:
        return await _chat_call(CHAT.release)

    async def chat_cancel(self, session_id: str) -> dict:
        return await _chat_call(CHAT.cancel, session_id)

    async def chat_answer(self, session_id: str, request_id: str, allow: bool) -> dict:
        return await _chat_call(CHAT.answer, session_id, request_id, allow)

    async def voice_status(self) -> dict:
        state = voice.status()
        state["recording"] = RECORDER.recording()
        return state

    async def voice_install_start(self) -> dict:
        return VOICE_INSTALLER.start()

    async def voice_install_cancel(self) -> None:
        VOICE_INSTALLER.cancel()

    async def voice_install_state(self) -> dict:
        return VOICE_INSTALLER.snapshot()

    async def voice_start(self, language: str = "auto") -> dict:
        return await _voice_call(RECORDER.start, language)

    async def voice_stop(self) -> dict:
        return await _voice_call(RECORDER.stop)

    async def voice_preview(self) -> dict:
        return await _voice_call(RECORDER.preview)

    async def voice_levels(self) -> list:
        return await asyncio.to_thread(RECORDER.levels)

    async def voice_cancel(self) -> None:
        await asyncio.to_thread(RECORDER.cancel)

    async def get_log(self, limit: int = 500) -> list:
        return await asyncio.to_thread(LOG.read, limit)

    async def clear_log(self) -> None:
        await asyncio.to_thread(LOG.clear)

    async def get_log_export_directory(self) -> str:
        return LOG.export_directory(decky.DECKY_USER_HOME)

    async def export_log(self, directory: str) -> str:
        return await asyncio.to_thread(LOG.export, decky.DECKY_USER_HOME, directory)

    async def _main(self):
        # Replaces Decky's event-loop SIGTERM callback; see _stop_background_work.
        signal.signal(signal.SIGTERM, _terminate)
        LOOP[:] = [asyncio.get_running_loop()]
        LOG.attach(decky.logger)
        ACTIVITY.start()
        decky.logger.info("DeckyDSH %s loaded", decky.DECKY_PLUGIN_VERSION)

    async def _unload(self):
        # Used when Decky stops the plugin before _main installed the handler.
        _stop_background_work()

    async def _uninstall(self):
        decky.logger.info("DeckyDSH uninstalled")
