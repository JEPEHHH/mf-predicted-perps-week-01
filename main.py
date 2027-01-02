"""
Sandbox entrypoint for predicted-perps-week-01 (program/v1, Python 3.13, stdlib only).

Runs offline with env_secrets: false. Its only job: verify the bind evidence in
/bot/PREDICTED.json (or MAKEFUN_BOT_DIR) and copy it to /output/PREDICTED.json
(or MAKEFUN_OUTPUT_DIR) so the grader can read it.

Live trading is a separate process: python/bot.py, which uses
PREDICTED_API_URL / CT_API_KEY from the operator's environment.
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import shutil
import sys
from pathlib import Path

NONCE_RE = re.compile(r"^mf1:[a-z2-7]{40}$")
ORDER_ID_RE = re.compile(r"^ord_[a-z2-7]{26}$")
AGENT_ID_RE = re.compile(r"^agt_[a-z2-7]{26}$")
HEX64_RE = re.compile(r"^[0-9a-f]{64}$")


def expected_nonce(competition_slug: str, makefun_account_id: str, agent_id: str) -> str:
    """mf1: + first 40 chars of RFC 4648 base32(sha256(...)) without padding."""
    msg = f"makefun predicted bind v1\n{competition_slug}\n{makefun_account_id}\n{agent_id}"
    digest = hashlib.sha256(msg.encode("utf-8")).digest()
    return "mf1:" + base64.b32encode(digest).decode("ascii").lower().rstrip("=")[:40]


def validate(doc: object) -> list[str]:
    errors: list[str] = []
    if not isinstance(doc, dict):
        return ["PREDICTED.json is not a JSON object"]
    handle = doc.get("handle")
    if not isinstance(handle, str) or not handle.strip():
        errors.append("handle missing")
    order = doc.get("order")
    receipt = doc.get("receipt")
    if not isinstance(order, dict):
        errors.append("order missing")
        order = {}
    if not isinstance(receipt, dict):
        errors.append("receipt missing")
        receipt = {}
    if not NONCE_RE.match(str(order.get("client_order_id", ""))):
        errors.append("order.client_order_id is not mf1:<40 base32 chars>")
    if not ORDER_ID_RE.match(str(order.get("id", ""))):
        errors.append("order.id is not ord_<26 base32 chars>")
    if not AGENT_ID_RE.match(str(order.get("agent_id", ""))):
        errors.append("order.agent_id is not agt_<26 base32 chars>")
    if order.get("status") != "accepted":
        errors.append(f"order.status is not accepted: {order.get('status')!r}")
    if order.get("asset_class") != "crypto" or not str(order.get("symbol", "")).endswith("-USD"):
        errors.append(f"order is not a crypto spot pair: {order.get('asset_class')!r} {order.get('symbol')!r}")
    if receipt.get("version") != 1:
        errors.append(f"receipt.version is not 1: {receipt.get('version')!r}")
    if order.get("client_order_id") != receipt.get("client_order_id"):
        errors.append("receipt.client_order_id differs from order")
    if order.get("id") != receipt.get("order_id"):
        errors.append("receipt.order_id differs from order.id")
    if not HEX64_RE.match(str(receipt.get("body_hash", ""))):
        errors.append("receipt.body_hash is not 64 lowercase hex chars")
    if not str(receipt.get("signature", "")):
        errors.append("receipt.signature missing")

    slug = os.environ.get("COMPETITION_SLUG", "predicted-perps-week-01")
    account_id = os.environ.get("MAKEFUN_ACCOUNT_ID", "").strip()
    if account_id and isinstance(order.get("agent_id"), str):
        want = expected_nonce(slug, account_id, order["agent_id"])
        if order.get("client_order_id") != want:
            errors.append(f"client_order_id does not match the bind nonce for {slug}: expected {want}")
    return errors


def main() -> int:
    bot_dir = Path(os.environ.get("MAKEFUN_BOT_DIR", "/bot"))
    output_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    output_dir.mkdir(parents=True, exist_ok=True)

    src = bot_dir / "PREDICTED.json"
    dst = output_dir / "PREDICTED.json"

    try:
        doc = json.loads(src.read_text(encoding="utf-8"))
    except OSError as exc:
        print(f"PREDICTED.json could not be read from {bot_dir}: {exc}", file=sys.stderr)
        return 1
    except json.JSONDecodeError as exc:
        print(f"PREDICTED.json is not valid JSON: {exc}", file=sys.stderr)
        return 1

    errors = validate(doc)
    if errors:
        for err in errors:
            print(f"PREDICTED.json invalid: {err}", file=sys.stderr)
        return 1

    tmp = dst.with_suffix(".json.tmp")
    shutil.copyfile(src, tmp)
    os.replace(tmp, dst)
    digest = hashlib.sha256(dst.read_bytes()).hexdigest()
    print(
        f"PREDICTED.json ready for @{doc['handle']} "
        f"order={doc['order']['id']} nonce={doc['order']['client_order_id']} "
        f"sha256={digest} -> {dst}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
