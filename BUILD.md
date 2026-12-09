# BUILD — Pump.fun 6H Paper Bot Sprint

- Official API rechecked 2026-12-09: free entry, status open,
  accepting, deadline 2026-12-09T05:45:00Z, paper money only.
- Kit RULES.txt, competition.yaml, protocol.schema.json and the
  Python SDK read. Guardrails: round trip of at least 0.01 SOL
  on at least 20 coins, max drawdown 50%, net PnL above 0 to
  take a prize; caps 5 open positions, order at most 1% of real
  reserve, 16 orders per batch.
- Bot written by hand (own replay/v2 shim, no vendored SDK):
  momentum entry at 1 SOL+ real reserve, 3+ trades, +5% lift,
  buy-led flow; exits +100% / 30% trail / -40% stop / 3600 slots.
- Parameter trials on kit grade-local (process driver; local
  python3.12 stood in for 3.13): tight stops -0.158 SOL, late
  entry -0.344 SOL, shipped set +0.173 SOL, 58 round trips,
  drawdown 2.3%, guardrails met, executions byte-identical.
- Repository created after the 2026-12-08T05:40:30Z opening.
