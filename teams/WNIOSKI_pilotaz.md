# Pilotaż tablicy konwersji — wnioski (2026-12-08)

Dwa słowniki przeprowadzone przez `tools/conversion_table.py` (słownictwo 0.2.0, silnik konwertera 1.3).
Wszystkie liczby z uruchomień narzędzia; przypisanie pojęć jest mechaniczne.

## 1. Nasz słownik v1.7 na opisach Praga + Wawer + Rembertów 2023–2026 (3349 opisów)

| frazy w opisach (33 589) | udział |
|---|---|
| brzmienie ze słownika | 56% |
| brzmienie ze słownika z dopisanym parametrem („asymetryczna 2m S”) | 28% |
| pojęcie rozpoznane przez silnik (spoza słownika) | 10% |
| bez słownika i bez pojęcia | 6% |

Słownik pokrywa opisy w 84%, więc przenosi nawyki zespołu. Słabością jest rdzeń pojęć: tylko 255 z 542 fraz słownika ma
pojęcie OpenVTA, a 124 literę A–K. Najczęściej używane frazy bez pojęcia (`ekolabynet_v1_7/systematyka.md`, §5) układają się
w kilka grup:

- **konkurencja (litera C, brak pojęcia w rdzeniu):** „asymetryczna” (1526 opisów), „rośnie w zwarciu” (704), „pod koroną drzewa
  sąsiedniego” (422), „drzewostan lokalnie przegęszczony” (342), „w częściowym zwarciu” (282), „kolizja z drzewem sąsiednim”,
  „osadzona wysoko”, „jednostronna”;
- **witalność (E, poza „ażurową”):** „szczątkowa” (301), „zamiera” (259), „drzewo osłabione” (181), „przyrosty karłowate” (148),
  „drzewo zaczyna zamierać”, „przyrosty słabe”, „zamiera od wierzchołka”, „część przewodników zamiera”;
- **odpowiedź drzewa:** „odrosty z pnia” (417), „koronę tworzą odrosty”, „odrosty u podstawy”;
- **forma i defekty pokroju (H):** „deformacje przewodnika” (295), „deformacje pnia”, „krzywizna wielostronna pnia”, „forma naturalna”;
- **stanowisko:** „strefa korzeniowa ograniczona” (1239), „bez ograniczeń” (379), nawierzchnie, cokół ogrodzenia, fundament budynku;
- **pomiar korony:** „korona na wysokości §m” (2640) — wysokość osadzenia korony, wartość, nie objaw.

## 2. Bródno 2020: słownik UMGD 22.10 i litery zespołu (2406 drzew bez K)

Tablica konwersji 193 fraz UMGD: silnik znajduje pojęcie w 49, ta sama litera co w UMGD w 27 ze 170 fraz z literą.
Na poziomie drzewa litery z pojęć OpenVTA (obecność, bez krotności) a litery zespołu:

| litera | oś | zespół | z pojęć | czułość | precyzja |
|---|---|---|---|---|---|
| B | — | 71 | 0 | 0,00 | — |
| C | — | 979 | 0 | 0,00 | — |
| D | M | 99 | 43 | 0,43 | 1,00 |
| E | V | 661 | 408 | 0,25 | 0,40 |
| F | V | 345 | 794 | 0,99 | 0,43 |
| G | V | 68 | 1 | 0,01 | 1,00 |
| H | M | 1146 | 749 | 0,51 | 0,77 |
| I | M | 602 | 522 | 0,76 | 0,88 |
| J | V | 62 | 22 | 0,35 | 1,00 |

Ta sama kategoria główna: 0,49; ρ Spearmana osi z obecności liter: V 0,41, M 0,65. Dla porównania (etap 5): crosswalk
UMGD 22.10 odtwarza kategorię w 97%, robocze reguły v1 w 55%. Litery zespołu z 2020 były w praktyce wynikiem tego crosswalku,
więc to porównanie dwóch odczytów mechanicznych, nie oceny człowieka.

**Odczyt:** pojęcia rdzenia dobrze niosą oś mechaniki (I, H, D: precyzja 0,77–1,00), źle oś witalności i nie mają konkurencji:
- C — brak pojęcia (979 drzew z literą C nie dostaje nic);
- E — „ażurowa” to za mało (przyrosty słabe/karłowate, zamieranie, szczątkowa);
- F/G — posusz bez progu procentowego daje F (zespół go nie kodował), a posusz gruby prawie nigdy nie daje G;
- B — kruchość to w Warszawie prior gatunkowy, a w Bródnie fraza („gatunek o kruchym drewnie”).

## 3. Kandydaci do rdzenia (propozycja do decyzji kuratora)

1. **Konkurencja (C):** zwarcie, zwarcie częściowe, pod koroną sąsiada, przegęszczenie, kolizja z sąsiadem; asymetria,
   jednostronność i wysokie osadzenie korony jako jej odpowiedź (`endogenous_response`). Dla projektu smukłości to H1 i H3.
2. **Witalność (E):** przyrosty słabe/karłowate, zamieranie (od wierzchołka, części przewodników), korona szczątkowa, drzewo osłabione.
3. **Posusz:** rozdzielić drobny/średni (F) i gruby (G) z progami procentowymi jak w UMGD.
4. **Odrosty** (z pnia, u podstawy, korona z odrostów) jako odpowiedź drzewa.
5. **Stanowisko:** strefa korzeniowa ograniczona / bez ograniczeń, nawierzchnie, kolizje z obiektami — kontekst bez litery.
6. **Kruchość (B):** pojęcie z dwoma źródłami: fraza albo prior gatunkowy.
7. **Profil konwertera:** wzorzec „ażurowa” łapie „nawierzchnię z płyt ażurowych” i „luźne zakrzewienie”; „wskazania” (usunięcie,
   monitoring, cięcia) to jedno pojęcie, a dla OpenVTAgramu to różne litery (J, D).

Sprawdzian: te same pomiary po dodaniu pojęć (czułość C i E, kategoria główna na Bródnie) i przeniesienie na opisy tego samego
zespołu z innych warunków (Cieszyn, Murowana Goślina, Gdańsk-Orunia).
