## Co zmienia

- [ ] nowe wpisy (rdzeń / nakładka): …
- [ ] wycofania (każde z `replaced_by`): …
- [ ] zmiana pojęć albo profilu zał. 5: …

## Skąd

Zwrot / zgłoszenie / decyzja kuratora: …  (`harvest/<data>/candidates.tsv` z kolumną `decision`)

## Kontrola

- [ ] `python3 tools/validate.py` bez błędów (z `--overlay` dla zmienionych nakładek)
- [ ] `python3 tests/test_roundtrip.py`
- [ ] przy zmianie reguł: test zgodności silnika wtyczki z konwerterem (moduł WorkField, `test_engine_parity`)
- [ ] CHANGELOG.md i numer wersji
