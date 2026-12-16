"""CLI: python3 -m agdopt PLAN.json [opcje]"""
from __future__ import annotations

import argparse
import json
import sys
import time

from .model import load_plan, run
from .report import describe, summary_text, to_json


def kv(values):
    out = {}
    for v in values or []:
        if "=" not in v:
            raise SystemExit(f"Oczekiwano kategoria=fragment_modelu, dostałem {v!r}")
        k, m = v.split("=", 1)
        out[k] = m
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(prog="agdopt", description="Najtańszy podział zakupu AGD na zamówienia.")
    ap.add_argument("plan", help="plik planu (JSON), np. zakupy/plan.json")
    ap.add_argument("--max-zamowien", type=int, help="maksymalna liczba zamówień (domyślnie z planu)")
    ap.add_argument("--top", type=int, help="ile najlepszych zestawów pokazać")
    ap.add_argument("--fix", action="append", metavar="KAT=MODEL", help="tylko modele zawierające MODEL")
    ap.add_argument("--bez", action="append", metavar="KAT=MODEL", help="pomiń modele zawierające MODEL")
    ap.add_argument("--sklepy", help="tylko te sklepy, po przecinku, np. euro,me")
    ap.add_argument("--bez-rat", action="store_true", help="nie licz rat gratis")
    ap.add_argument("--ostroznie", action="store_true",
                    help="traktuj zwrot rat jak rabat przy progach cashbacku (regulaminy z „po dokonaniu zakupu”)")
    ap.add_argument("--bez-odbioru", action="store_true", help="pomiń oferty tylko z odbiorem w sklepie")
    ap.add_argument("--data", help="dzień zakupu (RRRR-MM-DD): wyłącza promocje, które wtedy nie działają")
    ap.add_argument("--json", metavar="PLIK", help="zapisz ranking jako JSON")
    a = ap.parse_args(argv)

    plan = load_plan(a.plan)
    overrides = {
        "max_orders": a.max_zamowien,
        "installments": False if a.bez_rat else None,
        "cautious": True if a.ostroznie else None,
        "allow_pickup": False if a.bez_odbioru else None,
        "date": a.data,
    }
    t0 = time.time()
    ranking, summary, stores, cashbacks = run(plan, kv(a.fix), kv(a.bez),
                                              a.sklepy.split(",") if a.sklepy else None, overrides)
    if not ranking:
        print("Brak rozwiązania: któraś pozycja nie ma oferty w dostępnych sklepach albo warunki się wykluczają.")
        return 1
    top = a.top or plan["settings"]["top"]
    s = dict(plan["settings"]); s.update({k: v for k, v in overrides.items() if v is not None})
    print(f"Zestawów: {len(ranking)}, czas {time.time() - t0:.1f} s. Maks. zamówień: {s['max_orders']}, "
          f"raty gratis: {'tak' if s['installments'] else 'nie'}, tryb ostrożny: {'tak' if s['cautious'] else 'nie'}"
          + (f", dzień zakupu: {s['date']}" if s.get("date") else "") + "\n")
    for rank, (r, items) in enumerate(ranking[:top], 1):
        print(describe(rank, r, items, stores, cashbacks))
        print()
    st = summary_text(summary)
    if st:
        print(st)
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump(to_json(ranking[:top], stores, cashbacks), f, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
