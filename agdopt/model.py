"""Loading a shopping plan and its promotions, and running the solver over every combination of candidates."""
from __future__ import annotations

import itertools
import json
import os
from datetime import date

from .solver import Problem

PLAN_DEFAULTS = {"max_orders": 4, "waves": [1], "installments": True, "cautious": False,
                 "allow_pickup": True, "top": 5, "date": None}


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def load_plan(path):
    plan = load_json(path)
    promo = plan.get("promotions")
    if isinstance(promo, str):
        p = promo if os.path.isabs(promo) else os.path.join(os.path.dirname(os.path.abspath(path)), promo)
        if not os.path.exists(p):  # also accept a path relative to the repository root
            p = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), promo)
        plan["promotions"] = load_json(p)
    settings = dict(PLAN_DEFAULTS)
    settings.update(plan.get("settings") or {})
    if not settings.get("date"):  # promotions are filtered by the purchase day; default: today
        settings["date"] = date.today().isoformat()
    plan["settings"] = settings
    return plan


def active(entry, on):
    """Is a promotion valid on day `on` (ISO date string)? Entries without dates are always active."""
    if not on:
        return True
    d = date.fromisoformat(on)
    if entry.get("from") and d < date.fromisoformat(entry["from"]):
        return False
    if entry.get("until") and d > date.fromisoformat(entry["until"]):
        return False
    return True


def promotions_on(promotions, on):
    """Copy of the promotions with everything that is not valid on day `on` removed."""
    stores = {}
    for sid, st in promotions["stores"].items():
        st = dict(st)
        st["programs"] = {k: v for k, v in (st.get("programs") or {}).items() if active(v, on)}
        if st.get("installments") and not active(st["installments"], on):
            st["installments"] = None
        stores[sid] = st
    cashbacks = [c for c in promotions.get("cashbacks", []) if active(c, on)]
    return stores, cashbacks


def check_constraints(items, constraints):
    d = dict(items)
    for c in constraints or []:
        kind = c.get("type")
        cats = c.get("categories", [])
        if kind == "same_brand":
            brands = {d[k]["brand"].lower() for k in cats if k in d}
            if len(brands) > 1:
                return False
        else:
            raise ValueError(f"unknown constraint type {kind!r}")
    return True


def filter_categories(categories, fix=None, exclude=None, stores=None):
    """fix / exclude: {category: substring of model}. stores: limit offers to these store ids."""
    out = {}
    for cat, cands in categories.items():
        lst = []
        for c in cands:
            if fix and cat in fix and fix[cat].lower() not in c["model"].lower():
                continue
            if exclude and cat in exclude and exclude[cat].lower() in c["model"].lower():
                continue
            if stores:
                c = dict(c, offers={s: o for s, o in c["offers"].items() if s in stores})
                if not c["offers"]:
                    continue
            lst.append(c)
        out[cat] = lst
    return out


def run(plan, fix=None, exclude=None, only_stores=None, overrides=None):
    """Returns (ranking, per-category summary). ranking = [(Result, items)] sorted by net cost."""
    s = dict(plan["settings"])
    s.update({k: v for k, v in (overrides or {}).items() if v is not None})
    stores, cashbacks = promotions_on(plan["promotions"], s.get("date"))
    stores = {k: v for k, v in stores.items() if not only_stores or k in only_stores}
    cats = filter_categories(plan["categories"], fix, exclude, only_stores)
    empty = [k for k, v in cats.items() if not v]
    if empty:
        raise SystemExit(f"Brak kandydatów w kategoriach: {', '.join(empty)} (sprawdź --fix, --bez, --sklepy i dane).")
    names = list(cats)
    ranking = []
    for combo in itertools.product(*[cats[k] for k in names]):
        items = list(zip(names, combo))
        if not check_constraints(items, plan.get("constraints")):
            continue
        p = Problem(items, stores, cashbacks, installments=s["installments"], cautious=s["cautious"],
                    allow_pickup=s["allow_pickup"])
        res = p.solve(max_orders=s["max_orders"], waves=tuple(s["waves"]), keep=1)
        if res:
            ranking.append((res[0], items))
    ranking.sort(key=lambda x: (x[0].net, len(x[0].orders)))
    summary = {}
    for cat in names:
        best = {}
        for r, items in ranking:
            best.setdefault(dict(items)[cat]["model"], r.net)
        summary[cat] = best
    return ranking, summary, stores, cashbacks
