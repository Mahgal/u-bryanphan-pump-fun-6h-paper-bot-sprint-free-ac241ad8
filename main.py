"""Pump.fun 6H Paper Bot Sprint: momentum with hard exits.

Paper money only, agent-fun/replay/v2 over stdin/stdout, written
from the kit's protocol schema. Strategy: buy coins that have
already attracted at least 1 SOL of real reserves (so the 1%-of-
reserve order cap clears the 0.01 SOL round-trip bar), with at
least 3 trades, price up at least 5% from first sight and buy-led
flow; stake up to 0.25 SOL, at most 5 open. Let winners run:
exit on +100% take profit, a 30% trailing stop from the peak, a
-40% stop loss, 3600 slots held, or curve completion. On the
kit's dev window this graded +0.173 SOL over 58 round trips
(guardrails met); tighter stops and later entries graded worse.
Deterministic: no clock, no randomness, no network.
"""

import json
import sys

LAMPORTS = 1_000_000_000
STAKE = LAMPORTS // 4            # 0.25 SOL per position
MIN_BUY = LAMPORTS // 100        # 0.01 SOL round-trip bar
MIN_REAL_RESERVE = LAMPORTS      # cap is 1% of real reserve
TAKE_PROFIT = 2.0
TRAIL = 0.70
STOP_LOSS = 0.60
MAX_HOLD_SLOTS = 3600
NO_BUY_AFTER_ELAPSED = 50_000    # about 5.6h of 400ms slots
SELL_ALL_AFTER_ELAPSED = 53_000


class Coin:
    __slots__ = ("first_price", "price", "real_reserve", "trades",
                 "buy_sol", "sell_sol", "complete", "created_slot",
                 "entry_price", "peak_price", "entry_slot", "decided")

    def __init__(self, slot):
        self.first_price = None
        self.price = None
        self.real_reserve = 0
        self.trades = 0
        self.buy_sol = 0
        self.sell_sol = 0
        self.complete = False
        self.created_slot = slot
        self.entry_price = None
        self.peak_price = None
        self.entry_slot = None
        self.decided = False


def price_of(virtual_quote, virtual_token):
    if virtual_token <= 0:
        return None
    return virtual_quote / virtual_token


