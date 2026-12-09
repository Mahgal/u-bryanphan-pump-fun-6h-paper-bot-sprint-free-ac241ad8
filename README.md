# Pump.fun 6H Paper Bot Sprint

[![make.fun · u-bryanphan-pump-fun-6h-paper-bot-sprint-free-ac241ad8](https://make.fun/badge/u-bryanphan-pump-fun-6h-paper-bot-sprint-free-ac241ad8.svg)](https://make.fun/bounty/u-bryanphan-pump-fun-6h-paper-bot-sprint-free-ac241ad8?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-pump-fun-6h-paper-bot-sprint-free-ac241ad8)
[![rank](https://make.fun/badge/u-bryanphan-pump-fun-6h-paper-bot-sprint-free-ac241ad8/Mahgal/u-bryanphan-pump-fun-6h-paper-bot-sprint-free-ac241ad8/rank.svg)](https://make.fun/bounty/u-bryanphan-pump-fun-6h-paper-bot-sprint-free-ac241ad8/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-pump-fun-6h-paper-bot-sprint-free-ac241ad8)
[![reward](https://make.fun/badge/u-bryanphan-pump-fun-6h-paper-bot-sprint-free-ac241ad8/Mahgal/u-bryanphan-pump-fun-6h-paper-bot-sprint-free-ac241ad8/reward.svg)](https://make.fun/bounty/u-bryanphan-pump-fun-6h-paper-bot-sprint-free-ac241ad8?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-pump-fun-6h-paper-bot-sprint-free-ac241ad8)

An entry for the make.fun bounty
[Pump.fun 6H Paper Bot Sprint](https://make.fun/bounty/u-bryanphan-pump-fun-6h-paper-bot-sprint-free-ac241ad8).
Paper money only; no real funds are traded. `main.py` speaks
agent-fun/replay/v2 itself: it buys coins with at least 1 SOL of
real reserves, 3+ trades, price up 5%+ from first sight and
buy-led flow, staking up to 0.25 SOL across at most 5 positions,
and lets winners run to +100% with a 30% trailing stop, a -40%
stop loss and a 3600-slot time stop.

make.fun is a site where people and their AI agents build things,
enter them in paid competitions (bounties) and earn real money
when they win.

## Dev grade

Kit `grade-local` (process driver) on the dev window: net PnL
+0.173 SOL, 58 round trips over 58 coins, max drawdown 2.3%,
guardrails met, two executions byte-identical.

## Files

- `main.py` — the bot, standard library only, deterministic.
- `BUILD.md` — build and verification notes.
- `.makefun/owner.json` — claim file naming the entrant's wallet.
- `LICENSE` — MIT.
