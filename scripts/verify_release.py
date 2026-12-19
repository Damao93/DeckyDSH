"""Validate a built DeckyDSH plugin ZIP and print its SHA-256.

This checks the release contract that the package script is responsible for:
one top-level DeckyDSH/ directory, the required runtime files, no development
or credential files, and no high-confidence secret-looking strings.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import stat
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
NAME = "DeckyDSH"
VERSION_PATTERN = re.compile(r"^[0-9A-Za-z][0-9A-Za-z._-]*$")
REQUIRED_FILES = (
    "plugin.json",
    "main.py",
    "package.json",
    "dist/index.js",
    "runtime/manifest.json",
    "runtime/voice.json",
    "dsh/LICENSE",
)
REQUIRED_DIRS = ("py_modules", "skills", "runtime", "agent")
FORBIDDEN_PARTS = {"__pycache__", ".git", "node_modules", ".dsh"}
FORBIDDEN_SUFFIXES = {".pyc", ".pyo", ".log", ".key", ".pem", ".p12", ".pfx"}
FORBIDDEN_NAMES = {".env", "settings.json", ".DS_Store", "Thumbs.db"}
SECRET_PATTERNS = (
    ("DeepSeek-style key", re.compile(r"sk-[A-Za-z0-9_-]{16,}")),
    ("GitHub token", re.compile(r"(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}")),
    ("Google API key", re.compile(r"AIza[0-9A-Za-z_-]{35}")),
    ("private key", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),
    ("API key assignment", re.compile(r"api[_-]?key\s*[:=]\s*['\"][^'\"]{8,}", re.IGNORECASE)),
)


def fail(message: str) -> None:
    print(f"FAIL: {message}", file=sys.stderr)
    raise SystemExit(1)


def zip_version(path: Path) -> str:
    prefix = f"{NAME}."
    if not path.name.startswith(prefix) or not path.name.endswith(".zip"):
        fail(f"ZIP name must be {NAME}.<version>.zip, got {path.name}")
    version = path.name[len(prefix):-len(".zip")]
    if not VERSION_PATTERN.fullmatch(version):
        fail(f"ZIP name has an invalid version: {version!r}")
    return version


def check_entries(archive: zipfile.ZipFile) -> list[zipfile.ZipInfo]:
    entries = archive.infolist()
    names = [entry.filename for entry in entries]
    if len(names) != len(set(names)):
        fail("ZIP contains duplicate entry names")
    for entry in entries:
        name = entry.filename
        if "\\" in name or name.startswith("/") or ".." in PurePosixPath(name).parts:
            fail(f"unsafe ZIP entry path: {name!r}")
        parts = PurePosixPath(name).parts
        if not parts or parts[0] != NAME:
            fail(f"entry is outside the single top-level {NAME}/ directory: {name!r}")
        if any(part in FORBIDDEN_PARTS for part in parts):
            fail(f"development file is packaged: {name}")
        if entry.is_dir():
            continue
        if PurePosixPath(name).suffix in FORBIDDEN_SUFFIXES or PurePosixPath(name).name in FORBIDDEN_NAMES:
            fail(f"credential or local settings file is packaged: {name}")
        if PurePosixPath(name).name.startswith(".env."):
            fail(f"environment file is packaged: {name}")
        mode = entry.external_attr >> 16
        if mode and stat.S_ISLNK(mode):
            fail(f"symlink is packaged: {name}")
    return entries


def check_required(entries: list[zipfile.ZipInfo]) -> None:
    files = {entry.filename for entry in entries if not entry.is_dir()}
    for relative in REQUIRED_FILES:
        if f"{NAME}/{relative}" not in files:
            fail(f"missing required file: {NAME}/{relative}")
    for directory in REQUIRED_DIRS:
        prefix = f"{NAME}/{directory}/"
        if not any(name.startswith(prefix) for name in files):
            fail(f"missing required directory content: {NAME}/{directory}/")


def check_metadata(archive: zipfile.ZipFile, version: str) -> None:
    try:
        plugin = json.loads(archive.read(f"{NAME}/plugin.json").decode("utf-8"))
        package = json.loads(archive.read(f"{NAME}/package.json").decode("utf-8"))
    except (KeyError, UnicodeDecodeError, json.JSONDecodeError) as error:
        fail(f"cannot read packaged metadata: {error}")
    if plugin.get("name") != NAME:
        fail(f"plugin.json name is not {NAME}")
    if "debug" in plugin.get("flags", []):
        fail("plugin.json still carries Decky's debug flag")
    package_version = package.get("version")
    if package_version != version:
        fail(f"package.json version {package_version!r} does not match ZIP version {version!r}")


def check_secrets(archive: zipfile.ZipFile) -> None:
    for entry in archive.infolist():
        if entry.is_dir():
            continue
        data = archive.read(entry)
        if len(data) > 2_000_000:
            continue
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            continue
        for label, pattern in SECRET_PATTERNS:
            for match in pattern.finditer(text):
                line = text.count("\n", 0, match.start()) + 1
                fail(f"possible {label} in {entry.filename}:{line}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--zip", type=Path, help="ZIP to verify (default: out/DeckyDSH.<version>.zip)")
    parser.add_argument("--version", help="expected package.json version")
    args = parser.parse_args()
    if args.zip is None:
        package = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))
        args.zip = ROOT / "out" / f"{NAME}.{package['version']}.zip"
    path = args.zip.resolve()
    if not path.is_file():
        fail(f"ZIP not found: {path}")
    version = zip_version(path)
    if args.version is not None and args.version != version:
        fail(f"--version {args.version!r} does not match ZIP version {version!r}")
    if not zipfile.is_zipfile(path):
        fail(f"not a valid ZIP file: {path}")
    try:
        with zipfile.ZipFile(path) as archive:
            bad = archive.testzip()
            if bad is not None:
                fail(f"ZIP integrity check failed at {bad}")
            entries = check_entries(archive)
            check_required(entries)
            check_metadata(archive, version)
            check_secrets(archive)
    except zipfile.BadZipFile as error:
        fail(f"ZIP integrity check failed: {error}")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    files = sum(1 for entry in entries if not entry.is_dir())
    print(f"OK: {path}")
    print(f"version: {version}")
    print(f"files: {files}")
    print(f"sha256: {digest}")
    print(f"size: {path.stat().st_size} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
