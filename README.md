# OpenVTA — słownictwo opisu drzew

**Zespół opisuje drzewa tak jak zawsze. OpenVTA tłumaczy jego słowa na wspólne pojęcia** i daje z powrotem:
eksport do Standardu 688 i MoDrzew, położenie drzew na OpenVTAgramie (osie witalności V i mechaniki M),
podpowiedzi w WorkField i porównywalność z innymi zespołami. Nikt nie musi zmieniać nawyków — integracja przychodzi
przez tablicę konwersji. Każdy zespół, który się przyłącza, wzbogaca wspólny rdzeń o pojęcia ze swoich sytuacji.

**Wersja słownictwa: 0.2.0.**

## Jak przyłącza się zespół

1. **Tablica konwersji** — zespół daje swój słownik (Gboard albo TSV) i, jeśli ma, opisy drzew:
   `python3 tools/conversion_table.py --team <nazwa> --dict dictionary.txt [--corpus opisy.csv --column Opis] --out teams/<nazwa>`
   Każde brzmienie zespołu dostaje: pojęcie OpenVTA, literę A–K i oś V/M, strefę i rolę w łańcuchu, takson (GBIF)
   i odpowiednik w rdzeniu. Przypisanie jest mechaniczne; czego silnik nie rozpoznaje, zostaje kandydatem.
2. **Redundancja i kandydaci** (`systematyka.md`, `kandydaci.tsv`) — aliasy, skróty z kilkoma rozwinięciami,
   grupy, których silnik nie rozróżnia, ten sam takson w różnym zapisie; frazy bez pojęcia do oceny (AI + kurator).
3. **Decyzje** — `tools/apply_decisions.py`: do rdzenia, jako propozycja do rdzenia, do nakładki zespołu albo zostaje prywatne.

Pilotaż: `teams/ekolabynet_v1_7/` — nasz słownik v1.7 (703 brzmienia).

## Jedno pojęcie, wiele brzmień

| Warstwa | Plik | Co to jest |
|---|---|---|
| wpisy | `vocabulary/entries.tsv` | skrót + tekst, tak jak się je wpisuje |
| pojęcia | `vocabulary/tags.tsv` | znaczniki `x_*` konwertera, z literą A–K, osią V/M, strefą i rolą |
| taksony | `vocabulary/taxa.tsv` | drzewa i grzyby z kluczami GBIF Backbone |
| reguły | `mappings/profil_warszawa_688_v1_3.json` | profil konwertera: wzorce, grupy zał. 5, poprawki nazw |

Pojęcia uniwersalne są **stabilne** i zakotwiczone w dwóch układach:
- **OpenVTAgram** — litera A–K (reguły liter v1) i oś: V = E + F + 2G + J, M = H + I + D;
- **szkielet biologiczny** — strefa (S korzenie i stanowisko, P pień, K korona, B całe drzewo biotycznie,
  W całe drzewo — ocena) × rola w łańcuchu (`stressor_input` → `structural_mediator` → `endogenous_response`
  → `vitality_state`; `management`; `status`) × sprawca (takson GBIF).

## Stopnie i statusy

| | |
|---|---|
| **tier** `core` | uniwersalne — rdzeń |
| **tier** `local` | zespół albo projekt — nakładka `overlays/<nazwa>/entries.tsv` |
| **tier** `private` | jeden wykonawca — tylko na telefonie, działa od razu |
| **status** `proposed` / `accepted` / `deprecated` | propozycja / obowiązuje / wycofany z następcą (wpisów się nie kasuje) |

Zasady: [GOVERNANCE.md](GOVERNANCE.md). Kolumny: [SCHEMA.md](SCHEMA.md).

## Narzędzia

```
python3 tools/conversion_table.py --team … --dict … --out teams/…   # tablica konwersji zespołu
python3 tools/validate.py [--fix] [--overlay …]                     # kontrola (CI)
python3 tools/build_outputs.py --out dist [--overlay …]             # słownik Gboard + tabela wtyczki WorkField
python3 tools/harvest.py zwrot/dane.gpkg --out harvest/… [--gbif]   # kandydaci ze zwrotu z terenu
python3 tools/apply_decisions.py harvest/…/candidates.tsv --version …
python3 tools/resolve_gbif.py                                       # klucze GBIF
python3 tests/test_roundtrip.py && python3 tests/test_conversion.py && python3 tests/test_harvest.py
```

## Licencja

Dane (`vocabulary/`, `mappings/`, `overlays/`, `teams/`, `sources/`): **CC BY 4.0** — [LICENSE-DATA.md](LICENSE-DATA.md).
Narzędzia (`tools/`, `tests/`, `engine/`): **MIT** — [LICENSE](LICENSE). `engine/openvta_rdzen.py` to wyciąg
z konwertera OpenVTA 1.3.
