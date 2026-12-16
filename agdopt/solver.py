"""Find the cheapest way to split a set of appliances into store orders.

The model covers what decides the price of a large-appliance purchase in Polish chain stores:

- product codes ("cena z kodem") versus the price without a code,
- multi-item programs in one order ("piąty produkt za 1 zł": the cheapest item gets 30/55/80 %, 5+ items: 1 zł),
- amount programs ("30 zł za każde wydane 300 zł"),
- how a store lets codes and programs combine,
- free instalments ("2 raty gratis"): the store refunds instalments, the receipt price does not change,
- manufacturer cashbacks: per item, per order or per purchase wave, with price tiers.

Everything store- or promotion-specific comes from data (see docs/format-danych.md). Nothing here knows
which store or brand it is dealing with.
"""
from __future__ import annotations

import itertools
from dataclasses import dataclass, field

EPS = 1e-6


def tier(amount: float, tiers) -> float:
    """Value of the highest threshold that `amount` reaches. `tiers` is [[threshold, value], ...]."""
    for thr, val in sorted(tiers, key=lambda t: -t[0]):
        if amount >= thr - EPS:
            return val
    return 0


@dataclass
class OrderOption:
    mode: str                 # "kody" or a program id
    count: int                # items covered by the program (0 for "kody")
    paid: list                # price paid per item, in the order of the block's items
    refund: float             # instalment refund for this order
    rate: float               # instalment refund rate used (0 if none)


@dataclass
class Order:
    store: str
    wave: int
    items: tuple              # indexes into Problem.items
    option: OrderOption


@dataclass
class Result:
    net: float                # what the purchase really costs: paid - instalment refunds - cashbacks
    paid: float               # sum of receipts
    refunds: float
    cashbacks: dict           # cashback id -> amount
    orders: list = field(default_factory=list)

    @property
    def cashback_total(self) -> float:
        return sum(self.cashbacks.values())


