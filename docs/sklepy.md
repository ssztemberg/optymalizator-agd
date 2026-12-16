# Sklepy: jak liczą i co sprawdzić w koszyku

Stan wiedzy z listopada i grudnia 2026. Zasady się zmieniają: przy nowych zakupach sprawdź regulaminy jeszcze raz,
a zmiany dopisz tutaj.

## RTV Euro AGD (`euro`)

**Kody produktowe** („cena z kodem”, kafelek „TANIEJ Z KODEM”): naliczają się same. Zwykle obowiązują
do konkretnej daty i godziny (np. 24.12, 23:45). Maks. 3 sztuki tego samego produktu na kod.

**„Piąty produkt za 1 zł”** (kod koszykowy `WIEL`, program „Wielosztuki”):
- min. 2 **różne** produkty z kafelkiem programu w jednym zamówieniu;
- rabat dostaje tylko najtańszy: 2 szt. −30%, 3 szt. −55%, 4 szt. −80%, 5+ szt. za 1 zł;
- wszystkie produkty w grupie liczą się po cenie **bez kodu** (zasady stosowania kodów: produkty warunkujące
  kod koszykowy tracą kody produktowe);
- produkty spoza programu w tym samym zamówieniu zachowują kody, ale przy aktywnym kodzie koszykowym trzeba
  je zaznaczyć ręcznie w „Dostępne promocje i kody”;
- łączy się z ratami (regulamin IV.7);
- zwrot produktu warunkującego oznacza zwrot całego zestawu (zwrot samego produktu z rabatem nie);
- zakupy wielosztukowe nie są objęte „Zakupy bez obaw”.

**„30 zł za każde wydane 300 zł”** (kod koszykowy, np. `30ZA300151226`, 15–23.12.2026): od 1 produktu,
łączy się z ratami, nie łączy się z WIEL na tych samych produktach. Rabat jest rozłożony proporcjonalnie na produkty.

**Zasady stosowania kodów** (rozdz. II): w zamówieniu może być kilka kodów produktowych i kilka koszykowych,
ale na jednym produkcie działa tylko jeden.

**Raty gratis** (np. „2 raty gratis”, 30 rat 0%, 9–30.12.2026): każdy produkt w zamówieniu musi mieć kafelek.
Sklep spłaca raty jako zwrot, a paragon się nie zmienia. Limit kredytu ok. 30 000 zł. W listopadzie 2026 było
„3 raty gratis od 7 000 zł”.

**Dostawa**: duże AGD wożą technicy Euro, za darmo od 99 zł. **Bez usługi wniesienia produkt zostaje przed
budynkiem**, bez rozpakowania. Orientacyjne ceny usług (11.2026): wniesienie pralki lub suszarki 89,99 zł,
lodówki side-by-side 179,99 zł (z rozpakowaniem 199,99 zł), montaż słupka pralka+suszarka 299,99 zł.

**Do sprawdzenia w koszyku**:
1. Po zaznaczeniu WIEL: czy rabat spadł na właściwy produkt i czy suma zgadza się z planem.
2. Czy produkty spoza programu mają kody (zaznacz je ręcznie).
3. Przy płatności: raty z „2 raty gratis”, a nie inna oferta ratalna.
4. Usługi (wniesienie) nie mogą wyłączyć rat gratis ani programu: sprawdź po dodaniu.

## Media Expert (`me`)

- **Multirabaty** (piąty wybrany produkt za 1 zł, od 18.04.2025 do odwołania): te same progi co WIEL. Cytat
  z zasad: „Promocja nie łączy się z innymi promocjami, ani obniżkami cen związanymi z wykorzystaniem kodów
  rabatowych”. W zamówieniu z Multirabatami wszystko jest więc po cenie bez kodu.
- Kody na kartach: „Kod rabatowy nie łączy się z innymi kodami rabatowymi”. Model zakłada maks. 1 kod na zamówienie.
- Raty: pralki, suszarki i zmywarki często mają tylko „50 rat 0%” bez gratisu. Model zakłada (ostrożnie),
  że raty gratis nie łączą się z Multirabatami.
- „Dostępny w wybranych sklepach” oznacza odbiór osobisty, często końcówkę serii albo egzemplarz z ekspozycji.
- Akcje sezonowe, np. Electrolux Days (−45/65/85%, 5. za 1 zł) albo „67 zł za każde 500 zł”, mają osobne zasady łączenia.

## MediaMarkt (`mm`)

- Obniżki są zwykle wpisane w cenę (bez kodów).
- Akcje warunkowe (Electrolux Days, „70 zł za każde 500 zł”, zestawy) nie łączą się ze sobą. Trzeba wybrać jedną.
- Cashback Haier w MM nie działa (tylko Euro i ME).

## Ograniczenia modelu

- **Jeden kod koszykowy na zamówienie.** Euro dopuszcza kilka kodów koszykowych na różnych produktach (np. WIEL
  na czterech, „30 za 300” na piątym), ale solver tego nie liczy. Podpowiedz użytkownikowi, żeby spróbował
  w koszyku i porównał sumę z planem: jeśli spadnie, zostawić.
- Media Expert liczony ostrożnie: program bez kodów, maks. 1 kod bez programu, raty gratis bez programu.
- Usługi (wniesienie, montaż) i ich wpływ na raty nie są liczone.
- Gratisy rzeczowe (np. odkurzacz do zestawu), przedłużone gwarancje i bony na kolejne zakupy nie są liczone:
  asystent opisuje je obok wyniku, a użytkownik decyduje, ile są dla niego warte.
- Cashbacki „min. 2 urządzenia”: liczone w obrębie jednego zamówienia (`per_order_sum`), chyba że regulamin
  wyraźnie dopuszcza kilka dowodów zakupu.
