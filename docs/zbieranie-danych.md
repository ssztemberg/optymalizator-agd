# Zbieranie cen przez Claude in Chrome

Zasada: otwórz **jedną** kartę danego sklepu (dowolną stronę produktu), a kolejne produkty pobieraj z niej
przez `fetch` i `DOMParser`. Tak jest szybciej i ciszej niż klikanie, a zapytania idą z przeglądarki
użytkownika, tak jak przy zwykłym przeglądaniu. Kilka–kilkanaście zapytań na raz, bez pętli po setkach stron.

Ograniczenia narzędzia JavaScript:
- Długi wynik jest ucinany (ok. 1–2 tys. znaków). Zwracaj zwięzły JSON albo dziel wynik na części.
- Wynik z adresami zawierającymi parametry (`?x=y`) bywa blokowany. Usuń je przed zwróceniem: `.replace(/\?[^"\s]*/g,'')`.
- Nie używaj w kodzie `\uXXXX` dla zwykłych znaków (np. `/`). Pisz sam znak albo `\x2F`.
- Przejście na inną stronę w karcie czyści `window.*`. Po nawigacji zdefiniuj funkcje od nowa.

Nigdy nie klikaj „Dodaj do koszyka”, nie loguj się i nie wypełniaj formularzy.

## RTV Euro AGD

Dane karty produktu siedzą w `<script id="ng-state">` (stan aplikacji Angular). Przepis sprawdzony 16.12.2026:

```js
window.__eu = function (t) {
  const i = t.indexOf('"prices":{"mainPrice"');
  const s = t.slice(Math.max(0, i - 3000), i + 8000);
  const g = re => { const m = s.match(re); return m ? m[1] : null; };
  const titles = [...new Set([...s.matchAll(/"promotionType":\{"name":"[^"]*"[^}]*\},"title":"([^"]{0,60})"/g)].map(m => m[1]))];
  const codes = [...new Set([...t.matchAll(/"voucherCode":"([^"]+)"/g)].map(m => m[1]))].slice(0, 3);
  const da = t.match(/"deliveryAvailability":\{(.{0,700})/);
  const delivery = da ? [...da[1].matchAll(/"(\w+)DeliveryAvailability":\{"code":"(\w+)"/g)].map(m => m[1] + '=' + m[2]).join(' ') : null;
  return { base: +g(/"mainPrice":([\d.]+)/), price: +(g(/"voucherDiscountedPrice":([\d.]+)/) || g(/"mainPrice":([\d.]+)/)), codes, titles, delivery };
};
const out = {};
for (const [k, u] of Object.entries({ lodowka: '/lodowki/....bhtml', pralka: '/pralki/....bhtml' })) {
  const h = await fetch(u).then(r => r.text());
  const t = new DOMParser().parseFromString(h, 'text/html').querySelector('script#ng-state').textContent;
  out[k] = __eu(t);
}
JSON.stringify(out);
```

- `base` = cena bez kodu, `price` = cena z kodem.
- `titles` = kafelki promocji. Na ich podstawie ustawiasz flagi oferty: „Piąty produkt za 1 zł!” → `wiel`,
  „30 zł za każde wydane 300 zł” → `30za300`, „2 raty gratis!” → `installments: true`, „Do 1000 zł zwrotu”
  → cashback producenta.
- `codes`: pierwsze kody na stronie. Kod produktu jest zwykle pierwszy, ale strona zawiera też kody produktów
  polecanych: przy wątpliwościach sprawdź wizualnie.
- `delivery`: `home=FOR_TOMORROW` itp.; `UNAVAILABLE` w `shop` oznacza brak odbioru w sklepie.
- Adres karty po modelu: listing marki w kategorii zawiera linki, np. `fetch('/suszarki,_Bosch.bhtml')`,
  a potem regex z kodem modelu małymi literami: `/\/suszarki\/[a-z0-9-]*KOD-MODELU[a-z0-9-]*\.bhtml/i`.
- Regulamin dostaw i FAQ: `/cms/darmowy-transport.bhtml`.

## Media Expert

Cena bez kodu jest w JSON-LD (`Product.offers.price`), a cena z kodem w tekście „Cena z kodem: KOD 1 897 95 zł”.
Przepis sprawdzony 16.12.2026:

