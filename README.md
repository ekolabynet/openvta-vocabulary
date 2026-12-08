# OpenVTA — słownictwo opisu drzew

Centralny wzorzec słownika OpenVTA: skróty i frazy opisu drzew, pojęcia, za którymi stoją, i taksony.
Z niego budują się słownik Gboard i słownik wtyczki WorkField OpenVTA. Zmiany przechodzą przegląd (PR) i kontrolę (CI).

**Wersja słownictwa: 0.1.0** — import słownika v1.7 (703 wpisy) z modułu WorkField OpenVTA v1.3.

## Jedno pojęcie, wiele brzmień

| Warstwa | Plik | Co to jest |
|---|---|---|
| wpisy | `vocabulary/entries.tsv` | skrót + tekst, tak jak się je wpisuje (703) |
| pojęcia | `vocabulary/tags.tsv` | znaczniki `x_*`, które czyta konwerter zał. 5 (40) |
| taksony | `vocabulary/taxa.tsv` | drzewa i grzyby z kluczami GBIF Backbone (171) |
| reguły | `mappings/profil_warszawa_688_v1_3.json` | profil konwertera: znaczniki, wzorce, grupy zał. 5 |

Wpis wskazuje pojęcia (`engine_tags`, liczone silnikiem konwertera) i takson (`taxon_id`). Dwa wpisy o tej samej
**sygnaturze** (pojęcia, parametry, zaprzeczenie) znaczą dla konwertera to samo — to mechaniczny test synonimii.

## Stopnie i statusy

| | |
|---|---|
| **tier** `core` | uniwersalne — rdzeń, dla wszystkich |
| **tier** `local` | zespół albo projekt — nakładka `overlays/<nazwa>/entries.tsv` |
| **tier** `private` | jeden wykonawca — tylko na telefonie (`openvta_dictionary`, status „new”), działa od razu |
| **status** `proposed` | propozycja do rdzenia; wtyczka pokazuje ją jako „do przeglądu” |
| **status** `accepted` | obowiązuje |
| **status** `deprecated` | wycofany, z następcą w `replaced_by` — wpisów się nie kasuje |

Słownik na telefonie = rdzeń + nakładki + wpisy prywatne. Zasady awansu: [GOVERNANCE.md](GOVERNANCE.md).

## Szkielet (kotwice znaczenia)

Każde pojęcie ma miejsce w szkielecie: **organ/strefa** (S korzenie i stanowisko, P pień, K korona,
B całe drzewo biotycznie, W całe drzewo — ocena) × **rola w łańcuchu** (`stressor_input` → `structural_mediator`
→ `endogenous_response` → `vitality_state`; `management`; `status`) × **sprawca** (takson, GBIF Backbone)
× **skutek** (reguła zał. 5 albo „tylko opis”). Pojęcie, którego nie da się zakotwiczyć, zostaje lokalne.

## Narzędzia

```
python3 tools/validate.py [--fix] [--overlay overlays/<nazwa>/entries.tsv]   # kontrola (CI)
python3 tools/build_outputs.py --out dist [--overlay …]                      # Gboard + tabela wtyczki
python3 tools/harvest.py zwrot/dane.gpkg --out harvest/2026-12 [--gbif]      # kandydaci ze zwrotu
python3 tools/apply_decisions.py harvest/2026-12/candidates.tsv --version 0.2.0
python3 tools/resolve_gbif.py                                                # klucze GBIF dla nowych taksonów
python3 tests/test_roundtrip.py && python3 tests/test_harvest.py
```

`build_outputs.py` bez nakładek daje bajt w bajt słownik v1.7 (sha256 `072d50e4…`). Tabelę `dist/openvta_dictionary.tsv`
przyjmuje `migrate_form_v1_2_to_v1_3.py --dictionary` z modułu WorkField.

## Stan 0.1.0 (z uruchomionych narzędzi)

- 703 wpisy: otwiera 411, dopina 110, kilka fraz 22, takson 160; 255 ze znacznikiem, 170 z organem otwierającym frazę.
- 171 taksonów (140 drzew, 31 grzybów): 169 z dokładnym dopasowaniem GBIF, w tym 4 nazwy, które GBIF trzyma jako synonimy.
  Bez klucza: *Sorbus intermedia* (GBIF dopasowuje tylko rodzinę) i *Taxus baccata* f. kolumnowa (forma po polsku).
- 13 wpisów-skrótów ma pisownię łacińską inną niż takson (poprawki z profilu 1.3; GBIF potwierdził każdą: pisownia
  ze słownika nie dopasowuje się, poprawiona — tak). Tekst wpisów zostawiony bez zmian do decyzji kuratora.
- 40 pojęć bez definicji (etykiety robocze); 12 skrótów z kilkoma rozwinięciami, 26 brzmień pod kilkoma skrótami.

## Licencja

Do decyzji właściciela (propozycja: dane CC BY 4.0, narzędzia MIT). `engine/openvta_rdzen.py` to wyciąg
z konwertera OpenVTA 1.3.