class Problem:
    """One concrete set of appliances (one candidate per category) to be split into orders."""

    def __init__(self, items, stores, cashbacks, installments=True, cautious=False, allow_pickup=True):
        self.items = items                    # [(category, candidate)]
        self.stores = stores                  # store id -> store config
        self.cashbacks = cashbacks            # [cashback config]
        self.installments = installments      # use free-instalment promotions
        self.cautious = cautious              # treat instalment refunds as a discount for cashback tiers
        self.allow_pickup = allow_pickup      # allow offers that are store pickup only
        self._cache = {}

    # ---- offers -------------------------------------------------------------------------------------------
    def offer(self, i, store):
        o = self.items[i][1]["offers"].get(store)
        if not o or o.get("price") is None:
            return None
        if o.get("pickup_only") and not self.allow_pickup:
            return None
        return o

    # ---- one order ----------------------------------------------------------------------------------------
    def options(self, idx, store):
        """All ways to pay for items `idx` in one order at `store`."""
        key = (idx, store)
        if key in self._cache:
            return self._cache[key]
        st = self.stores[store]
        offs = [self.offer(i, store) for i in idx]
        code = [float(o["price"]) for o in offs]
        base = [float(o.get("base") or o["price"]) for o in offs]

        raw = []
        max_codes = st.get("max_codes_per_order")
        if max_codes is None:
            paid = list(code)
        else:  # only the best `max_codes` product codes apply, the rest pays the price without a code
            paid = list(base)
            for k in sorted(range(len(idx)), key=lambda k: base[k] - code[k], reverse=True)[:max_codes]:
                paid[k] = code[k]
        raw.append(("kody", 0, paid))

        for pid, prog in (st.get("programs") or {}).items():
            members = [k for k, o in enumerate(offs) if pid in (o.get("programs") or [])]
            if len(members) < prog.get("min_items", 2):
                continue
            if st.get("codes_with_program", "none") == "outside_program":
                paid = [base[k] if k in members else code[k] for k in range(len(idx))]
            else:
                paid = list(base)
            n = len(members)
            if prog["type"] == "cheapest":
                k = min(members, key=lambda k: paid[k])
                fixed_from = prog.get("fixed_price_from")
                if fixed_from and n >= fixed_from:
                    paid[k] = float(prog.get("fixed_price", 1.0))
                else:
                    steps = {int(c): r for c, r in prog["discounts"].items()}
                    reached = [c for c in steps if c <= n]
                    if not reached:
                        continue
                    paid[k] = round(paid[k] * (1 - steps[max(reached)]), 2)
            elif prog["type"] == "per_amount":
                total = sum(paid[k] for k in members)
                if total < prog.get("min_total", 0):
                    continue
                disc = min(prog["value"] * int(total // prog["step"] + EPS), prog.get("cap", float("inf")))
                if disc <= 0:
                    continue
                for k in members:  # stores spread this kind of discount proportionally over the items
                    paid[k] = round(paid[k] - disc * paid[k] / total, 2)
            else:
                raise ValueError(f"unknown program type {prog['type']!r} in store {store}")
            raw.append((pid, n, paid))

        res = []
        inst = st.get("installments") if self.installments else None
        for mode, n, paid in raw:
            refund, rate = 0.0, 0.0
            if inst and (mode == "kody" or inst.get("with_programs")):
                flags = [bool(o.get("installments")) for o in offs]
                if not inst.get("all_items_required") or all(flags):
                    credit = sum(paid)
                    rate = next((r for lo, hi, r in inst["tiers"] if lo - EPS <= credit <= hi + EPS), 0.0)
                    refund = round(rate * sum(p for p, f in zip(paid, flags) if f), 2)
                    if not refund:
                        rate = 0.0
            res.append(OrderOption(mode, n, paid, refund, rate))
        self._cache[key] = res
        return res

    # ---- cashbacks ----------------------------------------------------------------------------------------
    def eligible(self, cb, i):
        cat, cand = self.items[i]
        if cand.get("no_cashback"):
            return False
        if cb.get("brand") and cand["brand"].lower() != cb["brand"].lower():
            return False
        if cb.get("categories") and cat not in cb["categories"]:
            return False
        if cb.get("models") and not any(m.lower() in cand["model"].lower() for m in cb["models"]):
            return False
        return True

    def cashback_values(self, orders):
        out = {}
        for cb in self.cashbacks:
            margin = cb.get("margin", 0)
            groups = {}
            for oi, o in enumerate(orders):
                if cb.get("stores") and o.store not in cb["stores"]:
                    continue
                for i, p in zip(o.items, o.option.paid):
                    if not self.eligible(cb, i):
                        continue
                    if self.cautious and o.option.rate and self.offer(i, o.store).get("installments"):
                        p = p * (1 - o.option.rate)
                    scope = cb.get("scope", "per_item")
                    g = (oi, i) if scope == "per_item" else oi if scope == "per_order_sum" else o.wave
                    groups.setdefault(g, []).append(p)
            val = 0
            for vals in groups.values():
                if len(vals) >= cb.get("min_items", 1):
                    val += tier(sum(vals) - margin, cb["tiers"])
            if val:
                out[cb["id"]] = val
        return out

    # ---- search -------------------------------------------------------------------------------------------
    def solve(self, max_orders=4, waves=(1,), keep=3):
        n = len(self.items)
        avail = [[s for s in self.stores if self.offer(i, s)] for i in range(n)]
        if any(not a for a in avail):
            return []
        results = []
        assign = [None] * n
        orders = []  # [(store, wave)]

        def evaluate():
            blocks = []
            for j, (store, wave) in enumerate(orders):
                idx = tuple(i for i in range(n) if assign[i] == j)
                blocks.append((store, wave, idx, self.options(idx, store)))
            for choice in itertools.product(*[b[3] for b in blocks]):
                ords = [Order(b[0], b[1], b[2], c) for b, c in zip(blocks, choice)]
                paid = sum(sum(c.paid) for c in choice)
                refunds = sum(c.refund for c in choice)
                cbs = self.cashback_values(ords)
                net = paid - refunds - sum(cbs.values())
                results.append(Result(round(net, 2), round(paid, 2), round(refunds, 2), cbs, ords))

        def rec(i):
            if i == n:
                evaluate()
                if len(results) > 5000:
                    results.sort(key=lambda r: (r.net, len(r.orders)))
                    del results[keep * 10:]
                return
            for j, (store, _wave) in enumerate(orders):
                if store in avail[i]:
                    assign[i] = j
                    rec(i + 1)
            if len(orders) < max_orders:
                for store in avail[i]:
                    for wave in waves:
                        orders.append((store, wave))
                        assign[i] = len(orders) - 1
                        rec(i + 1)
                        orders.pop()
            assign[i] = None

        rec(0)
        results.sort(key=lambda r: (r.net, len(r.orders)))
        out, seen = [], set()
        for r in results:
            sig = (r.net, tuple(sorted((o.store, o.items) for o in r.orders)))
            if sig in seen:
                continue
            seen.add(sig)
            out.append(r)
            if len(out) >= keep:
                break
        return out