```js
window.__me = async function (path) {
  const h = await fetch(path).then(r => r.text());
  const d = new DOMParser().parseFromString(h, 'text/html');
  const ld = [...d.querySelectorAll('script[type="application/ld+json"]')]
    .map(s => { try { return JSON.parse(s.textContent); } catch (e) { return null; } })
    .filter(Boolean).flatMap(x => Array.isArray(x) ? x : (x['@graph'] || [x]));
  const prod = ld.find(x => x['@type'] === 'Product') || {};
  const off = Array.isArray(prod.offers) ? prod.offers[0] : (prod.offers || {});
  const tx = d.body.textContent.replace(/\s+/g, ' ');
  const m = tx.match(/Cena z kodem: (\S+) (\d[\d ]*?) (\d\d) zł/);
  const alts = [...d.querySelectorAll('img[alt]')].map(i => i.alt);
  return {
    name: prod.name, base: Number(off.price), inStock: /InStock/.test(off.availability || ''),
    code: m && m[1], price: m ? Number(m[2].replace(/ /g, '') + '.' + m[3]) : Number(off.price),
    codeUntil: (tx.match(/Cena z kodem obowiązuje do (\d\d\.\d\d\.\d{4})/) || [])[1],
    multirabaty: /Multirabaty! Piąty wybrany produkt/.test(tx) || alts.some(a => /Piąty wybrany produkt za 1/.test(a)),
    ratyGratis: alts.some(a => /raty gratis/i.test(a)),
    pickupOnly: /dostępny w wybranych sklepach/i.test(tx),
  };
};
JSON.stringify(await __me('/agd-do-zabudowy/plyty-do-zabudowy/...'));  // ścieżka karty produktu
```

- Wyszukiwanie po modelu: `/search?query%5Bquerystring%5D=MODEL`. Przy jednym trafieniu przekierowuje na kartę,
  a przy braku modelu potrafi pokazać **inny, podobny** model: zawsze porównaj nazwę.
- Kafelki cashbacku producenta widać na liście wyników (np. „Kup suszarkę i zyskaj nawet 1000 zł zwrotu”).

## MediaMarkt

Karta produktu ładuje się dynamicznie. Najpewniej: nawigacja na kartę, odczekanie ok. 2,5 s i odczyt
`document.body.innerText` od „Strona główna” (nazwa, cena, plakietki promocji). Akcje (Electrolux Days,
„70 zł za 500 zł”) mają osobne strony `/pl/specials/...` z regulaminami i listami produktów.

## Strony producentów (specyfikacje, porównania wariantów)

Bosch i Siemens (`bosch-home.pl`, `siemens-home.bsh-group.com/pl`): pełna specyfikacja jest w największym
skrypcie strony jako pary `"name":"…","value":"…"`. Przepis do porównywania wariantów (różnice parametr po parametrze):

```js
window.__spec = async function (url) {
  const h = await fetch(url).then(r => r.text());
  const d = new DOMParser().parseFromString(h, 'text/html');
  const t = [...d.scripts].map(x => x.textContent).sort((a, b) => b.length - a.length)[0].replace(/\\"/g, '"');
  const spec = {}, feat = [];
  for (const m of t.matchAll(/"name":"([^"]{2,200})","value":"([^"]{0,400})"/g)) {
    const k = m[1].replace(/\\\\n\s*/g, '').trim();
    if (m[2].length <= 90) { if (!(k in spec)) spec[k] = m[2]; } else if (!feat.includes(k)) feat.push(k);
  }
  return { title: d.title, spec, feat };
};
// różnice: klucze, w których spec[A] !== spec[B]
```

Kluczowe pola: „Dominujący kolor produktu”, „Zawiasy”, „Wymiary urządzenia”, „Głębokość urządzenia przy drzwiach
otwartych”, „Poziom hałasu”, „Klasa efektywności energetycznej”, „Masa netto”.

Daty premier: EPREL (karta UE: „wprowadzony do obrotu od…”) i artykuły branżowe (np. agdmaniak.pl, data publikacji
w `<time datetime>`).
