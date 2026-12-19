"""HTTPS for the plugin's few requests.

Decky's bundled Python does not find the system's CA certificates on its own,
so every request verifies against the distribution's CA bundle.
"""
from __future__ import annotations

import functools
import os
import ssl
import urllib.request
from urllib.parse import urlsplit

# Arch/SteamOS, Debian/Ubuntu, Fedora/Bazzite, openSUSE.
CA_BUNDLES = (
    "/etc/ssl/certs/ca-certificates.crt",
    "/etc/pki/tls/certs/ca-bundle.crt",
    "/etc/ssl/ca-bundle.pem",
)


@functools.cache
def ssl_context() -> ssl.SSLContext:
    context = ssl.create_default_context()
    for path in CA_BUNDLES:
        if os.path.isfile(path):
            context.load_verify_locations(cafile=path)
            break
    return context


_SENSITIVE_HEADERS = frozenset({"authorization", "x-api-key", "x-goog-api-key"})


def _origin(url: str) -> tuple[str, str, int] | None:
    parts = urlsplit(url)
    scheme = parts.scheme.lower()
    if scheme not in ("http", "https") or not parts.hostname:
        return None
    try:
        port = parts.port
    except ValueError:
        return None
    return scheme, parts.hostname.lower(), port if port is not None else (443 if scheme == "https" else 80)


def _same_origin(first: str, second: str) -> bool:
    origin = _origin(first)
    return origin is not None and origin == _origin(second)


class _SafeRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Follow redirects, but never forward API credentials to another origin."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        redirected = super().redirect_request(req, fp, code, msg, headers, newurl)
        if redirected is None or _same_origin(req.full_url, redirected.full_url):
            return redirected
        for header_map in (redirected.headers, redirected.unredirected_hdrs):
            for name in list(header_map):
                if name.lower() in _SENSITIVE_HEADERS:
                    del header_map[name]
        return redirected


def open_url(request: urllib.request.Request, timeout: float):
    opener = urllib.request.build_opener(
        urllib.request.HTTPSHandler(context=ssl_context()),
        _SafeRedirectHandler(),
    )
    return opener.open(request, timeout=timeout)
