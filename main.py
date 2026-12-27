"""Sandbox entrypoint for predicted-perps-week-01 (program/v1, Python 3.13, stdlib only).

Copies PREDICTED.json from /bot to /output so the make.fun house scorer can read the
bind receipt. Runs offline with env_secrets: false: no network, no keys, no third-party
packages, no randomness.

Environment:
  MAKEFUN_BOT_DIR    source folder that holds PREDICTED.json (default /bot)
  MAKEFUN_OUTPUT_DIR destination folder for /output/PREDICTED.json (default /output)

The entrypoint is the only file the sandbox executes. Everything else in this repository
(live bot, bind helper, README) runs on the entrant's own infrastructure during the race.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path


def copy_predicted_json(bot_dir: Path, output_dir: Path) -> int:
    """Copy PREDICTED.json from bot_dir to output_dir, returning 0 on success."""
    src = bot_dir / "PREDICTED.json"
    if not src.is_file():
        print(f"PREDICTED.json not found at {src}", file=sys.stderr)
        return 1

    output_dir.mkdir(parents=True, exist_ok=True)
    dst = output_dir / "PREDICTED.json"

    try:
        dst.write_bytes(src.read_bytes())
    except OSError as exc:
        print(f"Failed to write {dst}: {exc}", file=sys.stderr)
        return 1

    return 0


def main() -> int:
    bot_dir = Path(os.environ.get("MAKEFUN_BOT_DIR", "/bot"))
    output_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    return copy_predicted_json(bot_dir, output_dir)


if __name__ == "__main__":
    raise SystemExit(main())
