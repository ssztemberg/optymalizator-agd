import os
import unittest

from agdopt.model import load_plan, run
from agdopt.solver import Problem, tier

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

WIEL = {"name": "5. za 1 zł", "type": "cheapest", "discounts": {"2": 0.3, "3": 0.55, "4": 0.8},
        "fixed_price_from": 5, "fixed_price": 1.0, "min_items": 2}
P30 = {"name": "30 za 300", "type": "per_amount", "step": 300, "value": 30, "cap": 2400, "min_items": 1}
INST = {"tiers": [[300, 30000, 2 / 30]], "with_programs": True, "all_items_required": True}
DRYER = {"id": "dryer", "brand": "bosch", "categories": ["suszarka"], "scope": "per_item",
         "tiers": [[4999, 1000], [3999, 750], [3499, 600]]}


def cand(model, brand, price, base, programs=("wiel",), installments=True, store="euro"):
    return {"model": model, "brand": brand,
            "offers": {store: {"price": price, "base": base, "programs": list(programs), "installments": installments}}}


def store(policy="outside_program", max_codes=None, programs=None, inst=None):
    return {"name": "S", "codes_with_program": policy, "max_codes_per_order": max_codes,
            "programs": programs if programs is not None else {"wiel": WIEL}, "installments": inst}


class TierTest(unittest.TestCase):
    def test_threshold_is_inclusive(self):
        self.assertEqual(tier(4999, DRYER["tiers"]), 1000)
        self.assertEqual(tier(4998.99, DRYER["tiers"]), 750)
        self.assertEqual(tier(100, DRYER["tiers"]), 0)


class OrderOptionsTest(unittest.TestCase):
    def test_program_gives_cheapest_item_the_discount_at_prices_without_code(self):
        items = [("a", cand("A", "x", 4300, 4500)), ("b", cand("B", "x", 3800, 4200)),
                 ("c", cand("C", "x", 3900, 5000)), ("d", cand("D", "x", 4800, 4800)),
                 ("e", cand("E", "x", 1900, 2000, programs=()))]
        p = Problem(items, {"euro": store()}, [], installments=False)
        opts = {o.mode: o for o in p.options((0, 1, 2, 3, 4), "euro")}
        self.assertEqual(opts["wiel"].paid, [4500, 840.0, 5000, 4800, 1900])  # E keeps its code price
        self.assertEqual(opts["kody"].paid, [4300, 3800, 3900, 4800, 1900])

    def test_five_items_cheapest_for_one_zloty(self):
        items = [(c, cand(c, "x", 1000 + k, 1000 + k)) for k, c in enumerate("abcde")]
        p = Problem(items, {"euro": store()}, [], installments=False)
        wiel = [o for o in p.options(tuple(range(5)), "euro") if o.mode == "wiel"][0]
        self.assertEqual(wiel.paid[0], 1.0)

    def test_strict_store_drops_all_codes_with_program_and_allows_one_code_without(self):
        items = [("a", cand("A", "x", 900, 1000, store="me")), ("b", cand("B", "x", 1500, 2000, store="me"))]
        p = Problem(items, {"me": store("none", 1)}, [], installments=False)
        opts = {o.mode: o for o in p.options((0, 1), "me")}
        self.assertEqual(opts["kody"].paid, [1000, 1500])     # only the bigger code applies
        self.assertEqual(opts["wiel"].paid, [700.0, 2000])     # program at prices without code

    def test_amount_program_is_spread_proportionally(self):
        items = [("a", cand("A", "x", 2800, 3400, programs=("p30",))),
                 ("b", cand("B", "x", 1900, 2000, programs=("p30",)))]
        p = Problem(items, {"euro": store(programs={"p30": P30})}, [], installments=False)
        opt = [o for o in p.options((0, 1), "euro") if o.mode == "p30"][0]
        self.assertAlmostEqual(sum(opt.paid), 5400 - 540, places=2)
        self.assertAlmostEqual(opt.paid[0] / opt.paid[1], 3400 / 2000, places=3)

    def test_installments_need_every_item_eligible(self):
        items = [("a", cand("A", "x", 1000, 1000)), ("b", cand("B", "x", 1000, 1000, installments=False))]
        p = Problem(items, {"euro": store(inst=INST)}, [])
        self.assertEqual(p.options((0,), "euro")[0].refund, round(1000 * 2 / 30, 2))
        self.assertEqual(p.options((0, 1), "euro")[0].refund, 0)


class CashbackTest(unittest.TestCase):
    def test_cautious_mode_counts_instalment_refund_as_discount(self):
        items = [("suszarka", cand("D", "bosch", 5000, 5000, programs=()))]
        plain = Problem(items, {"euro": store(inst=INST)}, [DRYER]).solve(max_orders=1)[0]
        careful = Problem(items, {"euro": store(inst=INST)}, [DRYER], cautious=True).solve(max_orders=1)[0]
        self.assertEqual(plain.cashbacks["dryer"], 1000)
        self.assertEqual(careful.cashbacks["dryer"], 750)

    def test_per_order_sum_needs_min_items_in_one_order(self):
        cb = {"id": "h", "brand": "haier", "scope": "per_order_sum", "min_items": 2, "tiers": [[3800, 400]]}
        items = [("a", cand("A", "haier", 2000, 2000, programs=())), ("b", cand("B", "haier", 2000, 2000, programs=()))]
        p = Problem(items, {"euro": store(programs={})}, [cb], installments=False)
        best = p.solve(max_orders=2)[0]
        self.assertEqual(len(best.orders), 1)
        self.assertEqual(best.cashbacks, {"h": 400})


class DemoTest(unittest.TestCase):
    """The made-up example in przyklady/demo, run against the December 2026 promotions snapshot."""

    def setUp(self):
        self.plan = load_plan(os.path.join(ROOT, "przyklady", "demo", "plan.json"))

    def test_best_plan(self):
        ranking, *_ = run(self.plan)
        best = ranking[0][0]
        self.assertEqual(best.net, 16600.67)
        self.assertEqual([o.option.mode for o in best.orders], ["wiel", "wiel"])
        self.assertEqual(best.cashback_total, 1800)

    def test_fixed_hob_and_more_orders(self):
        fix = {"plyta": "PLYTA-A"}
        two, *_ = run(self.plan, fix=fix)
        three, *_ = run(self.plan, fix=fix, overrides={"max_orders": 3})
        self.assertEqual(two[0][0].net, 16618.0)
        self.assertEqual(three[0][0].net, 16546.67)

    def test_promotions_end(self):
        ranking, *_ = run(self.plan, overrides={"date": "2027-01-10"})
        best = ranking[0][0]
        self.assertEqual(best.refunds, 0)       # instalment offer ended 30.12
        self.assertEqual(best.cashback_total, 0)      # cashbacks ended 31.12


if __name__ == "__main__":
    unittest.main()
