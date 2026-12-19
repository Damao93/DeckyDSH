"""Package the built plugin as a ZIP for Decky's "Install Plugin from ZIP".

Run `pnpm run build` first. The dsh runtime is not packaged: the plugin downloads
the version runtime/manifest.json pins on first use. The default ZIP name uses
the version in package.json, which Decky also reports as DECKY_PLUGIN_VERSION.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
NAME = "DeckyDSH"
VERSION_PATTERN = re.compile(r"^[0-9A-Za-z][0-9A-Za-z._-]*$")


def release_version() -> str:
    """Return the plugin version used for the ZIP filename."""
    metadata = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))
    raw = metadata.get("version")
    if not isinstance(raw, str) or not VERSION_PATTERN.fullmatch(raw):
        raise ValueError("package.json version must be a non-empty filename-safe string")
    return raw


def stage(destination: Path) -> None:
    destination.mkdir()
    for name in ("package.json", "main.py", "README.md"):
        shutil.copy2(ROOT / name, destination / name)
    # The development tree keeps Decky's "debug" flag for live reload; releases drop it.
    metadata = json.loads((ROOT / "plugin.json").read_text(encoding="utf-8"))
    metadata["flags"] = [flag for flag in metadata.get("flags", []) if flag != "debug"]
    (destination / "plugin.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    shutil.copytree(ROOT / "py_modules", destination / "py_modules",
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".env", ".env.*", "*.key", "*.pem"))
    # What dsh reads about the handheld: skills and the instructions template.
    for name in ("skills", "agent"):
        shutil.copytree(ROOT / name, destination / name,
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".env", ".env.*", "*.key", "*.pem"))
    (destination / "runtime").mkdir()
    for name in ("manifest.json", "voice.json"):
        shutil.copy2(ROOT / "runtime" / name, destination / "runtime" / name)
    (destination / "dist").mkdir()
    shutil.copy2(ROOT / "dist" / "index.js", destination / "dist" / "index.js")
    # The downloaded runtime is DeepSeek Harness; ship its license with the plugin.
    (destination / "dsh").mkdir()
    shutil.copy2(ROOT / "dsh" / "LICENSE", destination / "dsh" / "LICENSE")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, help="ZIP path (default: out/DeckyDSH.<version>.zip)")
    args = parser.parse_args()
    try:
        version = release_version()
    except (OSError, ValueError, json.JSONDecodeError) as error:
        print(f"cannot read package.json version: {error}", file=sys.stderr)
        return 1
    output = (args.output if args.output is not None else ROOT / "out" / f"{NAME}.{version}.zip").resolve()
    if not (ROOT / "dist" / "index.js").is_file():
        print("dist/index.js is missing; run pnpm run build first", file=sys.stderr)
        return 1
    with tempfile.TemporaryDirectory() as temp:
        staged = Path(temp) / NAME
        stage(staged)
        output.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
            for path in sorted(staged.rglob("*")):
                archive.write(path, path.relative_to(staged.parent).as_posix())
    print(f"Wrote {output} ({NAME} {version})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
