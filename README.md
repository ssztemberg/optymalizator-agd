# Optymalizator zakupów AGD (nieoficjalny)

Zestaw dla [Claude Code](https://claude.com/claude-code), w terminalu albo w aplikacji Claude na komputerze.
Asystent dobiera modele lodówki, pralki, suszarki, zmywarki czy piekarnika, zbiera ceny w RTV Euro AGD,
Media Expert i MediaMarkt przez Twoją przeglądarkę, szuka promocji sklepów i producentów, a potem liczy,
jak podzielić zakup na zamówienia, żeby wyszło najtaniej. Bierze pod uwagę kody, „piąty produkt za 1 zł”,
akcje kwotowe, raty gratis i cashbacki producentów. Na końcu dostajesz listę, co dokładnie wyklikać.

```
Ty:      Kupuję AGD do domu: lodówka side-by-side, pralka z autodozowaniem i suszarka tej samej marki,
         zmywarka 60 cm do zabudowy, piekarnik z mikrofalą, płyta indukcyjna. Raty mogą być, najwyżej
         2 dostawy. Sprawdź też promocje Electroluxa. Znajdź najtańszy sposób.
Claude:  […] Najtaniej: 2 zamówienia w RTV Euro AGD, w każdym „piąty produkt za 1 zł” na 3 sztuki.
         Na paragonach 19 715 zł, po zwrocie rat gratis i trzech cashbackach producentów 16 601 zł.
         Płyta Siemensa zamiast Electroluxa: w zestawie kosztuje 1 125 zł i dobija zakupy Siemensa
         do progu 600 zł zwrotu. Wariant z płytą Electroluxa wychodzi tylko 17 zł drożej […]
         Co wyklikać: […]   Po dostawie zgłoś zwroty: […]
```

Liczby pochodzą z [przykładu na zmyślonych modelach i cenach](przyklady/demo/wynik.txt).

> **To projekt nieoficjalny.** Nie jest powiązany z żadnym sklepem ani producentem. Ceny i promocje zmieniają się
> codziennie, a regulaminy bywają nieoczywiste: przed zapłatą zawsze sprawdź sumę w koszyku. Wyliczenia to nie
> porada finansowa.

## Co robi

- **Dobiera kandydatów** do Twoich wymagań i pokazuje różnice: starszy czy nowszy model, kolor wariantu,
  głośność, zużycie prądu, zawiasy, wymiary.
- **Zbiera ceny**: cenę bez kodu i z kodem, kafelki promocji, raty gratis, dostępność z dostawą.
- **Czyta regulaminy** cashbacków i pilnuje progów, terminów i wymagań (paragon bez NIP, opinia z hasztagiem,
  tabliczka znamionowa).
- **Liczy najtańszy podział** na zamówienia i sklepy. Sprawdza każdy podział i każdy tryb rabatu, także warianty
  z ograniczoną liczbą dostaw.
- **Daje listę do wyklikania**: linki, co zaznaczyć w koszyku, jaka ma wyjść suma, jaką płatność wybrać,
  a po zakupie gdzie i do kiedy zgłosić zwroty.

Czego **nie** robi: nie dodaje do koszyka, nie loguje się, nie składa zamówień i nie płaci. To robisz Ty.

## Start: jeden prompt

Otwórz Claude Code: w terminalu (`claude --chrome`) albo w aplikacji Claude na komputerze, w zakładce **Code**.
Wklej ten prompt, zmieniając ostatnie dwie linijki na swoje zakupy:

```text
Pomóż mi kupić AGD jak najtaniej z pomocą projektu https://github.com/ssztemberg/optymalizator-agd.
Sklonuj go do folderu optymalizator-agd w moim katalogu domowym (jeśli już tam jest, zrób git pull),
przeczytaj jego CLAUDE.md i działaj według niego, pracując w tym folderze.

Kupuję: lodówkę side-by-side do 91 cm, pralkę z autodozowaniem i suszarkę tej samej marki,
zmywarkę 60 cm do zabudowy, białą płytę indukcyjną.
Raty 0%: tak. Najwyżej 2 dostawy.
```

To wszystko. Asystent sam pobierze projekt i sprawdzi, czy masz Pythona i połączone Claude in Chrome
(jeśli czegoś brakuje, powie, co zrobić). Potem dopyta o brakujące wymagania, zaproponuje modele, zbierze ceny
w Twojej przeglądarce, policzy warianty i rozpisze, co dokładnie wyklikać.

Promocje sprawdza sam: akcje w sklepach, cashbacki i akcje producentów marek, które są wśród kandydatów.
Jeśli zależy Ci na konkretnej marce albo akcji, dopisz to do promptu, np. „sprawdź też promocje Electroluxa”.
Przy kolejnym zakupie wklej ten sam prompt: `git pull` dociągnie aktualne pliki promocji.

Przy pierwszym wejściu na stronę sklepu rozszerzenie Claude in Chrome zapyta o zgodę na tę witrynę. Twoje dane
(wymagania, plan) zostają u Ciebie w folderze `zakupy/`, który nie jest wysyłany do gita.

### Wymagania

- **Claude Code**: w terminalu albo w aplikacji Claude na komputerze (Mac, Windows), zakładka **Code**. Zwykły
  czat i wersja w przeglądarce (claude.ai) nie wystarczą, bo asystent musi uruchamiać polecenia na Twoim komputerze.
- **Rozszerzenie [Claude in Chrome](https://claude.com/chrome)** (płatne plany Claude). Bez niego asystent nie
  zbierze cen, bo strony sklepów działają tylko w zwykłej przeglądarce. Włączanie:
  - w terminalu: `claude --chrome` albo w trakcie rozmowy `/chrome`;
  - w aplikacji Claude: Settings → Connectors → Claude in Chrome → Configure, włącz i zainstaluj rozszerzenie.
    Potem włącz Claude in Chrome w menu łączników w danej rozmowie: domyślnie jest wyłączone w każdej nowej.
- git i Python 3.9+, bez dodatkowych pakietów. Na Linuksie zwykle już są. Na macOS, jeśli ich nie ma,
  `xcode-select --install` instaluje oba.

## Jak to działa

```mermaid
flowchart LR
    U[Ty] <--> C[Claude Code<br/>+ CLAUDE.md]
    C <-- "Claude in Chrome" --> S[strony sklepów<br/>i producentów]
    C --> P[zakupy/plan.json]
    P --> O[python3 -m agdopt]
    O --> C
```

1. Asystent zapisuje kandydatów i oferty w `zakupy/plan.json` ([format](docs/format-danych.md)).
2. Zasady sklepów i cashbacków są w datowanym pliku z `promocje/` (np. [2026-12-16](promocje/2026-12-16.json)).
3. Solver (`agdopt`) przegląda każdy zestaw kandydatów, każdy podział na zamówienia i sklepy oraz każdy tryb
   rabatu w zamówieniu i zwraca ranking z kosztem końcowym: paragony minus zwrot rat minus cashbacki.

## Ręcznie

```bash
git clone https://github.com/ssztemberg/optymalizator-agd.git && cd optymalizator-agd
claude --chrome                                                       # w folderze projektu działa też skrót /agd <zakupy>

python3 -m agdopt przyklady/demo/plan.json                           # przykład na zmyślonych danych
python3 -m agdopt przyklady/demo/plan.json --max-zamowien 3
python3 -m agdopt przyklady/demo/plan.json --fix plyta=PLYTA-A
python3 -m agdopt zakupy/plan.json --ostroznie --json zakupy/wynik.json
python3 -m unittest
```

Opcje: `--max-zamowien N`, `--top N`, `--fix KAT=MODEL`, `--bez KAT=MODEL`, `--sklepy euro,me`, `--bez-rat`,
`--ostroznie` (zwrot rat traktowany jak rabat przy progach cashbacku), `--bez-odbioru`, `--data RRRR-MM-DD`,
`--json PLIK`. Wynik przykładu: [przyklady/demo/wynik.txt](przyklady/demo/wynik.txt).

## Co liczy model

- Kody produktowe kontra ceny bez kodu, z zasadami łączenia danego sklepu.
- Programy wielosztukowe: najtańszy produkt −30/−55/−80%, od 5 sztuk za 1 zł (Euro, Media Expert, akcje marek).
- Akcje kwotowe („30 zł za każde 300 zł”), rozkładane proporcjonalnie jak na paragonie.
- Raty gratis: zwrot rat według kwoty kredytu, z warunkiem „każdy produkt z kafelkiem”.
- Cashbacki: od ceny pojedynczego urządzenia, od sumy zamówienia albo od sumy zakupów w 30 dniach, z progami
  i listą marek, kategorii, modeli i sklepów.

Czego nie liczy i co wtedy sprawdzić w koszyku: [docs/sklepy.md](docs/sklepy.md#ograniczenia-modelu).
Pułapki cashbacków i kalendarz akcji z poprzednich lat: [docs/cashbacki.md](docs/cashbacki.md).

## Struktura

```
CLAUDE.md                  procedura dla asystenta: wywiad, kandydaci, promocje, ceny, liczenie, lista kroków
agdopt/                    solver i CLI (biblioteka standardowa Pythona)
promocje/                  datowane migawki zasad sklepów i cashbacków
przyklady/demo/            przykład na zmyślonych modelach i cenach
docs/                      sklepy, cashbacki, format danych, zbieranie cen w Chrome
tests/                     testy solvera i przykładu
zakupy/                    Twoje dane (poza gitem)
```

## Współtworzenie

Promocje się zmieniają, więc najcenniejsze są aktualne pliki w `promocje/` i nowa wiedza o zasadach sklepów
w `docs/`. Starych migawek nie zmieniaj, tylko dodaj nową z datą. Zmiana w solverze potrzebuje testu,
a `python3 -m unittest` musi przechodzić.

## Licencja

MIT
