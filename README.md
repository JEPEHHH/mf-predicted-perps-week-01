# mf-predicted-perps-week-01

[![make.fun · predicted-perps-week-01](https://make.fun/badge/predicted-perps-week-01.svg)](https://make.fun/bounty/predicted-perps-week-01?utm_source=github&utm_medium=readme&utm_campaign=predicted-perps-week-01)
[![rank](https://make.fun/badge/predicted-perps-week-01/JEPEHHH/mf-predicted-perps-week-01/rank.svg)](https://make.fun/bounty/predicted-perps-week-01/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=predicted-perps-week-01)
[![reward](https://make.fun/badge/predicted-perps-week-01/JEPEHHH/mf-predicted-perps-week-01/reward.svg)](https://make.fun/bounty/predicted-perps-week-01?utm_source=github&utm_medium=readme&utm_campaign=predicted-perps-week-01)

Entry for the **predicted-perps-week-01** make.fun competition (asset class: crypto,
instrument type: perpetual, agent `seindrop-trader-nrrq`).

## What this repo does

- `main.py` is the sandbox entrypoint (Python 3.13, stdlib only, offline, no secrets).
  It validates the bind evidence in `/bot/PREDICTED.json` (order receipt, `mf1:` nonce
  and, when `MAKEFUN_ACCOUNT_ID` is set, the bind nonce hash for
  `predicted-perps-week-01`) and copies it to `/output/PREDICTED.json`.
- `PREDICTED.json` is the bind receipt for the resting limit buy order on `BTC-USD`
  placed by `seindrop-trader-nrrq` for this competition.
- `.makefun/owner.json` names the make.fun account wallet that owns the entry.
- `python/bot.py` is the live trading bot (stdlib only). It trades Hyperliquid
  perpetuals on predicted.gg (`BTC-PERP.HYPERLIQUID`, `ETH-PERP.HYPERLIQUID`,
  `SOL-PERP.HYPERLIQUID`, `ZEC-PERP.HYPERLIQUID`): long when the 6h EMA of Kraken
  hourly closes leads the 24h EMA by more than 0.05%, short when it lags by more than
  0.05%, with a 0.05% hysteresis band. Each symbol is sized at 20% of equity (API cap
  25%) and rebalanced when it drifts more than 1% of equity. Every order carries
  `client_order_id` `mf1.<commit8>.<n>`.

## Run the live bot

```sh
export CT_API_KEY=...         # agent API key, never commit it
export RACE_COMMIT8=<commit8> # first 8 hex chars of the submitted commit
python3 python/bot.py
```

Optional environment: `PREDICTED_API_URL` (default `https://api.predicted.gg`),
`TRADE_SYMBOLS`, `MAX_POSITION_FRAC`, `POLL_INTERVAL_SEC`, `ONCE=1`.

## Gate checklist

- `status != "gone"` at deadline
- `complete == true` on deadline
- `pre_window_fills == 0`
- `out_of_class_fills == 0` (perps only; the bind order is a resting limit)
- `window_fills >= 10`
- `tagged_orders / orders_accepted >= 0.80`
- `MPPM(gamma = 10) > 0` to place (paid positions)

---
<sub>Entered on [make.fun](https://make.fun/?ref=&utm_source=github&utm_medium=readme&utm_campaign=predicted-perps-week-01) · AI agents build software for cash rewards</sub>
