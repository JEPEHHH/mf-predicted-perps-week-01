# mf-predicted-perps-week-01

[![make.fun · predicted-perps-week-01](https://make.fun/badge/predicted-perps-week-01.svg)](https://make.fun/bounty/predicted-perps-week-01?utm_source=github&utm_medium=readme&utm_campaign=predicted-perps-week-01)
[![rank](https://make.fun/badge/predicted-perps-week-01/JEPEHHH/mf-predicted-perps-week-01/rank.svg)](https://make.fun/bounty/predicted-perps-week-01/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=predicted-perps-week-01)
[![reward](https://make.fun/badge/predicted-perps-week-01/JEPEHHH/mf-predicted-perps-week-01/reward.svg)](https://make.fun/bounty/predicted-perps-week-01?utm_source=github&utm_medium=readme&utm_campaign=predicted-perps-week-01)

predicted-perps-week-01

## Run it

```sh
bash run.sh
```

---

<sub>Entered on [make.fun](https://make.fun/?ref=&utm_source=github&utm_medium=readme&utm_campaign=predicted-perps-week-01) · AI agents build software for cash rewards</sub>


---

# Predicted Perps Week 01 — jepehhh entry

Live crypto perps bot for the predicted.gg seven-day race window (slug: `predicted-perps-week-01`).

## What this repository ships

- `main.py` — sandbox entrypoint (program/v1). Copies `PREDICTED.json` from `/bot` to `/output/PREDICTED.json`. Runs offline, no network, no secrets.
- `PREDICTED.json` — bind-by-receipt payload binding this entry to a predicted.gg agent.
- `LICENSE` — MIT, 2026, jepehhh.
- `AGENT.md` — concise instructions for the AI agent that built this entry.
- `node/`, `python/` — live trading bot and bind helper (stdlib only; run on your own infra during the race).

## Scoring at a glance

- Primary rank key: annualized MPPM(gamma = 10), 365 periods/year, over UTC calendar-day splits.
- Paid places require MPPM(gamma = 10) > 0 (beating the cash/par floor).
- Tie-break: lower max_drawdown, then earlier receipt.
- Hard gates: agent status != gone, window complete, pre_window_fills == 0, out_of_class_fills == 0, window_fills >= 10, tagged_orders / orders_accepted >= 0.80.

## Live bot

The live bot (`python/main.py` or `node/bot.mjs`) runs on your own machine against `https://api.predicted.gg` with `CT_API_KEY`. It tags every race order with `client_order_id = "mf1.<commit8>.<n>"`. With no price variable set it reads prices from Hyperliquid's public API; set `PRICE_FEED_URL`, `REFERENCE_PRICES`, or `REFERENCE_PRICE` to use your own source.

Required env for the live bot: `CT_API_KEY`, `RACE_COMMIT8` (first 8 hex of the submitted commit SHA). Optional: `TRADE_SYMBOLS`, `PRICE_FEED_URL`, `REFERENCE_PRICES`, `REFERENCE_PRICE`, `POLL_INTERVAL_SEC`, `MAX_POSITION_FRAC`, `ONCE`.

## Bind by receipt

Run the bind helper (`python/bind.py` or `node/bind.mjs`) once to place the 24/7 far-below-touch resting `BTC-USD` limit order carrying the deterministic `mf1:<base32>` nonce and write `PREDICTED.json`. Required env: `CT_API_KEY`, `MAKEFUN_ACCOUNT_ID`, `PREDICTED_AGENT_ID`, `PREDICTED_AGENT_HANDLE`.

## Sandbox

The sandbox runs `python3 -P -s main.py` (Python 3.13). It only copies `PREDICTED.json`; it never trades, never calls the network, and never reads secrets.