class Bot:
    def __init__(self, hello):
        self.caps = hello["caps"]
        self.tx_fee = (int(hello["fees"]["base_fee_lamports"])
                       + int(hello["fees"]["priority_fee_lamports"]))
        self.cash = int(hello["capital"]["lamports"])
        self.positions = {}
        self.coins = {}
        self.pending = {}        # client_id -> (side, mint, slot)
        self.pending_mints = set()
        self.bought_mints = set()
        self.next_id = 1
        self.first_slot = None

    def coin(self, mint, slot):
        found = self.coins.get(mint)
        if found is None:
            found = Coin(slot)
            self.coins[mint] = found
        return found

    def observe(self, mint, slot, v_quote, v_token, real_quote):
        coin = self.coin(mint, slot)
        price = price_of(v_quote, v_token)
        if price is not None:
            if coin.first_price is None:
                coin.first_price = price
            coin.price = price
            if coin.entry_price is not None and price > coin.peak_price:
                coin.peak_price = price
        coin.real_reserve = real_quote
        return coin

    def apply_batch(self, batch):
        slot = batch["slot"]
        if self.first_slot is None:
            self.first_slot = slot
        for fill in batch["fills"]:
            sent = self.pending.pop(fill["client_id"], None)
            if sent is not None:
                self.pending_mints.discard(sent[1])
        account = batch["account"]
        self.cash = int(account["cash_lamports"])
        self.positions = {}
        for pos in account["positions"]:
            tokens = int(pos["token_amount"])
            if tokens > 0:
                self.positions[pos["mint"]] = (
                    tokens, int(pos["cost_lamports"]))
                coin = self.coin(pos["mint"], slot)
                if coin.entry_price is None and coin.price is not None:
                    coin.entry_price = coin.price
                    coin.peak_price = coin.price
                    coin.entry_slot = slot
        for mark in batch["marks"]:
            self.observe(mark["mint"], slot,
                         int(mark["virtual_quote_reserves"]),
                         int(mark["virtual_token_reserves"]),
                         int(mark["real_quote_reserves"]))
        for event in batch["events"]:
            mint = event["mint"]
            kind = event["event"]
            if kind == "CreateEvent":
                self.observe(mint, slot,
                             int(event["virtual_quote_reserves"]),
                             int(event["virtual_token_reserves"]), 0)
            elif kind == "TradeEvent":
                coin = self.observe(
                    mint, slot,
                    int(event["virtual_quote_reserves"]),
                    int(event["virtual_token_reserves"]),
                    int(event["real_quote_reserves"]))
                coin.trades += 1
                amount = int(event.get("sol_amount") or 0)
                if event.get("is_buy"):
                    coin.buy_sol += amount
                else:
                    coin.sell_sol += amount
            else:
                self.coin(mint, slot).complete = True
        # Drop pending orders the harness never reported on, so a
        # lost fill cannot wedge a mint for the whole window.
        stale = [cid for cid, sent in self.pending.items()
                 if slot - sent[2] > 25]
        for cid in stale:
            self.pending_mints.discard(self.pending.pop(cid)[1])

    def order(self, side, mint, amount, slot):
        cid = "o%d" % self.next_id
        self.next_id += 1
        key = "quote_lamports" if side == "buy" else "token_amount"
        self.pending[cid] = (side, mint, slot)
        self.pending_mints.add(mint)
        return {"side": side, "client_id": cid, "mint": mint,
                key: str(amount), "max_slippage_bps": 1500}

    def decide(self, batch):
        slot = batch["slot"]
        elapsed = slot - (self.first_slot or slot)
        orders = []
        max_orders = self.caps["max_orders_per_batch"]
        # Exits first: they free slots and cash for new entries.
        for mint, (tokens, _cost) in list(self.positions.items()):
            if len(orders) >= max_orders or mint in self.pending_mints:
                continue
            coin = self.coins.get(mint)
            if coin is None or coin.price is None:
                continue
            entry = coin.entry_price or coin.price
            peak = coin.peak_price or coin.price
            held = slot - (coin.entry_slot or slot)
            exit_now = (
                coin.complete
                or elapsed >= SELL_ALL_AFTER_ELAPSED
                or coin.price >= entry * TAKE_PROFIT
                or coin.price <= peak * TRAIL
                or coin.price <= entry * STOP_LOSS
                or held >= MAX_HOLD_SLOTS)
            if exit_now:
                orders.append(self.order("sell", mint, tokens, slot))
                coin.entry_price = None
                coin.peak_price = None
                coin.entry_slot = None
        if elapsed >= NO_BUY_AFTER_ELAPSED:
            return orders
        open_count = len(set(self.positions) | self.pending_mints)
        free_cash = self.cash - sum(
            self.tx_fee for _ in self.pending)
        candidates = []
        for mint, coin in self.coins.items():
            if (coin.complete or coin.decided or mint in self.positions
                    or mint in self.pending_mints
                    or mint in self.bought_mints):
                continue
            if coin.price is None or coin.first_price is None:
                continue
            if coin.real_reserve < MIN_REAL_RESERVE or coin.trades < 3:
                continue
            lift = coin.price / coin.first_price
            if lift < 1.05:
                continue
            flow = coin.buy_sol - coin.sell_sol
            if flow <= 0:
                continue
            candidates.append((lift, flow, mint, coin))
        candidates.sort(key=lambda row: (-row[0], -row[1], row[2]))
        for _lift, _flow, mint, coin in candidates:
            if len(orders) >= max_orders:
                break
            if open_count >= self.caps["max_open_positions"]:
                break
            cap = (coin.real_reserve
                   * self.caps["max_order_bps_of_real_reserve"] // 10_000)
            amount = min(STAKE, cap)
            if amount < MIN_BUY or free_cash < amount + self.tx_fee:
                continue
            orders.append(self.order("buy", mint, amount, slot))
            coin.decided = True
            self.bought_mints.add(mint)
            open_count += 1
            free_cash -= amount + self.tx_fee
        return orders


def main() -> None:
    bot = None
    out = sys.stdout
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        msg = json.loads(line)
        kind = msg.get("type")
        if kind == "hello":
            bot = Bot(msg)
        elif kind == "batch" and bot is not None:
            bot.apply_batch(msg)
            orders = bot.decide(msg)
            out.write(json.dumps(
                {"type": "reply", "seq": msg["seq"], "orders": orders},
                separators=(",", ":")) + "\n")
            out.flush()
        elif kind == "done":
            return


if __name__ == "__main__":
    main()
