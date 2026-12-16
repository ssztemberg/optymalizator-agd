# Format danych

Dwa pliki JSON: **plan** (co kupujesz i gdzie to jest) i **promocje** (jak liczą sklepy i producenci).
Przykład: `przyklady/demo/plan.json` + `promocje/2026-12-16.json`.

## Plan (`zakupy/plan.json`)

```json
{
 "promotions": "promocje/2026-12-16.json",
 "settings": {"max_orders": 2, "waves": [1], "installments": true, "cautious": false,
              "allow_pickup": true, "top": 5, "date": "2026-12-16"},
 "constraints": [{"type": "same_brand", "categories": ["pralka", "suszarka"]}],
 "categories": {
  "suszarka": [
   {"model": "SUSZARKA-A", "brand": "bosch",
    "offers": {"euro": {"price": 3900, "base": 5000, "programs": ["wiel", "30za300"], "installments": true,
                        "code": "KOD123", "url": "https://www.euro.com.pl/...", "checked": "2026-12-16"}}}
  ]
 }
}
```

- `promotions`: ścieżka do pliku promocji, względem planu albo katalogu repozytorium.
- `settings`:
  - `max_orders`: maksymalna liczba zamówień (każde to osobna dostawa i osobny wniosek ratalny).
  - `waves`: fale zakupów oddalone o ponad 30 dni (np. `[1, 2]`). Ma znaczenie dla cashbacków liczonych od sumy
    „jednego zakupu” (zakupy w 30 dniach). Zwykle `[1]`.
  - `installments`: czy liczyć raty gratis.
  - `cautious`: tryb ostrożny: zwrot rat obniża cenę liczoną do progu cashbacku (dla regulaminów, które liczą
    rabaty „także po zakupie”).
  - `allow_pickup`: czy dopuszczać oferty tylko z odbiorem w sklepie.
  - `date`: dzień zakupu (RRRR-MM-DD). Promocje, które wtedy nie działają, są pomijane. Domyślnie dziś.
- `constraints`: `same_brand` (wszystkie wymienione kategorie tej samej marki).
- `categories`: kategoria → lista kandydatów. Nazwy kategorii, których używają cashbacki w plikach promocji:
  `lodowka`, `pralka`, `suszarka`, `pralkosuszarka`, `zmywarka`, `piekarnik`, `piekarnik_mw` (piekarnik
  z mikrofalą), `mikrofala`, `plyta`, `okap`, `szuflada`.
- Kandydat: `model`, `brand` (małymi literami, tak jak w cashbackach), `offers`: sklep → oferta.
  Opcjonalnie `no_cashback: true` (np. model spoza listy akcji).
- Oferta:
  - `price`: cena z kodem produktowym (albo zwykła cena, jeśli kodu nie ma),
  - `base`: cena bez kodu (od niej liczą się programy wielosztukowe w Euro i ME),
  - `programs`: identyfikatory programów sklepu z pliku promocji, które produkt ma na kafelkach,
  - `installments`: czy produkt ma raty gratis,
  - `pickup_only`: tylko odbiór w sklepie,
  - informacyjnie: `code`, `url`, `checked`.

## Promocje (`promocje/RRRR-MM-DD.json`)

```json
{
 "checked": "2026-12-16",
 "stores": {
  "euro": {
   "name": "RTV Euro AGD",
   "codes_with_program": "outside_program",
   "max_codes_per_order": null,
   "programs": {
    "wiel": {"name": "Piąty produkt za 1 zł", "type": "cheapest", "discounts": {"2": 0.3, "3": 0.55, "4": 0.8},
             "fixed_price_from": 5, "fixed_price": 1.0, "min_items": 2, "from": "2026-05-29", "until": null},
    "30za300": {"name": "30 zł za każde 300 zł", "type": "per_amount", "step": 300, "value": 30, "cap": 2400,
                "min_items": 1, "from": "2026-12-15", "until": "2026-12-23"}
   },
   "installments": {"tiers": [[300, 30000, 0.0666667]], "with_programs": true, "all_items_required": true,
                    "until": "2026-12-30"}
  }
 },
 "cashbacks": [
  {"id": "bosch-suszarki", "name": "...", "brand": "bosch", "categories": ["suszarka"], "scope": "per_item",
   "tiers": [[4999, 1000], [3999, 750]], "from": "2026-10-01", "until": "2026-12-31"}
 ]
}
```

### Sklep

- `codes_with_program`: co się dzieje z kodami produktowymi w zamówieniu z programem:
  - `outside_program`: produkty z programu płacą cenę bez kodu, pozostałe zachowują kody (Euro),
  - `none`: w zamówieniu z programem wszystko po cenie bez kodu (Media Expert, MediaMarkt).
- `max_codes_per_order`: ile kodów produktowych działa w zamówieniu bez programu (`null` = wszystkie; ME: `1`).
- `programs`: jeden program na zamówienie. Typy:
  - `cheapest`: rabat na najtańszy produkt programu; `discounts` według liczby sztuk; od `fixed_price_from`
    sztuk najtańszy kosztuje `fixed_price`.
  - `per_amount`: `value` zł za każde pełne `step` zł wartości produktów programu, maks. `cap`; rabat rozkłada się
    proporcjonalnie na produkty (tak liczą paragony).
- `installments`: raty gratis. `tiers`: `[od, do, stopa_zwrotu]` według kwoty kredytu (2 z 30 rat = 0,0667);
  `with_programs`: czy łączą się z programem; `all_items_required`: każdy produkt musi mieć raty gratis.
- `from` / `until` w programach i ratach: okres ważności (ISO, włącznie). `null` = bez końca.

### Cashback

- `scope`:
  - `per_item`: próg liczony osobno dla każdego urządzenia (np. Bosch suszarki),
  - `per_order_sum`: suma w jednym zamówieniu (tryb ostrożny dla akcji „min. 2 urządzenia na jednym dowodzie”),
  - `per_wave_sum`: suma wszystkich zamówień w jednej fali (akcje „zakupy w 30 dniach = jeden zakup”).
- Zawężenia: `brand`, `categories`, `models` (fragmenty nazw), `stores` (gdzie akcja działa), `min_items`.
- `tiers`: `[próg, premia]`, próg włącznie. `margin`: zapas odejmowany od sumy przed sprawdzeniem progu.
- Informacyjnie: `register`, `requires`, `price_rule`, `url`, `pool`.
