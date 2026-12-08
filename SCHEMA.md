# Schemat tabel

Pliki TSV w UTF-8, tabulator, bez cudzysłowów. Wiersze zaczynające się od `#` to komentarz. Nazwy kolumn po angielsku,
treść po polsku.

## vocabulary/entries.tsv (i każda nakładka)

| kolumna | znaczenie |
|---|---|
| `entry_id` | stały identyfikator: rdzeń `e0001…`, nakładka `<nazwa>0001…` |
| `shortcut` | skrót (Gboard, wtyczka) |
| `text` | rozwinięcie, dokładnie tak jak trafia do opisu |
| `language` | `pl-PL` |
| `role` | rola w regule punktora: `otwiera`, `dopina`, `kilka_fraz`, `takson` |
| `type` | `fraza` albo `takson` |
| `tier` | `core` (tylko w rdzeniu), `local`, `private` |
| `status` | `proposed`, `accepted`, `deprecated` |
| `engine_tags` | znaczniki `x_*` (z modyfikatorami) czytane przez silnik konwertera — **liczone** |
| `organ` | organ, od którego zaczyna się fraza („• korona …”) — **liczone**, puste, gdy fraza go nie podaje |
| `taxon_id` | takson z `taxa.tsv` (skrót gatunku albo grzyb we frazie) |
| `core_link` | powiązanie wpisu nakładki z rdzeniem: `exact:`, `narrower:`, `broader:`, `related:` + `entry_id` albo znacznik (zarezerwowane, kolejny etap) |
| `contexts` | konteksty, w których wpis jest typowy (faza, zagospodarowanie, teren; zarezerwowane, kolejny etap) |
| `replaced_by` | następca wpisu wycofanego (`entry_id` albo `none`) |
| `source` | pochodzenie (np. `v1.6`, `dictionary_dopiski_czat4_v1_2.txt`, `zwrot: …`) |
| `since` | wersja słownictwa, od której wpis obowiązuje |
| `note` | uwagi, np. pisownia łacińska różna od taksonu |

## vocabulary/tags.tsv — pojęcia

| kolumna | znaczenie |
|---|---|
| `tag` | znacznik profilu (`x_*`) |
| `zone` | strefa z profilu: S korzenie i stanowisko, P pień, K korona, B całe drzewo — biotyczne, W całe drzewo — ocena [opis liter: R] |
| `causal_role` | rola z profilu: `stressor_input`, `structural_mediator`, `endogenous_response`, `vitality_state`, `management`, `status` |
| `letter_v1` | litera A–K wg reguł liter v1 (OpenVTA etap 2); puste, gdy reguły v1 jej nie dają |
| `vm_axis` | oś OpenVTAgramu z litery: V (E, F, G, J), M (H, I, D) |
| `label_pl` | etykieta [R robocza] |
| `zal5_rule` | typ reguły zał. 5 w profilu (`progi`, `stala`, `flaga`, `poza_zal5`, `falszywy`…) |
| `status` | jak w wpisach |
| `definition_pl` | definicja — do uzupełnienia |

`zone` i `causal_role` muszą się zgadzać z profilem (`validate.py`).

## vocabulary/taxa.tsv — taksony

| kolumna | znaczenie |
|---|---|
| `taxon_id` | nazwa łacińska małymi literami z `_` |
| `kind` | `tree`, `fungus` |
| `name_latin`, `name_pl` | nazwa łacińska (po poprawkach profilu), polska (grzyby) |
| `gbif_key` … `gbif_confidence` | wynik GBIF species/match (`resolve_gbif.py`): klucz, nazwa, ranga, status, klucz nazwy przyjętej dla synonimu, typ dopasowania, pewność |
| `name_source` | skąd łacina (dla grzybów: źródła z tabeli grzybów v1.1) |
| `note` | pisownia w słowniku, dopasowanie bez kultywaru, rozbieżność ze źródłem |

Grupy grzybów bez gatunku (saprotrofy, „pasożytnicze”, owocniki bez gatunku, podejrzenie czyrenia) nie są taksonami —
ich grupy zał. 5 są w profilu.

## teams/<zespół>/konwersja.tsv — tablica konwersji

Wiersz = brzmienie zespołu. `template` (liczby → §), `group` (pojęcie / takson / bez pojęcia: organ), `engine_tags`,
`params`, `letters` (bez krotności), `vm_axis`, `zones`, `causal_roles`, `organ`, `taxon_id`, `gbif_key`, `gbif_name`,
`core_entry` i `core_relation` (ten sam wpis / to samo brzmienie / ta sama sygnatura), `assigned_by` (silnik / taksony),
`uses` (opisy drzew zespołu), `redundancy` (alias, skrót z kilkoma rozwinięciami, silnik nie rozróżnia, ten sam takson).

## harvest/…/candidates.tsv

`class` (jest, alias, wariant, nowa_forma, takson, opisowe), `match_entry`/`match_text` (wpis, z którym się zgadza),
`uses`/`operators` (opisy drzew i wykonawcy), `shortcut_clash`, `nearest` (trzy najbliższe brzmienia), `gbif`,
`decision`, `decision_note` (np. „skrót: xyz”, propozycja kotwic od AI).
