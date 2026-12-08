# Zmiany

## 0.2.0 — 2026-12-08

- Poprawione nazwy łacińskie (14 wpisów, poprawki z profilu 1.3 + „Taxus baccata f. kolumnowa” → 'Fastigiata' [R]):
  stare wpisy `deprecated` z następcą pod tym samym skrótem; słownik v1.7 nadal odtwarzalny z wpisów 0.1.0.
- Taksony: 170, wszystkie z dokładnym dopasowaniem GBIF (Sorbus intermedia z autorem; kultywary zapisane jak mieszańce
  dopasowane jako mieszańce: Tilia × euchlora, Populus × berolinensis); „Taxus ×media” scalony z „Taxus x media”.
- Pojęcia: litera A–K (reguły v1) i oś V/M OpenVTAgramu dla 17 z 40.
- Tablica konwersji zespołu (`tools/conversion_table.py`) i pilotaż na słowniku v1.7 (`teams/ekolabynet_v1_7/`).
- Kolumny `core_link` i `contexts` w wpisach (zarezerwowane); zasady: zespół zachowuje nawyki, korzysta z integracji,
  rdzeń korzysta z dopływu; zatwierdzanie elastyczne.
- Licencje: dane CC BY 4.0 (`LICENSE-DATA.md`), narzędzia MIT (`LICENSE`).

## 0.1.0 — 2026-12-08

- Import słownika OpenVTA v1.7 (moduł WorkField OpenVTA v1.3): 703 wpisy, wszystkie `core/accepted`
  (przeszły rundy odpowiedzi w czatach 1–6; pierwszy przegląd stopni — kurator).
- Pojęcia: 40 znaczników profilu zał. 5 (konwerter 1.3) ze strefą, rolą i typem reguły; etykiety robocze, bez definicji.
- Taksony: 140 drzew ze skrótów słownika (po poprawkach pisowni z profilu), 31 grzybów z tabeli grzybów v1.1;
  klucze GBIF Backbone dla 169.
- Narzędzia: validate, build_outputs (wynik = słownik v1.7 bajt w bajt), harvest, apply_decisions, resolve_gbif; CI.
