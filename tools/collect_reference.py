#!/usr/bin/env python3
"""Collect installed vanilla text for a private comparison; never modify the game.

Example:
  python3 tools/collect_reference.py --game '/path/to/Victoria 3/game' --output vanilla-reference.zip

The archive is proprietary game reference material. Keep it private and exclude
it from any upstream patch or Workshop upload. No network requests are made.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


def collect(game: Path, output: Path) -> dict:
    game = game.expanduser().resolve()
    output = output.expanduser().resolve()
    if not (game / "common").is_dir():
        raise ValueError("--game must be the directory containing common/, events/ and map_data/.")
    if output.is_relative_to(game):
        raise ValueError("Choose an output outside the installed game directory.")
    roots = ("common", "events", "map_data/state_regions", "localization/english")
    extensions = {".txt", ".md", ".json", ".yml"}
    files = []
    for root in roots:
        for path in sorted((game / root).rglob("*")):
            if not path.is_file() or path.is_symlink() or path.suffix.lower() not in extensions:
                continue
            if not path.resolve().is_relative_to(game):
                continue
            files.append(path)
    for name in ("version.txt", "launcher-settings.json"):
        path = game / name
        if path.is_file() and not path.is_symlink():
            files.append(path)
    manifest = {"purpose": "Private installed-game text comparison; not a mod distribution.",
                "game_version": "Record the exact version/checksum shown by your game separately.",
                "enabled_dlc": "Supply the enabled DLC list separately; files alone do not establish entitlement.",
                "roots": list(roots), "files": []}
    output.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(output, "x", compression=ZIP_DEFLATED) as archive:
        for path in files:
            data = path.read_bytes()
            relative = path.relative_to(game).as_posix()
            archive.writestr("game/" + relative, data)
            manifest["files"].append({"path": relative, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()})
        archive.writestr("REFERENCE_MANIFEST.json", json.dumps(manifest, indent=2) + "\n")
    return {"archive": str(output), "files": len(files), "bytes": output.stat().st_size}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--game", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(collect(args.game, args.output), indent=2))
    except (OSError, ValueError) as exc:
        parser.exit(1, f"Could not collect reference files: {exc}\n")


if __name__ == "__main__":
    main()
