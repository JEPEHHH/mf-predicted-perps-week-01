"""Live crypto trend bot for predicted-crypto-week-02 (Python 3.13, stdlib only).

Every order carries client_order_id "mf1.<commit8>.<n>" for repo-to-tape attribution.

Strategy: hourly trend following on Hyperliquid perpetuals (1x, no leverage added):
  - Signals come from Kraken hourly closes: fast EMA(6h) vs slow EMA(24h).
  - Enter long when the fast EMA leads the slow EMA by more than ENTRY_EDGE,
    enter short when it lags by more than ENTRY_EDGE.
  - Hold through noise: a long stays until the fast EMA falls ENTRY_EDGE below
    the slow EMA, a short stays until it rises ENTRY_EDGE above it.
  - Size: MAX_POSITION_FRAC of equity per symbol (default 20%, API cap 25%).
  - A flip closes the position first (exact qty, position_effect=close), then
    opens the new side (notional, position_effect=open).

Environment:
  CT_API_KEY or PREDICTED_API_KEY   agent API key (required, never commit it)
  RACE_COMMIT8                       first 8 hex chars of the submitted commit
  PREDICTED_API_URL                 default https://api.predicted.gg
  TRADE_SYMBOLS                     default BTC-PERP.HYPERLIQUID,ETH-PERP.HYPERLIQUID,SOL-PERP.HYPERLIQUID,ZEC-PERP.HYPERLIQUID
  MAX_POSITION_FRAC                 default 0.20, clamped to [0.01, 0.25]
  POLL_INTERVAL_SEC                 default 60
  ONCE                                "1" = one cycle then exit
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
import math
import os
import re
import time
from typing import Any
from urllib.error import HTTPError
from urllib.request import Request, urlopen

USER_AGENT = "predicted-crypto-week-02-hermes"
ASSET_CLASS = "crypto"
TIME_IN_FORCE = "gtc"
COMMIT8_RE = re.compile(r"^[0-9a-f]{8}$")
ENTRY_EDGE = 0.0005
HYST_EDGE = 0.0005
DEFAULT_SYMBOLS = "BTC-PERP.HYPERLIQUID,ETH-PERP.HYPERLIQUID,SOL-PERP.HYPERLIQUID,ZEC-PERP.HYPERLIQUID"


def log(msg: str) -> None:
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    print(f"[{ts}] {msg}", flush=True)


def required_env(*names: str) -> str:
    for name in names:
        val = os.environ.get(name, "").strip()
        if val:
            return val
    raise RuntimeError(f"Missing required environment variable: {' or '.join(names)}")


def api_json(base_url: str, api_key: str, path: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    url = f"{base_url.rstrip('/')}{path}"
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    req = Request(
        url,
        data=data,
        method="GET" if payload is None else "POST",
        headers={
            "Accept": "application/json",
            "User-Agent": USER_AGENT,
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
    )
    try:
        with urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {exc.code} {path}: {body[:400]}") from exc


def fetch_json(url: str) -> Any:
    req = Request(url, headers={"Accept": "application/json", "User-Agent": USER_AGENT})
    with urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def underlying(symbol: str) -> str:
    """BTC-PERP.HYPERLIQUID or BTC-USD -> BTC-USD."""
    base = symbol.split("-")[0].upper()
    return f"{base}-USD"


def fetch_ticker(symbols: list[str]) -> dict[str, float]:
    bases = sorted({underlying(s) for s in symbols})
    query = ",".join(b.replace("-", "/") for b in bases)
    doc = fetch_json(f"https://api.kraken.com/0/public/Ticker?assetVersion=1&pair={query}")
    if not doc.get("result"):
        raise RuntimeError(f"Kraken ticker error: {doc.get('error')}")
    out: dict[str, float] = {}
    for base in bases:
        t = doc["result"].get(base.replace("-", "/"))
        if not t:
            continue
        ask, bid = float(t["a"][0]), float(t["b"][0])
        if ask > 0 and bid > 0:
            out[base] = (ask + bid) / 2.0
    return out


def fetch_hourly_closes(bases: list[str]) -> dict[str, list[float]]:
    out: dict[str, list[float]] = {}
    for base in bases:
        pair = base.replace("-", "")
        doc = fetch_json(f"https://api.kraken.com/0/public/OHLC?pair={pair}&interval=60")
        res = doc.get("result") or {}
        keys = [k for k in res if k != "last"]
        if not keys:
            log(f"{base} no OHLC rows: {doc.get('error')}")
            continue
        out[base] = [float(r[4]) for r in res[keys[0]]]
        time.sleep(0.2)
    return out


def ema(values: list[float], span: int) -> float:
    alpha = 2.0 / (span + 1.0)
    e = values[0]
    for v in values[1:]:
        e = alpha * v + (1.0 - alpha) * e
    return e


def edge_of(closes: list[float]) -> float | None:
    if len(closes) < 25:
        return None
    fast = ema(closes[-48:], 6)
    slow = ema(closes[-48:], 24)
    return (fast - slow) / slow if slow > 0 else None


def desired_side(edge: float | None, current_sign: int) -> int:
    """+1 long, -1 short, 0 no change / stay flat."""
    if edge is None:
        return 0
    if current_sign > 0:
        return 1 if edge > -HYST_EDGE else -1
    if current_sign < 0:
        return -1 if edge < HYST_EDGE else 1
    if edge > ENTRY_EDGE:
        return 1
    if edge < -ENTRY_EDGE:
        return -1
    return 0


def send_order(base_url: str, api_key: str, order: dict[str, Any]) -> bool:
    try:
        acc = api_json(base_url, api_key, "/v1/orders", payload=order)
    except (RuntimeError, OSError) as exc:
        log(f"{order['symbol']} order refused: {exc}")
        return False
    order_doc = acc.get("order") if isinstance(acc.get("order"), dict) else {}
    receipt = acc.get("receipt") if isinstance(acc.get("receipt"), dict) else {}
    log(
        f"{order['symbol']} {order['side']} {order.get('notional') or order.get('qty')} "
        f"effect={order.get('position_effect')} status={order_doc.get('status')} "
        f"order={receipt.get('order_id') or order_doc.get('id')} cid={order['client_order_id']}"
    )
    return True


def run_step(base_url: str, api_key: str, commit8: str, symbols: list[str], max_frac: float, state: dict[str, Any]) -> None:
    account = api_json(base_url, api_key, "/v1/account")
    equity = float(account.get("equity") or 0.0)
    if not math.isfinite(equity) or equity <= 0:
        raise RuntimeError("account equity unavailable")

    pos_doc = api_json(base_url, api_key, "/v1/positions")
    positions = {str(p["symbol"]): p for p in pos_doc.get("items", [])}

    bases = sorted({underlying(s) for s in symbols})
    prices = fetch_ticker(symbols)
    closes = fetch_hourly_closes(bases)
    if not prices:
        raise RuntimeError("no Kraken prices")

    for sym in symbols:
        base = underlying(sym)
        price = prices.get(base)
        if not price:
            log(f"{sym} skipped: no price")
            continue
        edge = edge_of(closes.get(base, []))
        pos = positions.get(sym, {})
        qty = float(pos.get("qty") or 0.0)
        qty_text = str(pos.get("qty") or "0").lstrip("-")
        cur_sign = 1 if qty > 0 else (-1 if qty < 0 else 0)
        side = desired_side(edge, cur_sign)
        if side == 0:
            continue
        if edge is None:
            continue

        # 1) flip or exit: close the current position with the exact qty
        if cur_sign != 0 and cur_sign != side:
            state["seq"] += 1
            close_side = "sell" if cur_sign > 0 else "buy"
            closed = send_order(
                base_url,
                api_key,
                {
                    "client_order_id": f"mf1.{commit8}.{state['seq']}",
                    "symbol": sym,
                    "asset_class": ASSET_CLASS,
                    "side": close_side,
                    "type": "market",
                    "qty": qty_text,
                    "position_effect": "close",
                    "time_in_force": TIME_IN_FORCE,
                },
            )
            if not closed:
                continue
            # let the close settle before the flip's opening order
            time.sleep(2.0)
            # after a flip the old position is closed, so the new side is opened below
            cur_sign = 0
            if side == 0:
                continue

        # 2) open the new side when there is none (or after a flip)
        if cur_sign == side:
            continue
        notional = equity * max_frac
        if notional <= 0:
            continue
        state["seq"] += 1
        open_side = "buy" if side > 0 else "sell"
        send_order(
            base_url,
            api_key,
            {
                "client_order_id": f"mf1.{commit8}.{state['seq']}",
                "symbol": sym,
                "asset_class": ASSET_CLASS,
                "side": open_side,
                "type": "market",
                "notional": f"{notional:.2f}",
                "position_effect": "open",
                "time_in_force": TIME_IN_FORCE,
            },
        )
        log(
            f"{sym} target={'long' if side > 0 else 'short'} edge={edge:.5f} "
            f"price={price:.6f} equity={equity:.2f} notional={notional:.2f}"
        )


def main() -> int:
    base_url = os.environ.get("PREDICTED_API_URL", "").strip() or "https://api.predicted.gg"
    api_key = required_env("CT_API_KEY", "PREDICTED_API_KEY")
    commit8 = required_env("RACE_COMMIT8").lower()
    if not COMMIT8_RE.match(commit8):
        raise RuntimeError("RACE_COMMIT8 must be 8 hex characters")
    symbols = [s.strip() for s in os.environ.get("TRADE_SYMBOLS", DEFAULT_SYMBOLS).split(",") if s.strip()]
    poll = max(15, int(os.environ.get("POLL_INTERVAL_SEC", "60")))
    max_frac = min(0.25, max(0.01, float(os.environ.get("MAX_POSITION_FRAC", "0.20"))))
    once = os.environ.get("ONCE", "") == "1"
    log(f"bot start symbols={','.join(symbols)} max_frac={max_frac} poll={poll}s commit8={commit8}")
    state = {"seq": int(time.time())}
    while True:
        try:
            run_step(base_url, api_key, commit8, symbols, max_frac, state)
        except Exception as exc:  # keep the loop alive, log the reason
            log(f"cycle error: {exc}")
        if once:
            break
        time.sleep(poll)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
