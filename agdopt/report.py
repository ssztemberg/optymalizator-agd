"""Polish, human-readable and JSON output of the ranking."""
from __future__ import annotations


def zl(x: float) -> str:
    s = f"{x:,.2f}".replace(",", " ").replace(".", ",")
    return s[:-3] if s.endswith(",00") else s


def mode_name(store_cfg, option):
    if option.mode == "kody":
        return "ceny z kodami produktowymi"
    prog = (store_cfg.get("programs") or {}).get(option.mode, {})
    return f"{prog.get('name', option.mode)}, {option.count} szt. w programie"


def describe(rank, result, items, stores, cashbacks):
    cb_names = {c["id"]: c.get("name", c["id"]) for c in cashbacks}
    lines = [f"=== #{rank}  KOSZT KOŃCOWY {zl(result.net)} zł  "
             f"(na paragonach {zl(result.paid)} zł, zwrot rat {zl(result.refunds)} zł, "
             f"cashbacki {zl(result.cashback_total)} zł) ==="]
    for j, o in enumerate(result.orders, 1):
        st = stores[o.store]
        rt = f" + raty gratis: zwrot ok. {zl(o.option.refund)} zł (kredyt {zl(sum(o.option.paid))} zł)" \
            if o.option.refund else ""
        wave = f", fala {o.wave}" if len({x.wave for x in result.orders}) > 1 else ""
        lines.append(f"  Zamówienie {j}: {st.get('name', o.store)}{wave}. Tryb: {mode_name(st, o.option)}{rt}")
        for i, p in zip(o.items, o.option.paid):
            cat, c = items[i]
            off = c["offers"][o.store]
            base = off.get("base") or off["price"]
            progs = ",".join(off.get("programs") or []) or "-"
            pk = "  (TYLKO ODBIÓR W SKLEPIE)" if off.get("pickup_only") else ""
            lines.append(f"    {cat:12s} {c['brand'].title():11s} {c['model']:16s} z kodem {zl(off['price']):>9s} | "
                         f"bez kodu {zl(base):>9s} -> płacisz {zl(p):>9s}  [{progs}]{pk}")
    if result.cashbacks:
        lines.append("  Cashbacki: " + ", ".join(f"{cb_names.get(k, k)} {zl(v)} zł" for k, v in result.cashbacks.items()))
    return "\n".join(lines)


def summary_text(summary):
    lines = []
    for cat, best in summary.items():
        if len(best) < 2:
            continue
        lines.append(f"--- najlepszy koszt końcowy z danym modelem: {cat}")
        for model, net in sorted(best.items(), key=lambda x: x[1]):
            lines.append(f"    {model:30s} {zl(net):>12s} zł")
    return "\n".join(lines)


def to_json(ranking, stores, cashbacks):
    out = []
    for r, items in ranking:
        out.append({
            "net": r.net, "paid": r.paid, "installment_refunds": r.refunds, "cashbacks": r.cashbacks,
            "models": {cat: c["model"] for cat, c in items},
            "orders": [{
                "store": o.store, "wave": o.wave, "mode": o.option.mode, "installment_refund": o.option.refund,
                "total": round(sum(o.option.paid), 2),
                "items": [{"category": items[i][0], "model": items[i][1]["model"], "paid": p,
                           "url": items[i][1]["offers"][o.store].get("url"),
                           "code": items[i][1]["offers"][o.store].get("code")}
                          for i, p in zip(o.items, o.option.paid)],
            } for o in r.orders],
        })
    return out
